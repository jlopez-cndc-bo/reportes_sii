"""Índices de desempeño de generadores: FOR, EFOR y EFORd.

Fórmulas del documento de Operaciones «Formulas importantes» y respuestas del correo «Variables
para cálculo de índices» (F. León, 30/11/2026), sobre los eventos de dc_eventos: servicio =
152 operación normal y 153 potencia limitada;
155 programada; 156 forzada (todas sus horas son FOH); la prueba (158) se ignora: ni se consulta.
Sólo se trabaja con esos 4 tipos de evento; los demás (prueba, carga base, restricción por
transmisión…) se ignoran. Los eventos que se superponen se resuelven en una línea de tiempo única
(156>155>153>152).
SH = horas del periodo − programada − forzada (incluye la parada). La unidad está «parada» (reserva) cuando no tiene ninguno de esos eventos. Los eventos vienen
partidos por día: los tramos seguidos del mismo estado se unen para contar una sola salida o un
solo arranque. Arranque exitoso = ingreso a normal o limitada viniendo de parada o de una forzada.

  FOR    = FOH / (FOH + SH)
  EFOR   = (FOH + EFDH) / (FOH + SH)
  EFDH   = Σ((Pefectiva − Plimitada) · t) / Pefectiva   (Plimitada = lo que la unidad puede entregar)
  EFORd  = (f·FOH + fp·EFDH) / (SH + f·FOH);   fp = SH / AH;   AH = SH + RSH
  f      = (1/r + 1/T) / (1/r + 1/T + 1/D);   r = FOH/salidas, T = RSH/intentos, D = SH/exitosos

Las causas que clasifican una forzada (salida forzada o arranque fallido) están en indices.json.
"""
import itertools
import json
from collections.abc import Callable
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

from ..constants import TipoOperacion as T
from ..db import query
from ..potencia_efectiva import EFECTIVA, efectiva_proxima
from ..sqlutil import in_clause
from ..tablero.periodos import ahora

_CONFIG = Path(__file__).with_name("indices.json")
MAX_DIAS = 3660
_LOOKBACK = timedelta(days=2)   # para conocer el estado previo de lo que empieza el primer día
_TOL = timedelta(0)   # tramos «seguidos»: sin hueco alguno; cualquier hueco (aun de 1 s) es parada
_SERVICIO = {T.OP_NORMAL, T.POT_LIMITADA}


def _cfg() -> dict[str, list[str]]:
    return json.loads(_CONFIG.read_text(encoding="utf-8"))


def efectiva(cod: str, dia: date) -> float | None:
    """Efectiva de la unidad el día dado; si su vigencia aún no la trae (unidad nueva, p. ej. AGU03
    desde 23/10 con efectiva desde la vigencia del 01/11), la de la vigencia más cercana que sí."""
    v = efectiva_proxima(cod, dia)
    if v is not None:
        return v
    return next((EFECTIVA[k][cod] for k in sorted(EFECTIVA, key=lambda k: abs((k - dia).days))
                 if cod in EFECTIVA[k]), None)


def _empieza(causa: str | None, prefijos: list[str]) -> bool:
    if not prefijos:
        return True
    c = (causa or "").strip().casefold()
    return any(c.startswith(p.casefold()) for p in prefijos)


def _horas(a: datetime, b: datetime, ini: datetime, fin: datetime) -> float:
    """Horas de [a, b) dentro de [ini, fin)."""
    return max((min(b, fin) - max(a, ini)).total_seconds(), 0) / 3600


def _categoria(tipo: int) -> str:
    if tipo in _SERVICIO:
        return "S"
    return "F" if tipo == T.FORZADA else "P"


# Prioridad cuando varios eventos cubren el mismo instante (decisión de la reunión 02/12/2026).
_PRIO = {T.FORZADA: 5, T.PROGRAMADA: 4, T.POT_LIMITADA: 2, T.OP_NORMAL: 1}


