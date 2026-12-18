"""Métricas del tablero: cada una lee UNA fuente (un nivel de dato) para un rango.

Firma: f(rango, **parametros) -> Punto, donde
    Punto = {"valor": float | None, "fecha_dato": iso | None,
             "calidad": "completo" | "parcial" | "sin_dato", "nota": str | None, "detalle": dict}

Las consultas nuevas usan binds y sólo leen.
"""
from collections import defaultdict
from datetime import date, datetime, timedelta
from typing import Any

from ..db import query
from ..hfd import consolidados as C
from ..potencia_efectiva import CENTRAL, ESTADOS_CC, central_de, efectiva, vigencia
from ..reports import potencia_temperatura as POT
from ..reports import temperatura as TEMP
from ..reports.potencia_temperatura import NOTA_SIN_OFICIAL, efectiva_dia
from ..sisfalla.cndc_final import CNDC_FINAL_SUBQUERY, cndc_final_binds
from ..sisfalla.cod_falla import descomponer_cod_falla
from ..sisfalla.reportes import falla_alimentadores
from .periodos import Rango, recortar, unir

PROGRAMADA, FORZADA = 155, 156

# Retiros SMEC (DIR = 1 en dw_relaciones): de ahí salen las cifras oficiales del CNDC.
# Verificado 2026-11-24 contra cndc.bo, gestión 2025: Demanda de Energía 11.175,8 GWh
# (publicado 11.176,2) y Potencia de Punta 1.759,7 MW el 26/09/2025 19:00 (publicado 1.759,7).
# La inyección (DIR = -1) da 11.413 GWh y 1.803,9 MW: no es la demanda.
_RET = "(SELECT DISTINCT niv4 FROM dw_relaciones WHERE dir = 1)"


def _punto(valor, fecha_dato=None, calidad="completo", nota=None, **detalle) -> dict[str, Any]:
    if valor is None and calidad == "completo":
        calidad = "sin_dato"
    return {"valor": valor, "fecha_dato": fecha_dato.isoformat() if fecha_dato else None,
            "calidad": calidad, "nota": nota, "detalle": detalle}


def _iso(d) -> str | None:
    return d.isoformat() if d else None


def _corte(r: Rango):
    """Hasta cuándo cubre el registro: un fin de medianoche es el día anterior completo."""
    return (r.hasta - timedelta(days=1)).date() if r.hasta.time() == datetime.min.time() else r.hasta


def _intervalo(fecha: datetime, intervalo: int) -> datetime:
    """SMEC numera los intervalos 1..96; el 1 empieza a las 00:00."""
    return fecha + timedelta(minutes=15 * (int(intervalo) - 1))


def _calidad_smec(dias_con_dato: int, r: Rango) -> tuple[str, str | None]:
    if dias_con_dato >= r.dias():
        return "completo", None
    return "parcial", f"SMEC tiene {dias_con_dato} de {r.dias()} días cargados."


# ───────────────────── SIN · HFD (demanda = suma de departamentos) ─────────────────────

_HFD_DESDE = date(2025, 1, 20)  # primer día de GE30 en la base; antes no hay demanda HFD


def demanda_hfd(desde: date, hasta: date) -> dict[date, list[float | None]]:
    """Demanda del SIN por día (96 MW): suma de los elementos de demanda_departamento_conf, con signo.

    Misma cuenta que SCADA HFD «Demanda por departamento». Un día cuyo catálogo tiene menos del 90 %
    de sus elementos con lectura (p. ej. TD30 antes de 2025-12-20) no se cuenta: daría una suma falsa.
    """
    out: dict[date, list[float | None]] = {}
    d0 = max(desde, _HFD_DESDE)
    while d0 <= hasta:
        d1 = min(d0 + timedelta(days=C.R.MAX_DIAS - 1), hasta)
        gen = {(f["fecha"].date(), int(f["id"])): f for f in C._lecturas("generadores", d0, d1)}
        tra = {(f["fecha"].date(), int(f["id"])): f for f in C._lecturas("transferencias", d0, d1)}
        confs = query("""SELECT c.id_elemento, c.signo, c.type_c, c.fecha_inicio, c.fecha_fin
                           FROM spectrum.demanda_departamento_conf c
                          WHERE c.fecha_inicio <= :b AND (c.fecha_fin IS NULL OR c.fecha_fin >= :a)""",
                      {"a": d0, "b": d1})
        d = d0
        while d <= d1:
            conf = [c for c in confs if c["fecha_inicio"].date() <= d
                    and (c["fecha_fin"] is None or c["fecha_fin"].date() >= d)]
            series = []
            for c in conf:
                f = (gen if c["type_c"] == 1 else tra).get((d, int(c["id_elemento"])))
                if f and any(f[p] is not None for p in C._P):
                    signo = int(c["signo"])
                    series.append([None if f[p] is None else signo * float(f[p]) for p in C._P])
            if conf and len(series) >= 0.9 * len(conf):
                out[d] = C.sumar(series)
            d += timedelta(days=1)
        d0 = d1 + timedelta(days=1)
    return out


def _dias_hfd(r: Rango) -> dict[date, list[float | None]]:
    return demanda_hfd(r.desde.date(), (r.hasta - timedelta(microseconds=1)).date())


def _calidad_hfd(dias: int, r: Rango) -> tuple[str, str | None]:
    if dias >= r.dias():
        return "completo", None
    return "parcial", f"HFD tiene {dias} de {r.dias()} días con la demanda completa."


def hfd_potencia_punta(r: Rango) -> dict[str, Any]:
    """Mayor demanda del SIN (suma de departamentos) en un intervalo de 15 min del rango."""
    dias = _dias_hfd(r)
    mejor = max(((v, d, i) for d, vals in dias.items() for i, v in enumerate(vals) if v is not None),
                default=None)
    if mejor is None:
        return _punto(None, nota="HFD sin datos en el periodo.")
    v, d, i = mejor
    cal, nota = _calidad_hfd(len(dias), r)
    return _punto(v, max(dias), cal, nota,
                  fecha_hora=_iso(datetime.combine(d, datetime.min.time()) + timedelta(minutes=15 * i)))


