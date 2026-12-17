"""Detalle de los bloques de «Operación del día»: la tabla que suma la cifra visible.

Todos devuelven la forma común del pop-up:
    {titulo, periodo, columnas[{key,label,fmt?}], filas, total|None, nota, fuente}
(la misma que `indicador-detalle`), así un solo pop-up y un solo Excel sirven para todos.
"""
from datetime import date, datetime, timedelta
from typing import Any

from ..db import query
from . import fuentes as F
from .periodos import Rango

_COL_UNIDAD = [{"key": "unidad", "label": "Unidad"}, {"key": "central", "label": "Central"}]


def _dia_rango(d: date) -> Rango:
    return Rango(datetime.combine(d, datetime.min.time()), datetime.combine(d + timedelta(days=1), datetime.min.time()), "")


def _f(d: date) -> str:
    return d.strftime("%d/%m/%Y")


def demanda(d: date, k: int) -> dict[str, Any]:
    """Demanda HFD del SIN en un intervalo: departamento (resaltado) y sus elementos, con signo."""
    x = F.demanda_detalle(d, k)
    filas = []
    for dep in x["departamentos"]:
        filas.append({"nombre": dep["nombre"], "mw": dep["mw"], "destacada": True})
        filas += [{"nombre": f"   {e['nombre']}", "mw": e["mw"]} for e in dep["elementos"]]
    return {"titulo": "Composición de la demanda SCADA", "periodo": f"{_f(d)} {x['fecha_hora'][11:16]}",
            "columnas": [{"key": "nombre", "label": "Departamento / Elemento"}, {"key": "mw", "label": "MW", "fmt": "dec2"}],
            "filas": filas, "total": {"nombre": "Demanda del SIN", "mw": x["total"]},
            "nota": "Demanda del SIN = suma de los departamentos. Cada elemento suma («entra») o resta («sale») según "
                    "la configuración de demanda_departamento_conf; un elemento sin lectura queda en «-».",
            "fuente": "HFD operativo · SPECTRUM TDM_GE30 y TDM_TD30, intervalo de 15 min"}


def curvas(d: date) -> dict[str, Any]:
    """Los 96 intervalos del día: demanda del SIN y generación por fuente (HFD operativo)."""
    h = F.hfd_dia(d)
    if h is None:
        raise ValueError("HFD sin datos para este día.")
    cols = [{"key": "hora", "label": "Intervalo"}, {"key": "demanda", "label": "Demanda del SIN (MW)", "fmt": "dec2"},
            *({"key": f"g{j}", "label": f"{g['nombre']} (MW)", "fmt": "dec2"} for j, g in enumerate(h["generacion"]))]
    filas = [{"hora": h["etiquetas"][i], "demanda": h["demanda"][i],
              **{f"g{j}": g["valores"][i] for j, g in enumerate(h["generacion"])}} for i in range(96)]
    return {"titulo": "Curvas HFD del día", "periodo": _f(d), "columnas": cols, "filas": filas, "total": None,
            "nota": "Demanda = suma de departamentos. Generación por fuente sin Exportación. "
                    f"{h['intervalos']} de 96 intervalos con dato.",
            "fuente": "HFD operativo · SPECTRUM TDM_GE30 y TDM_TD30"}


def indisponibles(d: date, now: datetime) -> dict[str, Any]:
    if d == now.date():
        x = F.unidades_indisponibles(now)
        filas = [{"unidad": u["unidad"] + (" (CC)" if u["estado_cc"] else ""), "central": u["central"] or "-",
                  "tipo": u["tipo"], "mw": u["mw"], "desde": u["desde"], "causa": u["causa"] or "-"} for u in x["unidades"]]
        cols = [*_COL_UNIDAD, {"key": "tipo", "label": "Tipo"}, {"key": "mw", "label": "MW (efectiva oficial)", "fmt": "dec2"},
                {"key": "desde", "label": "Desde", "fmt": "fecha_hora"}, {"key": "causa", "label": "Causa"}]
        total = {"unidad": f"{len(filas)} unidades", "mw": x["mw"]}
        titulo, per = "Unidades indisponibles ahora", f"abiertas al {_f(d)} {now:%H:%M}"
    else:
        x = F.indisponibles_dia(d, now)
        filas = [{"unidad": u["unidad"] + (" (CC)" if u["estado_cc"] else ""), "central": u["central"] or "-",
                  "mw": u["mw"], "horas_forzada": u["horas_forzada"], "horas_programada": u["horas_programada"]}
                 for u in x["unidades"]]
        cols = [*_COL_UNIDAD, {"key": "mw", "label": "MW (efectiva oficial)", "fmt": "dec2"},
                {"key": "horas_forzada", "label": "Horas forzada", "fmt": "dec2"},
                {"key": "horas_programada", "label": "Horas programada", "fmt": "dec2"}]
        total = {"unidad": f"{len(filas)} unidades", "horas_forzada": sum(f["horas_forzada"] for f in filas),
                 "horas_programada": sum(f["horas_programada"] for f in filas)}
        titulo, per = "Unidades con indisponibilidad en el día", _f(d)
    return {"titulo": titulo, "periodo": per, "columnas": cols, "filas": filas, "total": total,
            "nota": "Indisponibilidad Programada (155) y Forzada (156). Los estados de ciclo combinado (CC) no suman MW "
                    "para no contar el bloque dos veces.",
            "fuente": "Registro de eventos · potencia efectiva oficial vigente"}