def linea_de_tiempo(segs: list[dict]) -> list[dict]:
    """Eventos superpuestos -> tramos sin solape: cada instante queda con el evento de mayor
    prioridad (a igual prioridad, el más antiguo). Los huecos se conservan. Pura."""
    pts = sorted({t for s in segs for t in (s["ini"], s["fin"])})
    ordenados = sorted(segs, key=lambda s: s["ini"])
    out: list[dict] = []
    activos: list[dict] = []
    j = 0
    for a, b in itertools.pairwise(pts):
        while j < len(ordenados) and ordenados[j]["ini"] <= a:
            activos.append(ordenados[j])
            j += 1
        activos = [e for e in activos if e["fin"] > a]
        if not activos:
            continue
        top = max(activos, key=lambda e: (_PRIO.get(e["tipo"], 0), -e["ini"].timestamp()))
        if out and out[-1]["fin"] == a and out[-1]["_ev"] is top:
            out[-1]["fin"] = b
        else:
            out.append({**top, "ini": a, "fin": b, "_ev": top})
    return out


def variables(segs: list[dict], ini: datetime, fin: datetime, cfg: dict[str, list[str]],
              efectiva: Callable[[date], float | None]) -> dict[str, Any]:
    """Variables de una unidad en [ini, fin). Pura.

    segs: eventos {tipo, ini, fin, causa, plim} ordenados por ini, ya cerrados, incluyendo los
    días previos a `ini` para saber de qué estado viene lo que empieza al inicio del rango.
    """
    segs = linea_de_tiempo(segs)
    # Corridas: tramos seguidos de la misma categoría (servicio, programada, forzada).
    corridas: list[dict] = []
    for s in segs:
        cat = _categoria(s["tipo"])
        ult = corridas[-1] if corridas else None
        if ult and ult["cat"] == cat and s["ini"] - ult["fin"] <= _TOL:
            ult["fin"] = max(ult["fin"], s["fin"])
            ult["segs"].append(s)
        else:
            previo = ult["cat"] if ult and s["ini"] - ult["fin"] <= _TOL else "parada"
            arranque = previo in ("parada", "F")   # ingreso a servicio desde parada o tras una forzada
            corridas.append({"cat": cat, "ini": s["ini"], "fin": s["fin"], "causa": s["causa"],
                             "previo": previo, "arranque": arranque, "segs": [s]})

    v = {"sh": 0.0, "ph": 0.0, "rsh": 0.0, "foh": 0.0, "otras": 0.0,
         "salidas": 0, "intentos": 0, "exitosos": 0, "plim_eq": 0.0, "sin_efectiva": False}
    for c in corridas:
        horas = sum(_horas(s["ini"], s["fin"], ini, fin) for s in c["segs"])
        empieza_en_rango = ini <= c["ini"] < fin
        if c["cat"] == "P":
            v["ph"] += horas
        elif c["cat"] == "S":
            v["exitosos"] += empieza_en_rango and c["arranque"]
        elif c["cat"] == "F":
            v["foh"] += horas
            if c["previo"] == "S" and _empieza(c["causa"], cfg["causa_salida_forzada"]):
                v["salidas"] += empieza_en_rango
            elif c["previo"] == "parada" and _empieza(c["causa"], cfg["causa_arranque_fallido"]):
                v["intentos"] += empieza_en_rango
            else:
                v["otras"] += horas   # informativo: ya está en FOH
        for s in c["segs"]:
            if s["tipo"] == T.POT_LIMITADA and s["plim"] is not None:
                h = _horas(s["ini"], s["fin"], ini, fin)
                pef = efectiva(s["ini"].date()) if h else None
                if pef:
                    # limitada por encima de la efectiva: no hay potencia no disponible
                    v["plim_eq"] += max(pef - s["plim"], 0) * h / pef
                elif h:
                    v["sin_efectiva"] = True

    # Reserva: lo que no cubre ningún evento dentro del rango.
    cubierto, hasta = 0.0, ini
    for s in sorted(segs, key=lambda s: s["ini"]):
        a, b = max(s["ini"], hasta), min(s["fin"], fin)
        if b > a:
            cubierto += (b - a).total_seconds() / 3600
            hasta = b
    v["rsh"] = (fin - ini).total_seconds() / 3600 - cubierto
    # SH = horas del periodo − indisponibilidad programada − forzada (definición de Operaciones)
    v["sh"] = (fin - ini).total_seconds() / 3600 - v.pop("ph") - v["foh"]
    return v