def hfd_demanda_energia(r: Rango) -> dict[str, Any]:
    """Energía de la demanda del SIN en GWh (MW × 0,25 h por lectura de 15 min)."""
    dias = _dias_hfd(r)
    mwh = sum(v for vals in dias.values() for v in vals if v is not None) * 0.25
    if not dias:
        return _punto(None, nota="HFD sin datos en el periodo.")
    cal, nota = _calidad_hfd(len(dias), r)
    return _punto(mwh / 1000, max(dias), cal, nota, mwh=mwh)


# ─────────────────────────────── SIN · SMEC ───────────────────────────────

def smec_potencia_punta(r: Rango) -> dict[str, Any]:
    f = query(f"""
        SELECT MAX(tot) KEEP (DENSE_RANK LAST ORDER BY tot) v,
               MAX(fecha) KEEP (DENSE_RANK LAST ORDER BY tot) f,
               MAX(intervalo) KEEP (DENSE_RANK LAST ORDER BY tot) i,
               COUNT(DISTINCT fecha) dias, MAX(fecha) ultimo
          FROM (SELECT c.fecha, c.intervalo, SUM(c.potencia) tot
                  FROM smec.sm_potencia_cen_intervalo c
                  JOIN {_RET} r ON r.niv4 = c.id
                 WHERE c.fecha >= TRUNC(:d1) AND c.fecha < :d2
                 GROUP BY c.fecha, c.intervalo)""", {"d1": r.desde, "d2": r.hasta})[0]
    if f["v"] is None:
        return _punto(None, nota="SMEC sin datos en el periodo.")
    cal, nota = _calidad_smec(f["dias"], r)
    # kW → MW: la tarjeta muestra MW; el exacto en kW va en el detalle.
    return _punto(float(f["v"]) / 1000, f["ultimo"].date(), cal, nota,
                  kw=float(f["v"]), fecha_hora=_iso(_intervalo(f["f"], f["i"])))


def smec_potencia_punta_historica() -> dict[str, Any]:
    """Máximo de toda la serie SMEC (≈5 s: se cachea largo)."""
    f = query(f"""
        SELECT MAX(tot) KEEP (DENSE_RANK LAST ORDER BY tot) v,
               MAX(fecha) KEEP (DENSE_RANK LAST ORDER BY tot) f,
               MAX(intervalo) KEEP (DENSE_RANK LAST ORDER BY tot) i,
               MIN(fecha) desde
          FROM (SELECT c.fecha, c.intervalo, SUM(c.potencia) tot
                  FROM smec.sm_potencia_cen_intervalo c
                  JOIN {_RET} r ON r.niv4 = c.id
                 GROUP BY c.fecha, c.intervalo)""")[0]
    if f["v"] is None:
        return {"valor": None}
    return {"valor": float(f["v"]) / 1000, "kw": float(f["v"]),
            "fecha_hora": _iso(_intervalo(f["f"], f["i"])), "desde": _iso(f["desde"].date())}


def smec_demanda_energia(r: Rango) -> dict[str, Any]:
    f = query(f"""
        SELECT SUM(c.energia) e, COUNT(DISTINCT c.fecha) dias, MAX(c.fecha) ultimo
          FROM smec.sm_energia_cen_dia c
          JOIN {_RET} r ON r.niv4 = c.id
         WHERE c.fecha >= TRUNC(:d1) AND c.fecha < :d2""", {"d1": r.desde, "d2": r.hasta})[0]
    if f["e"] is None:
        return _punto(None, nota="SMEC sin datos en el periodo.")
    cal, nota = _calidad_smec(f["dias"], r)
    return _punto(float(f["e"]) / 1e6, f["ultimo"].date(), cal, nota, kwh=float(f["e"]))  # kWh → GWh


def smec_perdidas(r: Rango) -> dict[str, Any]:
    """SIN-03: (inyección − retiro) / inyección, en %. Pérdidas y desbalance de medición."""
    f = query("""
        SELECT r.dir, SUM(c.energia) e, COUNT(DISTINCT c.fecha) dias, MAX(c.fecha) ultimo
          FROM smec.sm_energia_cen_dia c
          JOIN (SELECT DISTINCT niv4, dir FROM dw_relaciones) r ON r.niv4 = c.id
         WHERE c.fecha >= TRUNC(:d1) AND c.fecha < :d2
         GROUP BY r.dir""", {"d1": r.desde, "d2": r.hasta})
    por = {int(x["dir"]): x for x in f}
    iny, ret = por.get(-1), por.get(1)
    if not iny or not ret or not iny["e"]:
        return _punto(None, nota="SMEC sin datos en el periodo.")
    cal, nota = _calidad_smec(min(iny["dias"], ret["dias"]), r)
    i, t = float(iny["e"]), float(ret["e"])
    return _punto((i - t) / i * 100, max(iny["ultimo"], ret["ultimo"]).date(), cal, nota,
                  inyeccion_kwh=i, retiro_kwh=t)


# Las tecnologías por central (sistemas de CAP_EFECTIVA) sólo están completas desde dic-2025.
_MIX_DESDE = datetime(2025, 12, 1)


def smec_participacion(r: Rango, tecnologias: list[str]) -> dict[str, Any]:
    """SIN-04: % de la energía inyectada que viene de `tecnologias` (configurable)."""
    if r.desde < _MIX_DESDE:
        return _punto(None, nota="Serie desde dic-2025.")
    from ..smec import (  # import diferido: carga la estructura SMEC
        capacidad,
        estructura,
    )
    hasta = r.hasta - timedelta(days=1) if r.hasta.time() == datetime.min.time() else r.hasta
    filas = capacidad.mix_tecnologia(r.desde, hasta, estructura.ids_por_direccion("iny"), "iny")["rows"]
    total = sum(f["energia"] or 0 for f in filas)
    if not total:
        return _punto(None, nota="SMEC sin datos en el periodo.")
    sel = {t.lower() for t in tecnologias}
    parte = sum(f["energia"] or 0 for f in filas if f["tecnologia"].lower() in sel)
    return _punto(parte / total * 100, _corte(r), tecnologias=", ".join(tecnologias),
                  por_tecnologia={f["tecnologia"]: f["part"] for f in filas})


# ── Detalle («cómo se compone»): misma fuente y filtro que la cifra de la tarjeta ──
# Forma: {"columnas": [{key, label, fmt?}], "filas": [...], "total": fila | None, "nota": str | None}
# fmt: "exacto" = número tal cual de Oracle (miles, hasta 6 decimales); "pct" = 2 decimales.

