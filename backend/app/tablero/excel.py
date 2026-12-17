"""Excel de cualquier pop-up del tablero: la misma tabla que se ve en pantalla (columnas/filas/total)."""
import re
from io import BytesIO
from typing import Any

from ..export_excel import build_workbook

_FMT = {"dec2": "0.00", "pct": "0.00", "exacto": "num", "fecha_hora": "datetime"}


def libro(d: dict[str, Any]) -> BytesIO:
    cols = [{"key": c["key"], "label": c["label"], "format": _FMT.get(c.get("fmt"))} for c in d["columnas"]]
    filas = list(d["filas"])
    if d.get("total"):
        filas.append(d["total"])
    aviso = " ".join(filter(None, [d.get("nota"), f"Fuente: {d['fuente']}." if d.get("fuente") else None]))
    res = {"columns": cols, "rows": filas, "aviso": aviso or None,
           "table": re.sub(r"[\[\]:*?/\\]", "", d["titulo"])[:31]}
    return build_workbook(res, f"{d['titulo']} · {d['periodo']}")