def indices(v: dict[str, Any]) -> dict[str, float | None]:
    """FOR, EFOR y EFORd (en %) a partir de las variables. Pura."""
    sh, rsh, foh = v["sh"], v["rsh"], v["foh"]
    efdh = v["plim_eq"]
    inv_r = v["salidas"] / foh if foh else 0.0
    inv_t = v["intentos"] / rsh if rsh else 0.0
    inv_d = v["exitosos"] / sh if sh else 0.0
    den_f = inv_r + inv_t + inv_d
    f = (inv_r + inv_t) / den_f if den_f else None
    ah = sh + rsh   # ecuación del documento: AH = SH + RSH
    fp = sh / ah if ah else None
    efordd = 0.0 if f is None else None   # f no calculable (sin salidas ni arranques): EFORd = 0
    if f is not None and fp is not None and sh + f * foh:
        efordd = (f * foh + fp * efdh) / (sh + f * foh) * 100
    return {
        "ah": ah, "efdh": efdh, "f": f, "fp": fp,
        "for": foh / (foh + sh) * 100 if foh + sh else None,
        "efor": (foh + efdh) / (foh + sh) * 100 if foh + sh else None,
        "eford": efordd,
    }


_SQL = """
SELECT e.id_elemento, o.codigo_objeto cod, e.id_tipo_operacion tipo, e.hora_ingreso ini,
       e.hora_salida fin, e.causa, e.potencia_limitada plim
  FROM dc_eventos e JOIN objetos o ON o.id_objeto = e.id_elemento
 WHERE e.fecha >= :f1 AND e.fecha < :f2
   AND e.id_tipo_operacion IN (:opn, :opl, :pro, :forz)
   AND o.cte_elemento = 'GENERADOR'
   AND e.id_elemento IN {in_sql}
 ORDER BY e.id_elemento, e.hora_ingreso
"""

_COLUMNAS = [
    ("codigo", "Unidad", None),
    ("for", "FOR (%)", "0.00"), ("efor", "EFOR (%)", "0.00"), ("eford", "EFORd (%)", "0.00"),
    ("f", "f", "0.0000"), ("fp", "fp", "0.0000"),
    ("sh", "SH (h)", "0.00"), ("rsh", "RSH (h)", "0.00"), ("ah", "AH (h)", "0.00"),
    ("foh", "FOH (h)", "0.00"),
    ("otras", "FOH sin disparo ni falla de arranque (h)", "0.00"),
    ("efdh", "EFDH (h)", "0.00"),
    ("salidas", "N° salidas forzadas", "num"), ("intentos", "N° arranques intentados", "num"),
    ("exitosos", "N° arranques exitosos", "num"),
]
_SIN_TOTAL = {"for", "efor", "eford", "f", "fp"}
_SUMAR = ("sh", "rsh", "foh", "otras", "salidas", "intentos", "exitosos", "plim_eq")
_NIVELES = {"unidad": "Unidad", "central": "Central", "agente": "Agente"}

_SQL_GRUPOS = """
WITH rel_actual AS (
    SELECT * FROM (
        SELECT oo.*, ROW_NUMBER() OVER (PARTITION BY oo.ob_id_objeto_primario, oo.cte_elemento_secundario
                                        ORDER BY oo.fecha_vigencia DESC) rn
          FROM objetos_objetos oo WHERE oo.fecha_vigencia <= TRUNC(SYSDATE))
     WHERE rn = 1
)
SELECT o.codigo_objeto cod, p.codigo_objeto agente, c.codigo_objeto_conv central
  FROM objetos o
  LEFT JOIN rel_actual s ON s.ob_id_objeto_primario = o.id_objeto AND s.cte_elemento_secundario = 'AGENTE'
  LEFT JOIN objetos p ON p.id_objeto = s.ob_id_objeto_secundario
  LEFT JOIN rel_actual rc ON rc.ob_id_objeto_primario = o.id_objeto AND rc.cte_elemento_secundario = 'CENTRAL'
  LEFT JOIN objetos c ON c.id_objeto = rc.ob_id_objeto_secundario
 WHERE o.id_objeto IN {in_sql}
"""