def parque(d: date, hh: int, now: datetime) -> dict[str, Any]:
    """Potencia del parque en una hora: por unidad, base oficial, MW a esa hora y si está indisponible."""
    instante = datetime.combine(d, datetime.min.time()) + timedelta(hours=hh)
    unidades, fuera = F.parque_unidades(d, instante, now)
    filas = [{"unidad": u["unidad"], "central": u["central"] or "-", "origen": "Curva potencia–temperatura" if u["origen"] == "curva" else "Efectiva oficial",
              "zona": u["zona"] or "-", "base": u["base"], "mw": u["horas"][hh],
              "estado": "Indisponible" if u["unidad"] in fuera else "Disponible"} for u in unidades]
    filas.sort(key=lambda f: -(f["mw"] or 0))
    disp = sum(f["mw"] or 0 for f in filas if f["estado"] == "Disponible")
    return {"titulo": "Potencia del parque por unidad", "periodo": f"{_f(d)} {hh:02d}:00",
            "columnas": [*_COL_UNIDAD, {"key": "origen", "label": "Origen del MW"}, {"key": "zona", "label": "Zona térmica"},
                         {"key": "base", "label": "Efectiva oficial (MW)", "fmt": "dec2"},
                         {"key": "mw", "label": f"MW a las {hh:02d}:00", "fmt": "dec2"}, {"key": "estado", "label": "Estado"}],
            "filas": filas,
            "total": {"unidad": "Total del parque", "base": sum(f["base"] or 0 for f in filas),
                      "mw": sum(f["mw"] or 0 for f in filas), "estado": f"Disponible: {disp:.1f} MW"},
            "nota": "Disponible = total − unidades indisponibles en ese instante. Las térmicas usan la curva potencia–temperatura "
                    "de su zona; el resto, la potencia efectiva oficial. Analítico: no es una cifra oficial.",
            "fuente": "Analítico · estimado (eventos + curvas + temperatura + potencia efectiva oficial)"}


def punta(d: date) -> dict[str, Any]:
    """Potencia de punta SMEC del día: retiros (kW) de cada elemento en el intervalo de la punta."""
    p = F.smec_potencia_punta(_dia_rango(d))
    if p["valor"] is None:
        raise ValueError("SMEC sin datos para este día.")
    fh = datetime.fromisoformat(p["detalle"]["fecha_hora"])
    i = (fh.hour * 60 + fh.minute) // 15 + 1
    filas = [{"elemento": f["cod"] or f"id {f['id']}", "kw": float(f["kw"])} for f in query(f"""
        SELECT c.id, o.codigo_objeto cod, c.potencia kw
          FROM smec.sm_potencia_cen_intervalo c
          JOIN {F._RET} r ON r.niv4 = c.id
          LEFT JOIN objetos o ON o.id_objeto = c.id
         WHERE c.fecha = TRUNC(:d) AND c.intervalo = :i
         ORDER BY c.potencia DESC""", {"d": datetime.combine(d, datetime.min.time()), "i": i})]
    return {"titulo": "Potencia de punta SMEC", "periodo": f"{_f(d)} {fh:%H:%M}",
            "columnas": [{"key": "elemento", "label": "Elemento (retiro)"}, {"key": "kw", "label": "Retiro (kW)", "fmt": "exacto"}],
            "filas": filas, "total": {"elemento": "Potencia de punta (kW)", "kw": p["detalle"]["kw"]},
            "nota": f"Suma de los retiros (DIR = 1) del intervalo {i} ({fh:%H:%M}), el de mayor suma del día. En MW: "
                    f"{p['valor']:,.3f}.",
            "fuente": "SMEC oficial · smec.sm_potencia_cen_intervalo"}


def temperaturas(d: date) -> dict[str, Any]:
    """Temperatura horaria de cada zona térmica (°C)."""
    t = F.temperatura_dia(d)
    if not t:
        raise ValueError("Sin lecturas de temperatura para este día.")
    cols = [{"key": "hora", "label": "Hora"}, *({"key": f"z{j}", "label": f"{z['zona']} (°C)", "fmt": "dec2"} for j, z in enumerate(t))]
    filas = [{"hora": f"{h:02d}:00", **{f"z{j}": z["valores"][h] for j, z in enumerate(t)}} for h in range(24)]
    return {"titulo": "Temperatura por zona térmica", "periodo": _f(d), "columnas": cols, "filas": filas, "total": None,
            "nota": "Máxima del día: " + "; ".join(f"{z['zona']} {z['maxima']:.1f} °C a las {z['hora_max']}" for z in t if z.get("maxima") is not None)
                    + (". Sin consolidar." if not all(z["consolidado"] for z in t) else "."),
            "fuente": "Temperatura · zonas térmicas (POSTDES)"}


def salud(ahora: dict[str, Any]) -> dict[str, Any]:
    """Estado de las fuentes de datos y las señales HFD congeladas."""
    hfd = ahora["hfd"]
    filas = [{"concepto": "SMEC · último día cargado", "detalle": ahora["smec_ultimo_dia"] or "sin datos"},
             {"concepto": "HFD · último intervalo", "detalle": hfd["fecha_dato"] if hfd else "sin datos"}]
    filas += [{"concepto": "Señal HFD sin cambio", "detalle": f"{c['unidad']} · {c['central']} · {c['mw']:.2f} MW"}
              for c in (hfd or {}).get("congeladas", [])]
    filas += [{"concepto": f"Alerta ({a['nivel']})", "detalle": a["texto"]} for a in ahora["alertas"]]
    return {"titulo": "Salud de los datos", "periodo": f"consultado {ahora['generado'][:16].replace('T', ' ')}",
            "columnas": [{"key": "concepto", "label": "Concepto"}, {"key": "detalle", "label": "Detalle"}],
            "filas": filas, "total": None, "nota": None, "fuente": "SMEC · HFD operativo · reglas de alerta del tablero"}
