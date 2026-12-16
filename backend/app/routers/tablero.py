"""Endpoints del tablero «Monitores» (sólo lectura)."""
from fastapi import APIRouter, HTTPException, Query

from ..tablero import servicio
from ..tablero.config import cargar

router = APIRouter(prefix="/api/tablero", tags=["tablero"])


@router.get("/inicio", summary="Monitores del inicio para un periodo")
def inicio(periodo: str | None = Query(
        None, description="ayer · mes_en_curso · anio · AAAA-MM. Sin valor: último mes completo.")):
    try:
        return servicio.inicio(periodo)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/ahora", summary="Generación HFD del último intervalo, unidades indisponibles y alertas")
def ahora():
    return servicio.ahora_sistema()


@router.get("/dia", summary="Operación de un día: curvas HFD, punta SMEC e indisponibilidades")
def dia(fecha: str | None = Query(None, description="AAAA-MM-DD. Sin valor: hoy.")):
    try:
        return servicio.dia(fecha)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/demanda-detalle", summary="Composición de la demanda HFD de un intervalo (departamento → elemento)")
def demanda_detalle(fecha: str = Query(..., description="AAAA-MM-DD"),
                    hora: str = Query(..., description="HH:MM, múltiplo de 15")):
    try:
        return servicio.demanda_detalle(fecha, hora)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/indicador-detalle", summary="Cómo se compone la cifra de un indicador en un periodo")
def indicador_detalle(id: str = Query(..., description="Id del indicador, p. ej. SIN-01"),
                      periodo: str | None = Query(None, description="Igual que /inicio")):
    try:
        return servicio.detalle_indicador(id, periodo)
    except (ValueError, KeyError, StopIteration) as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/config", summary="Configuración vigente del tablero (indicadores, niveles, umbrales)")
def config():
    return cargar().model_dump()