def agregar(vars_por_unidad: dict[str, dict], grupo_de: dict[str, str]) -> dict[str, dict]:
    """Suma simple de las variables de las unidades de cada grupo (sin ponderar por potencia):
    las horas y los conteos son aditivos, así que los índices del grupo salen de `indices()`
    sobre las sumas. Una unidad sin grupo conocido va a «Sin asignar». Pura."""
    out: dict[str, dict] = {}
    for cod, v in vars_por_unidad.items():
        g = out.setdefault(grupo_de.get(cod) or "Sin asignar",
                           {**dict.fromkeys(_SUMAR, 0), "sin_efectiva": False, "unidades": 0})
        for k in _SUMAR:
            g[k] += v[k]
        g["sin_efectiva"] = g["sin_efectiva"] or v["sin_efectiva"]
        g["unidades"] += 1
    return out


def _grupos(unidades: list[int], nivel: str) -> dict[str, str]:
    """código de unidad → central o agente, de la jerarquía vigente de la base (la misma que
    muestra el árbol, con sus mismos nombres). Falta alguna relación → la unidad no figura."""
    in_sql, binds = in_clause(unidades)
    out = {}
    for r in query(_SQL_GRUPOS.format(in_sql=in_sql), binds):
        out[r["cod"]] = r["agente"] if nivel == "agente" else r["central"]
    return out


_HORIZONTE = timedelta(days=400)   # tamaño de cada tramo al buscar el inicio de una forzada larga
_MAX_TRAMOS = 30                    # ~33 años: en la práctica, hasta el comienzo de los datos


def _eventos(unidades: list[int], f1: datetime, f2: datetime) -> dict[str, list[dict]]:
    in_sql, binds = in_clause(unidades)
    filas = query(_SQL.format(in_sql=in_sql), {
        **binds, "f1": f1, "f2": f2,
        "opn": T.OP_NORMAL, "opl": T.POT_LIMITADA, "pro": T.PROGRAMADA, "forz": T.FORZADA})
    por_unidad: dict[str, list[dict]] = {}
    for r in filas:
        por_unidad.setdefault(r["cod"], []).append({
            "id": int(r["id_elemento"]), "tipo": int(r["tipo"]), "ini": r["ini"],
            "fin": r["fin"] or ahora(), "causa": r["causa"],
            "plim": float(r["plim"]) if r["plim"] is not None else None})
    return por_unidad


def origen(previos: list[dict], hasta: datetime) -> list[dict]:
    """De los eventos anteriores a `hasta` (ordenados), la cadena de forzadas seguidas que termina
    en `hasta` más el evento que la precede sin hueco (su estado previo). Pura."""
    cadena: list[dict] = []
    borde = hasta
    for s in reversed(previos):
        if abs(s["fin"] - borde) > _TOL:
            break
        cadena.insert(0, s)
        if s["tipo"] != T.FORZADA:
            break
        borde = s["ini"]
    return cadena


def _cadena_previa(id_: int, cod: str, hasta: datetime) -> tuple[list[dict], bool]:
    """Busca hacia atrás, de a tramos de _HORIZONTE, el inicio de la forzada abierta en `hasta`,
    aunque quede fuera de la ventana. Devuelve (cadena, se encontró el inicio)."""
    cadena: list[dict] = []
    for _ in range(_MAX_TRAMOS):
        tramo = origen(_eventos([id_], hasta - _HORIZONTE, hasta).get(cod, []), hasta)
        cadena = tramo + cadena
        if not tramo or tramo[0]["tipo"] != T.FORZADA or tramo[0]["ini"] > hasta - _HORIZONTE:
            return cadena, True
        hasta = tramo[0]["ini"]
    return cadena, False