_COL_FECHA = {"key": "fecha", "label": "Fecha"}


def _dia(f) -> str:
    return f.date().isoformat()


def detalle_potencia_punta(r: Rango) -> dict[str, Any]:
    filas = query(f"""
        SELECT fecha, MAX(tot) v, MAX(intervalo) KEEP (DENSE_RANK LAST ORDER BY tot) i
          FROM (SELECT c.fecha, c.intervalo, SUM(c.potencia) tot
                  FROM smec.sm_potencia_cen_intervalo c
                  JOIN {_RET} r ON r.niv4 = c.id
                 WHERE c.fecha >= TRUNC(:d1) AND c.fecha < :d2
                 GROUP BY c.fecha, c.intervalo)
         GROUP BY fecha ORDER BY fecha""", {"d1": r.desde, "d2": r.hasta})
    out = [{"fecha": _dia(f["fecha"]), "hora": _intervalo(f["fecha"], f["i"]).strftime("%H:%M"),
            "kw": float(f["v"]), "mw": float(f["v"]) / 1000} for f in filas]
    if out:
        max(out, key=lambda x: x["kw"])["destacada"] = True
    return {"columnas": [_COL_FECHA, {"key": "hora", "label": "Hora de la punta del día"},
                         {"key": "kw", "label": "Punta (kW, retiros)", "fmt": "exacto"},
                         {"key": "mw", "label": "Punta (MW)", "fmt": "exacto"}],
            "filas": out, "total": None,
            "nota": "La cifra de la tarjeta es el mayor valor de la columna (fila resaltada): el intervalo "
                    "de 15 min con más retiros del SIN en el periodo."}


def detalle_demanda_energia(r: Rango) -> dict[str, Any]:
    filas = query(f"""
        SELECT c.fecha, SUM(c.energia) e
          FROM smec.sm_energia_cen_dia c
          JOIN {_RET} r ON r.niv4 = c.id
         WHERE c.fecha >= TRUNC(:d1) AND c.fecha < :d2
         GROUP BY c.fecha ORDER BY c.fecha""", {"d1": r.desde, "d2": r.hasta})
    out = [{"fecha": _dia(f["fecha"]), "kwh": float(f["e"])} for f in filas]
    tot = sum(x["kwh"] for x in out)
    return {"columnas": [_COL_FECHA, {"key": "kwh", "label": "Energía de retiros (kWh)", "fmt": "exacto"}],
            "filas": out, "total": {"fecha": "Total del periodo", "kwh": tot} if out else None,
            "nota": "La tarjeta muestra este total en GWh (kWh ÷ 1.000.000)."}


def detalle_hfd_potencia_punta(r: Rango) -> dict[str, Any]:
    out = []
    for d, vals in sorted(_dias_hfd(r).items()):
        con = [(v, i) for i, v in enumerate(vals) if v is not None]
        v, i = max(con)
        out.append({"fecha": d.isoformat(), "hora": C._LABELS[i], "mw": v})
    if out:
        max(out, key=lambda x: x["mw"])["destacada"] = True
    return {"columnas": [_COL_FECHA, {"key": "hora", "label": "Hora de la punta del día"},
                         {"key": "mw", "label": "Demanda máxima (MW)", "fmt": "dec2"}],
            "filas": out, "total": None,
            "nota": "Demanda del SIN = suma de los departamentos (SCADA HFD «Demanda por departamento»). "
                    "La cifra de la tarjeta es el mayor valor de la columna (fila resaltada)."}


def detalle_hfd_demanda_energia(r: Rango) -> dict[str, Any]:
    out = [{"fecha": d.isoformat(), "mwh": sum(v for v in vals if v is not None) * 0.25}
           for d, vals in sorted(_dias_hfd(r).items())]
    tot = sum(x["mwh"] for x in out)
    return {"columnas": [_COL_FECHA, {"key": "mwh", "label": "Energía de la demanda (MWh)", "fmt": "dec2"}],
            "filas": out, "total": {"fecha": "Total del periodo", "mwh": tot} if out else None,
            "nota": "Σ MW × 0,25 h de la demanda por departamento (HFD). La tarjeta muestra el total en GWh (MWh ÷ 1.000)."}


def detalle_perdidas(r: Rango) -> dict[str, Any]:
    filas = query("""
        SELECT c.fecha, SUM(DECODE(r.dir, -1, c.energia)) iny, SUM(DECODE(r.dir, 1, c.energia)) ret
          FROM smec.sm_energia_cen_dia c
          JOIN (SELECT DISTINCT niv4, dir FROM dw_relaciones) r ON r.niv4 = c.id
         WHERE c.fecha >= TRUNC(:d1) AND c.fecha < :d2
         GROUP BY c.fecha ORDER BY c.fecha""", {"d1": r.desde, "d2": r.hasta})

    def fila(nombre, i, t):
        return {"fecha": nombre, "iny": i, "ret": t, "perd": i - t, "pct": (i - t) / i * 100 if i else None}

    out = [fila(_dia(f["fecha"]), float(f["iny"] or 0), float(f["ret"] or 0)) for f in filas]
    ti, tr = sum(x["iny"] for x in out), sum(x["ret"] for x in out)
    return {"columnas": [_COL_FECHA, {"key": "iny", "label": "Inyección (kWh)", "fmt": "exacto"},
                         {"key": "ret", "label": "Retiros (kWh)", "fmt": "exacto"},
                         {"key": "perd", "label": "Diferencia (kWh)", "fmt": "exacto"},
                         {"key": "pct", "label": "Pérdidas y desbalance (%)", "fmt": "pct"}],
            "filas": out, "total": fila("Total del periodo", ti, tr) if out else None,
            "nota": "(Inyección − Retiros) / Inyección. El % de la tarjeta es el del total del periodo."}


def detalle_participacion(r: Rango, tecnologias: list[str]) -> dict[str, Any]:
    if r.desde < _MIX_DESDE:
        return {"columnas": [], "filas": [], "total": None, "nota": "Serie desde dic-2025."}
    from ..smec import capacidad, estructura
    hasta = r.hasta - timedelta(days=1) if r.hasta.time() == datetime.min.time() else r.hasta
    filas, avisos = capacidad._filas_grupo(r.desde, hasta, estructura.ids_por_direccion("iny"))
    sel = {t.lower() for t in tecnologias}
    filas = sorted((f for f in filas if f["energia"]), key=lambda f: (f["tecnologia"], -f["energia"]))
    total = sum(f["energia"] for f in filas)
    out = [{"tecnologia": f["tecnologia"], "centrales": f["centrales"], "kwh": f["energia"],
            "pct": f["energia"] / total * 100 if total else None,
            "cuenta": "Sí" if f["tecnologia"].lower() in sel else "No"} for f in filas]
    parte = sum(x["kwh"] for x in out if x["cuenta"] == "Sí")
    return {"columnas": [{"key": "tecnologia", "label": "Tecnología"}, {"key": "centrales", "label": "Centrales"},
                         {"key": "kwh", "label": "Energía inyectada (kWh)", "fmt": "exacto"},
                         {"key": "pct", "label": "Part. %", "fmt": "pct"},
                         {"key": "cuenta", "label": "Suma en el indicador"}],
            "filas": out,
            "total": {"tecnologia": "Total inyectado", "kwh": total, "pct": 100.0} if out else None,
            "nota": " ".join([f"Indicador = energía de {', '.join(tecnologias)} / total inyectado = "
                              f"{parte / total * 100:.2f} %." if total else "", *avisos]).strip() or None}


def smec_ultimo_dia() -> date | None:
    f = query("SELECT MAX(fecha) f FROM smec.sm_energia_cen_dia WHERE fecha >= TRUNC(SYSDATE) - 90")[0]
    return f["f"].date() if f["f"] else None


# ───────────────────────── Reporte de la Operación ─────────────────────────

def _generadores() -> dict[int, str]:
    """id_objeto → código, de las unidades GENERADOR (incluye estados CC x1/x2)."""
    return {int(f["id_objeto"]): f["codigo_objeto"] for f in query(
        "SELECT id_objeto, codigo_objeto FROM objetos WHERE cte_elemento = 'GENERADOR'")}


def _eventos(desde: datetime, hasta: datetime, ahora: datetime) -> list[dict[str, Any]]:
    """Eventos 155/156 de generadores que tocan [desde, hasta).

    En dc_eventos cada evento está partido por día (`fecha` = día de hora_ingreso y
    ninguno cruza la medianoche: 179.151 de 179.151 desde 2021, verificado 2026-11-24),
    así que filtrar por `fecha` usa el índice sin perder bordes. Abiertos: hasta `ahora`.
    """
    filas = query("""
        SELECT e.id_elemento id, o.codigo_objeto cod, e.id_tipo_operacion tipo,
               e.hora_ingreso ini, e.hora_salida fin, e.causa, e.restric_gas gas
          FROM dc_eventos e
          JOIN objetos o ON o.id_objeto = e.id_elemento
         WHERE o.cte_elemento = 'GENERADOR'
           AND e.id_tipo_operacion IN (:pro, :forz)
           AND e.fecha >= TRUNC(:d1) - 1 AND e.fecha < :d2""",
                  {"pro": PROGRAMADA, "forz": FORZADA, "d1": desde, "d2": hasta})
    for f in filas:
        f["fin"] = f["fin"] or ahora
    return [f for f in filas if f["ini"] < hasta and f["fin"] > desde and f["fin"] > f["ini"]]


def _tramos(eventos, tipos: set[int]) -> dict[str, list[tuple[datetime, datetime]]]:
    por: dict[str, list] = defaultdict(list)
    for e in eventos:
        if e["tipo"] in tipos and e["cod"] in CENTRAL:
            por[e["cod"]].append((e["ini"], e["fin"]))
    return {c: unir(t) for c, t in por.items()}


def _cc_excluidos(eventos) -> int:
    return len({e["cod"] for e in eventos if e["cod"] in ESTADOS_CC})


def _nota_cc(n: int) -> str | None:
    return (f"{n} estado(s) de ciclo combinado (x1/x2) con eventos no entran al cálculo: "
            "cómo se registran está por confirmar con Operación.") if n else None


def _ponderado(r: Rango, ahora: datetime, tipos: set[int], acum: dict | None = None):
    """Σ Pef(c,día) × horas disponibles y Σ Pef(c,día) × horas, día por día, para `tipos`.

    Con `acum` también deja el desglose por unidad (para el detalle): mwh, horas y pef_h."""
    dias = [r.desde.date() + timedelta(days=k) for k in range(r.dias())]
    # Sin Excel ese día: curvas de la base / vigencia más próxima (efectiva_dia), con nota.
    # shortcut: se evalúa una vez por mes (las curvas cambian ~mensual); por día si hace falta precisión.
    sin_pef = sorted({d.replace(day=1) for d in dias if vigencia(d) is None})
    aprox = {m: efectiva_dia(list(CENTRAL), m)[0] for m in sin_pef}
    eventos = _eventos(r.desde, r.hasta, ahora)
    tramos = _tramos(eventos, tipos)
    num = den = mwh_ind = 0.0
    for d in dias:
        dia = Rango(max(datetime.combine(d, datetime.min.time()), r.desde),
                    min(datetime.combine(d + timedelta(days=1), datetime.min.time()), r.hasta), "")
        pef = aprox.get(d.replace(day=1)) if vigencia(d) is None else None
        for cod in CENTRAL:
            p = pef.get(cod) if pef is not None else efectiva(cod, d)
            if p is None:
                continue
            ind = sum(recortar(a, b, dia) for a, b in tramos.get(cod, []))
            num += p * (dia.horas - ind)
            den += p * dia.horas
            mwh_ind += p * ind
            if acum is not None:
                a = acum.setdefault(cod, {"mwh": 0.0, "horas": 0.0, "pef_h": 0.0})
                a["mwh"] += p * ind
                a["horas"] += ind
                a["pef_h"] += p * dia.horas
    nota = " ".join(filter(None, [NOTA_SIN_OFICIAL if sin_pef else None, _nota_cc(_cc_excluidos(eventos))]))
    return num, den, mwh_ind, nota or None, "parcial" if sin_pef else "completo"