def reporte(f1: datetime, f2: datetime, unidades: list[int], nivel: str = "unidad") -> dict[str, Any]:
    if nivel not in _NIVELES:
        raise ValueError(f"Nivel no válido: «{nivel}». Use unidad, central o agente.")
    if not unidades:
        raise ValueError("Marque al menos un generador en el árbol.")
    ini = datetime.combine(f1.date(), datetime.min.time())
    fin = min(datetime.combine(f2.date(), datetime.min.time()) + timedelta(days=1), ahora())
    if (fin - ini).days > MAX_DIAS:
        raise ValueError(f"El rango máximo es de {MAX_DIAS} días.")
    cfg = _cfg()
    desde = ini - _LOOKBACK
    por_unidad = _eventos(unidades, desde, fin)
    # Forzadas que ya venían de antes de la ventana: sólo el primer día lleva el clasificador
    # («Disparo, …»), así que se busca hacia atrás el inicio de la cadena y su estado previo.
    abiertas = {segs[0]["id"]: cod for cod, segs in por_unidad.items()
                if segs[0]["tipo"] == T.FORZADA and segs[0]["ini"] <= desde}
    sin_origen = []
    for id_, cod in abiertas.items():
        cadena, completa = _cadena_previa(id_, cod, desde)
        if not completa:
            sin_origen.append(cod)
        por_unidad[cod] = cadena + por_unidad[cod]
    vars_u: dict[str, dict] = {}
    sin_efectiva = []
    for cod in sorted(por_unidad):
        v = variables(por_unidad[cod], ini, fin, cfg, lambda d, c=cod: efectiva(c, d))
        if v["sin_efectiva"]:
            sin_efectiva.append(cod)
        vars_u[cod] = v
    if nivel == "unidad":
        rows = [{"codigo": cod, **{k: x for k, x in v.items() if k != "sin_efectiva"}, **indices(v)}
                for cod, v in vars_u.items()]
    else:
        rows = [{"codigo": g, **{k: x for k, x in v.items() if k != "sin_efectiva"}, **indices(v)}
                for g, v in sorted(agregar(vars_u, _grupos(unidades, nivel)).items())]
    cols = [("codigo", _NIVELES[nivel], None)] + _COLUMNAS[1:]
    if nivel != "unidad":
        cols.insert(1, ("unidades", "Unidades con eventos", "num"))
    columns = [{"key": k, "label": lbl, **({"format": fmt} if fmt else {}),
                **({"sinTotal": True} if k in _SIN_TOTAL else {})} for k, lbl, fmt in cols]
    aviso = " ".join(filter(None, [
        "Fórmulas de Operaciones (30/11/2026).",
        (f"Causas usadas: salida forzada {_lista(cfg['causa_salida_forzada'])}, "
         f"arranque fallido {_lista(cfg['causa_arranque_fallido'])}."),
        nivel != "unidad" and f"Por {nivel}: suma simple de las horas y conteos de sus unidades, sin "
                              "ponderar por potencia.",
        sin_efectiva and f"{', '.join(sin_efectiva)}: sin potencia efectiva porque no puede operar en ciclo "
                         "abierto; su potencia limitada no entra en EFDH.",
        sin_origen and f"Forzada sin inicio encontrado en los datos: {', '.join(sin_origen)}.",
        nivel == "unidad" and len(rows) < len(unidades) and f"{len(unidades) - len(rows)} unidad(es) marcadas sin eventos "
                                      "en el rango no se muestran.",
    ]))
    return {"table": "INDICES", "columns": columns, "rows": rows, "aviso": aviso}


def _lista(prefijos: list[str]) -> str:
    return " o ".join(f"«{p}»" for p in prefijos) if prefijos else "cualquier causa"