def op_disponibilidad(r: Rango, ahora: datetime) -> dict[str, Any]:
    num, den, mwh_ind, nota, cal = _ponderado(r, ahora, {PROGRAMADA, FORZADA})
    if not den:
        return _punto(None, nota="Sin horas en el periodo.")
    return _punto(num / den * 100, _corte(r), cal, nota,
                  mwh_indisponibles=round(mwh_ind, 2), unidades=len(CENTRAL))


def op_energia(r: Rango, ahora: datetime, tipo: int) -> dict[str, Any]:
    """OP-20/21: energía indisponible (MWh) = Σ horas indisponibles × Pef del día."""
    _, den, mwh, nota, cal = _ponderado(r, ahora, {tipo})
    return _punto(mwh if den else None, _corte(r), cal, nota)


def op_horas_gas(r: Rango, ahora: datetime) -> dict[str, Any]:
    """OP-28: horas indisponibles (155/156) marcadas con restricción de gas."""
    eventos = [e for e in _eventos(r.desde, r.hasta, ahora) if e.get("gas") == 1]
    tramos = _tramos(eventos, {PROGRAMADA, FORZADA})
    h = sum(recortar(a, b, r) for t in tramos.values() for a, b in t)
    return _punto(h, _corte(r), nota=_nota_cc(_cc_excluidos(eventos)), unidades=len(tramos))


def op_horas(r: Rango, ahora: datetime, tipo: int) -> dict[str, Any]:
    eventos = _eventos(r.desde, r.hasta, ahora)
    tramos = _tramos(eventos, {tipo})
    h = sum(recortar(a, b, r) for t in tramos.values() for a, b in t)
    return _punto(h, _corte(r), nota=_nota_cc(_cc_excluidos(eventos)), unidades=len(tramos))


_COL_UNIDAD = [{"key": "unidad", "label": "Unidad"}, {"key": "central", "label": "Central"}]


def _fila_unidad(cod: str, **v) -> dict[str, Any]:
    return {"unidad": cod, "central": central_de(cod) or "-", **v}


def detalle_horas(r: Rango, ahora: datetime, tipo: int | None = None, solo_gas: bool = False) -> dict[str, Any]:
    """OP-03F/03P/28: horas indisponibles por unidad (tramos unidos, recortados al periodo)."""
    eventos = _eventos(r.desde, r.hasta, ahora)
    if solo_gas:
        eventos = [e for e in eventos if e.get("gas") == 1]
    tramos = _tramos(eventos, {tipo} if tipo else {PROGRAMADA, FORZADA})
    filas = sorted((_fila_unidad(c, horas=sum(recortar(a, b, r) for a, b in t)) for c, t in tramos.items()),
                   key=lambda f: -f["horas"])
    return {"columnas": [*_COL_UNIDAD, {"key": "horas", "label": "Horas indisponibles", "fmt": "dec2"}],
            "filas": filas, "total": {"unidad": "Total del periodo", "horas": sum(f["horas"] for f in filas)} if filas else None,
            "nota": _nota_cc(_cc_excluidos(eventos))}


def detalle_energia(r: Rango, ahora: datetime, tipo: int) -> dict[str, Any]:
    """OP-21: MWh indisponibles = Σ horas indisponibles × potencia efectiva del día, por unidad."""
    acum: dict[str, dict] = {}
    _, _, mwh, nota, _ = _ponderado(r, ahora, {tipo}, acum)
    filas = sorted((_fila_unidad(c, horas=a["horas"], mwh=a["mwh"]) for c, a in acum.items() if a["horas"] > 0),
                   key=lambda f: -f["mwh"])
    return {"columnas": [*_COL_UNIDAD, {"key": "horas", "label": "Horas indisponibles", "fmt": "dec2"},
                         {"key": "mwh", "label": "Energía indisponible (MWh)", "fmt": "dec2"}],
            "filas": filas, "total": {"unidad": "Total del periodo", "horas": sum(f["horas"] for f in filas), "mwh": mwh} if filas else None,
            "nota": " ".join(filter(None, ["Cada día: horas indisponibles × potencia efectiva oficial de la unidad ese día.", nota]))}


def detalle_disponibilidad(r: Rango, ahora: datetime) -> dict[str, Any]:
    """OP-01: disponibilidad ponderada por potencia efectiva; sólo se listan las unidades con indisponibilidad."""
    acum: dict[str, dict] = {}
    num, den, mwh, nota, _ = _ponderado(r, ahora, {PROGRAMADA, FORZADA}, acum)
    filas = sorted((_fila_unidad(c, horas=a["horas"], mwh=a["mwh"], posible=a["pef_h"],
                                 pct=(1 - a["mwh"] / a["pef_h"]) * 100 if a["pef_h"] else None)
                    for c, a in acum.items() if a["horas"] > 0), key=lambda f: -f["mwh"])
    return {"columnas": [*_COL_UNIDAD, {"key": "horas", "label": "Horas indisponibles (Prog. + Forz.)", "fmt": "dec2"},
                         {"key": "mwh", "label": "MWh indisponibles", "fmt": "dec2"},
                         {"key": "posible", "label": "MWh posibles (Pef × horas)", "fmt": "dec2"},
                         {"key": "pct", "label": "Disponibilidad (%)", "fmt": "dec2"}],
            "filas": filas,
            "total": {"unidad": f"Parque ({len(acum)} unidades)", "horas": sum(f["horas"] for f in filas), "mwh": mwh,
                      "posible": den, "pct": num / den * 100 if den else None},
            "nota": " ".join(filter(None, [
                ("Disponibilidad = 1 − MWh indisponibles / MWh posibles, sobre todas las unidades; "
                "aquí sólo se listan las que tuvieron indisponibilidad."), nota]))}


def unidades_indisponibles(ahora: datetime) -> dict[str, Any]:
    """Unidades con un evento 155/156 abierto ahora, con su MW efectivo y desde cuándo."""
    eventos = _eventos(ahora - timedelta(days=60), ahora + timedelta(seconds=1), ahora)
    abiertos = [e for e in eventos if e["ini"] <= ahora <= e["fin"]]  # abiertos: fin = ahora
    out = []
    for e in abiertos:
        # «Desde»: retrocede por los tramos diarios contiguos del mismo tipo.
        previos = sorted((x for x in eventos if x["cod"] == e["cod"] and x["tipo"] == e["tipo"]),
                         key=lambda x: x["ini"], reverse=True)
        desde = e["ini"]
        for x in previos:
            if x["ini"] < desde and x["fin"] >= desde:
                desde = x["ini"]
        out.append({"unidad": e["cod"], "central": central_de(e["cod"]),
                    "tipo": "Forzada" if e["tipo"] == FORZADA else "Programada",
                    "mw": efectiva(e["cod"], ahora.date()), "desde": _iso(desde),
                    "desde_limite": desde <= ahora - timedelta(days=59),
                    "causa": e["causa"], "estado_cc": e["cod"] in ESTADOS_CC})
    # Una fila por unidad (si tiene 155 y 156 abiertos a la vez, queda la forzada).
    unicas: dict[str, dict] = {}
    for u in sorted(out, key=lambda u: u["tipo"] != "Forzada"):
        unicas.setdefault(u["unidad"], u)
    filas = sorted(unicas.values(), key=lambda u: -(u["mw"] or 0))
    return {"unidades": filas,
            "mw": round(sum(u["mw"] or 0 for u in filas if not u["estado_cc"]), 2),
            "sin_mw": sum(1 for u in filas if u["mw"] is None),
            "fecha_dato": _iso(ahora)}


def indisponibles_dia(dia: date, ahora: datetime) -> dict[str, Any]:
    """Unidades con indisponibilidad 155/156 en un día ya pasado: horas de cada tipo y su MW."""
    r = Rango(datetime.combine(dia, datetime.min.time()),
              min(datetime.combine(dia + timedelta(days=1), datetime.min.time()), ahora), "")
    eventos = _eventos(r.desde, r.hasta, ahora)
    por: dict[str, dict] = {}
    for tipo, campo in ((FORZADA, "horas_forzada"), (PROGRAMADA, "horas_programada")):
        tramos: dict[str, list] = defaultdict(list)
        for e in eventos:
            if e["tipo"] == tipo:
                tramos[e["cod"]].append((e["ini"], e["fin"]))
        for cod, t in tramos.items():
            u = por.setdefault(cod, {"unidad": cod, "central": central_de(cod), "mw": efectiva(cod, dia),
                                     "estado_cc": cod in ESTADOS_CC, "horas_forzada": 0.0,
                                     "horas_programada": 0.0})
            u[campo] = round(sum(recortar(a, b, r) for a, b in unir(t)), 2)
    filas = sorted(por.values(), key=lambda u: -((u["mw"] or 0) * (u["horas_forzada"] + u["horas_programada"])))
    return {"unidades": filas, "fecha_dato": _iso(_corte(r))}


# ───────────────────────────── Sistema de Fallas ─────────────────────────────

def fallas_ens(r: Rango) -> dict[str, Any]:
    # falla_alimentadores suma un día a un «hasta» de medianoche (lo trata como fecha
    # inclusiva): se le pasa el día anterior para que el filtro quede en < r.hasta.
    hasta = r.hasta - timedelta(days=1) if r.hasta.time() == datetime.min.time() else r.hasta
    filas = falla_alimentadores(None, None, r.desde, hasta)["rows"]
    abiertas = sum(1 for f in filas if f["ens"] is None)
    pend = _sin_final(r)
    nota = " ".join(filter(None, [
        pend and f"{pend} falla(s) del periodo aún sin informe FINAL no suman ENS.",
        abiertas and f"{abiertas} desconexión(es) sin hora de cierre no suman ENS."])) or None
    return _punto(sum(f["ens"] or 0 for f in filas), _corte(r), nota=nota,
                  desconexiones=len(filas), fallas=len({f.get("codFallaTexto") for f in filas}))


def fallas_duracion(r: Rango) -> dict[str, Any]:
    """RF-03: minutos promedio de desconexión de alimentadores (informe FINAL, con cierre)."""
    hasta = r.hasta - timedelta(days=1) if r.hasta.time() == datetime.min.time() else r.hasta
    t = [f["tiempoDesc"] for f in falla_alimentadores(None, None, r.desde, hasta)["rows"]
         if f["tiempoDesc"] is not None]
    return _punto(sum(t) / len(t) if t else None, _corte(r), desconexiones=len(t))


def _conteo(r: Rango) -> dict[str, int]:
    b = cndc_final_binds()
    b.update(d1=r.desde, d2=r.hasta)
    f = query(f"""
        SELECT COUNT(*) total, COUNT(s.PK_COD_FALLA) finales
          FROM F_GF_REGFALLA x
          LEFT JOIN {CNDC_FINAL_SUBQUERY} s ON s.PK_COD_FALLA = x.PK_COD_FALLA
         WHERE x.FEC_INICIO >= :d1 AND x.FEC_INICIO < :d2""", b)[0]
    return {"total": int(f["total"]), "finales": int(f["finales"])}


def _sin_final(r: Rango) -> int:
    c = _conteo(r)
    return c["total"] - c["finales"]


def fallas_conteo(r: Rango) -> dict[str, Any]:
    f = _conteo(r)
    pend = f["total"] - f["finales"]
    nota = f"Otras {pend} falla(s) registradas aún sin informe FINAL no se cuentan." if pend else None
    return _punto(f["finales"], _corte(r), nota=nota, registradas=f["total"])


def _desconexiones(r: Rango) -> list[dict[str, Any]]:
    hasta = r.hasta - timedelta(days=1) if r.hasta.time() == datetime.min.time() else r.hasta
    return sorted(falla_alimentadores(None, None, r.desde, hasta)["rows"], key=lambda f: f["fechaApertura"])


def _fila_desconexion(f: dict[str, Any]) -> dict[str, Any]:
    return {"falla": f["codFallaTexto"], "alimentador": f["alimentador"], "agente": f["agente"] or "-",
            "apertura": f["fechaApertura"].strftime("%d/%m/%Y %H:%M"),
            "cierre": f["fechaCierre"].strftime("%d/%m/%Y %H:%M") if f["fechaCierre"] else "sin cierre",
            "mw": f["potDesc"], "min": f["tiempoDesc"], "ens": f["ens"]}


_COLS_DESCONEXION = [{"key": "falla", "label": "Falla"}, {"key": "alimentador", "label": "Alimentador"},
                     {"key": "agente", "label": "Agente"}, {"key": "apertura", "label": "Apertura"},
                     {"key": "cierre", "label": "Cierre"}, {"key": "mw", "label": "MW desconectados", "fmt": "dec2"},
                     {"key": "min", "label": "Minutos", "fmt": "dec2"}, {"key": "ens", "label": "ENS (MWh)", "fmt": "dec2"}]


def detalle_ens(r: Rango) -> dict[str, Any]:
    """RF-01: cada desconexión de alimentador (informe FINAL) con su ENS = minutos / 60 × MW."""
    filas = _desconexiones(r)
    return {"columnas": _COLS_DESCONEXION, "filas": [_fila_desconexion(f) for f in filas],
            "total": {"falla": "Total del periodo", "mw": None, "min": None,
                      "ens": sum(f["ens"] or 0 for f in filas)} if filas else None,
            "nota": "Las desconexiones sin hora de cierre no suman ENS (aparecen con «-»)."}


def detalle_duracion(r: Rango) -> dict[str, Any]:
    """RF-03: las desconexiones con cierre; la tarjeta es el promedio de la columna Minutos."""
    filas = [f for f in _desconexiones(r) if f["tiempoDesc"] is not None]
    return {"columnas": _COLS_DESCONEXION, "filas": [_fila_desconexion(f) for f in filas],
            "total": {"falla": "Promedio", "mw": None, "min": sum(f["tiempoDesc"] for f in filas) / len(filas),
                      "ens": None} if filas else None,
            "nota": f"{len(filas)} desconexiones con hora de cierre; las abiertas no entran al promedio."}


def detalle_conteo(r: Rango) -> dict[str, Any]:
    """RF-02: fallas iniciadas en el periodo y si ya tienen informe CNDC FINAL o RECTIFICATORIO."""
    b = cndc_final_binds()
    b.update(d1=r.desde, d2=r.hasta)
    filas = query(f"""
        SELECT x.PK_COD_FALLA cod, x.FEC_INICIO ini, x.DESCRIPCION_CORTA_FALLA descr, s.PK_COD_FALLA fin
          FROM F_GF_REGFALLA x
          LEFT JOIN {CNDC_FINAL_SUBQUERY} s ON s.PK_COD_FALLA = x.PK_COD_FALLA
         WHERE x.FEC_INICIO >= :d1 AND x.FEC_INICIO < :d2
         ORDER BY x.FEC_INICIO""", b)
    out = [{"falla": descomponer_cod_falla(f["cod"])["codFallaTexto"], "inicio": f["ini"].strftime("%d/%m/%Y %H:%M"),
            "descr": f["descr"] or "-", "final": "Sí" if f["fin"] is not None else "No"} for f in filas]
    n = sum(1 for x in out if x["final"] == "Sí")
    return {"columnas": [{"key": "falla", "label": "Falla"}, {"key": "inicio", "label": "Inicio"},
                         {"key": "descr", "label": "Descripción"}, {"key": "final", "label": "Con informe FINAL"}],
            "filas": out, "total": {"falla": f"{n} con informe FINAL de {len(out)} registradas"} if out else None,
            "nota": "La tarjeta cuenta sólo las fallas con informe FINAL o RECTIFICATORIO emitido."}


# ───────────────────────────────── SCADA HFD ─────────────────────────────────

def hfd_ahora(hoy: date, congelada_n: int) -> dict[str, Any] | None:
    """Último intervalo HFD de hoy (o de ayer, recién pasada la medianoche)."""
    for dia in (hoy, hoy - timedelta(days=1)):
        filas = [f for f in C.generacion_tipo(dia)["rows"] if f["_nivel"] == 0]
        sin = [f for f in filas if f["nombre"] != "Exportación"]
        tot = C.sumar([f.get(p) for p in C._P] for f in sin)
        con = [i for i, v in enumerate(tot) if v is not None]
        if not con:
            continue
        k = con[-1]
        imax = max(con, key=lambda i: tot[i])
        base = datetime.combine(dia, datetime.min.time())
        return {
            "fecha_dato": _iso(base + timedelta(minutes=15 * k)),
            "total": tot[k],
            "tecnologias": [{"nombre": f["nombre"], "mw": f.get(f"p{k}")} for f in sin
                            if f.get(f"p{k}")],
            "exportacion": next((f.get(f"p{k}") for f in filas if f["nombre"] == "Exportación"), None),
            "maximo": {"mw": tot[imax], "hora": _iso(base + timedelta(minutes=15 * imax))},
            "congeladas": _congeladas(dia, k, congelada_n),
        }
    return None


def _ultimo_completo(cuentas: list[int], con: list[int], minimo: float) -> int:
    """Último intervalo con datos cuya cobertura (departamentos con dato) alcanza `minimo` ×
    el máximo del día. El que acaba de llegar suele traer pocos departamentos y su suma engaña."""
    tope = max(cuentas, default=0)
    ok = [i for i in con if cuentas[i] >= minimo * tope]
    return ok[-1] if ok else con[-1]


def hfd_dia(dia: date, cobertura_min: float = 0.9) -> dict[str, Any] | None:
    """Curvas del día (96 intervalos): demanda del SIN = suma de departamentos, y generación
    por fuente sin Exportación. Ambas HFD operativo: no se mezclan con SMEC."""
    filas_dem = [f for f in C.demanda_departamento(dia)["rows"] if f["_nivel"] == 0]
    demanda = C.sumar([f.get(p) for p in C._P] for f in filas_dem)
    filas_gen = [f for f in C.generacion_tipo(dia)["rows"] if f["_nivel"] == 0 and f["nombre"] != "Exportación"]
    con = [i for i, v in enumerate(demanda) if v is not None]
    if not con:
        return None
    base = datetime.combine(dia, datetime.min.time())
    def hora(i: int) -> str | None:
        return _iso(base + timedelta(minutes=15 * i))

    imax = max(con, key=lambda i: demanda[i])
    imin = min(con, key=lambda i: demanda[i])
    cuentas = [sum(1 for f in filas_dem if f.get(p) is not None) for p in C._P]
    actual = _ultimo_completo(cuentas, con, cobertura_min)
    return {
        "etiquetas": [C.R.etiqueta_intervalo(i) for i in range(96)],
        "demanda": demanda,
        "generacion": [{"nombre": f["nombre"], "valores": [f.get(p) for p in C._P]} for f in filas_gen],
        "maxima": {"mw": demanda[imax], "hora": hora(imax)},
        "minima": {"mw": demanda[imin], "hora": hora(imin)},
        "ultima": {"mw": demanda[actual], "hora": hora(actual)},
        "intervalos": len(con),
        "fecha_dato": hora(con[-1]),
    }


def demanda_detalle(dia: date, k: int) -> dict[str, Any]:
    """Cómo se compone la demanda del SIN en el intervalo k (0..95): Departamento → Elemento (MW, con signo)."""
    p = f"p{k}"
    deptos: list[dict[str, Any]] = []
    for f in C.demanda_departamento(dia)["rows"]:
        if f["_nivel"] == 0:
            deptos.append({"nombre": f["nombre"], "mw": f.get(p), "elementos": []})
        else:
            deptos[-1]["elementos"].append({"nombre": f["nombre"], "mw": f.get(p)})
    base = datetime.combine(dia, datetime.min.time()) + timedelta(minutes=15 * k)
    return {"fecha_hora": _iso(base), "total": C.sumar([[d["mw"]] for d in deptos])[0], "departamentos": deptos}


def _congeladas(dia: date, k: int, n: int) -> list[dict[str, Any]]:
    """Unidades cuya P no cambió en las últimas n lecturas hasta el intervalo k, sin estar en 0.

    Mira el valor cargado hoy (aún sin correcciones, que se hacen después sobre días cerrados).
    """
    if k + 1 < n:
        return []
    unidades = C._unidades()
    out = []
    for f in C._lecturas("generadores", dia, dia):
        vals = [f.get(f"p{i}") for i in range(k - n + 1, k + 1)]
        if None in vals or len({float(v) for v in vals}) != 1 or abs(float(vals[0])) < 0.5:
            continue
        u = unidades.get(int(f["id"]))
        if u:
            out.append({"unidad": u["unidad"], "central": u["central"], "mw": float(vals[0])})
    return sorted(out, key=lambda u: (u["central"], u["unidad"]))


def temperatura_dia(dia: date) -> list[dict[str, Any]]:
    """Temperatura horaria de cada zona térmica en el día, con su máxima y la hora."""
    zonas = TEMP._zonas_activas()
    dt = datetime.combine(dia, datetime.min.time())
    vals: dict[str, list] = {z["id"]: [None] * 24 for z in zonas}
    consolidado = True
    for f in TEMP._lecturas(list(vals), dt, dt):
        vals[f["id"]][int(f["hora"])] = float(f["valor"])
        consolidado &= f["consolidado"] == 1
    return [{"zona": z["zona"].title(), "valores": vals[z["id"]], "consolidado": consolidado,
             **TEMP.resumen_dia(vals[z["id"]])} for z in zonas if any(v is not None for v in vals[z["id"]])]


def parque_unidades(dia: date, instante: datetime, ahora: datetime) -> tuple[list[dict[str, Any]], set[str]]:
    """Unidades del parque (con su potencia por hora) y las que están indisponibles en el instante."""
    unidades = POT.potencias_dia(dia)
    eventos = _eventos(instante, instante + timedelta(seconds=1), ahora)
    fuera = {e["cod"] for e in eventos if e["ini"] <= instante < e["fin"] or (e["fin"] == ahora and e["ini"] <= instante)}
    return unidades, fuera


def potencia_parque(dia: date, instante: datetime, ahora: datetime) -> dict[str, Any]:
    """Potencia efectiva del parque en un instante: térmicas a la temperatura de su zona (curva),
    el resto con la potencia efectiva del Excel; menos las unidades indisponibles en ese instante.
    Analítico: combina registro de eventos, curvas y temperatura (no es una cifra oficial)."""
    h = instante.hour
    unidades, fuera = parque_unidades(dia, instante, ahora)
    term = [u for u in unidades if u["origen"] == "curva"]
    total = sum(u["horas"][h] or 0 for u in unidades)
    indisp = sum(u["horas"][h] or 0 for u in unidades if u["unidad"] in fuera)
    return {
        "instante": _iso(instante), "hora": f"{h:02d}:00",
        "total_excel": round(sum(u["base"] or 0 for u in unidades), 1),
        "total": round(total, 1),
        "termica_excel": round(sum(u["base"] or 0 for u in term), 1),
        "termica": round(sum(u["horas"][h] or 0 for u in term), 1),
        "indisponible": round(indisp, 1),
        "disponible": round(total - indisp, 1),
        "unidades_curva": len(term), "unidades": len(unidades),
    }


METRICAS = {
    "hfd_potencia_punta": hfd_potencia_punta,
    "hfd_demanda_energia": hfd_demanda_energia,
    "smec_potencia_punta": smec_potencia_punta,
    "smec_demanda_energia": smec_demanda_energia,
    "op_disponibilidad": op_disponibilidad,
    "op_horas": op_horas,
    "fallas_ens": fallas_ens,
    "fallas_conteo": fallas_conteo,
    "smec_perdidas": smec_perdidas,
    "smec_participacion": smec_participacion,
    "op_energia": op_energia,
    "op_horas_gas": op_horas_gas,
    "fallas_duracion": fallas_duracion,
}
# Métricas que necesitan la hora actual (eventos abiertos se cierran en «ahora»).
CON_AHORA = {"op_disponibilidad", "op_horas", "op_energia", "op_horas_gas"}

# Detalle de cada métrica (SIN, Operación y Fallas). Misma firma que la métrica; sin entrada = «sin detalle todavía».
DETALLES = {
    "hfd_potencia_punta": detalle_hfd_potencia_punta,
    "hfd_demanda_energia": detalle_hfd_demanda_energia,
    "smec_potencia_punta": detalle_potencia_punta,
    "smec_demanda_energia": detalle_demanda_energia,
    "smec_perdidas": detalle_perdidas,
    "smec_participacion": detalle_participacion,
    "op_disponibilidad": detalle_disponibilidad,
    "op_horas": lambda r, ahora, tipo: detalle_horas(r, ahora, tipo=tipo),
    "op_horas_gas": lambda r, ahora: detalle_horas(r, ahora, solo_gas=True),
    "op_energia": detalle_energia,
    "fallas_ens": detalle_ens,
    "fallas_duracion": detalle_duracion,
    "fallas_conteo": detalle_conteo,
}
