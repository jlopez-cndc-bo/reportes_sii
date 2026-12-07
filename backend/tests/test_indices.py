from datetime import datetime

import pytest

from app.reports.indices import indices, linea_de_tiempo, variables

D = datetime(2026, 11, 20)
CFG = {"causa_salida_forzada": ["Disparo"],
       "causa_arranque_fallido": ["Falla en el arranque", "Falla en el proceso de arranque",
                                  "Falla en el sistema de arranque", "Falla en arranque"]}


def seg(tipo, h1, h2, causa=None, plim=None, dia=D):
    base = dia.replace(hour=0, minute=0)
    return {"tipo": tipo, "ini": base + _td(h1), "fin": base + _td(h2), "causa": causa, "plim": plim}


def _td(h):
    from datetime import timedelta
    return timedelta(hours=h)


def test_variables_un_dia():
    segs = [seg(152, 6, 10), seg(156, 10, 12, "Disparo, protección."),
            seg(156, 14, 14.5, "Falla en el arranque."), seg(153, 14.5, 18.5, plim=30)]
    v = variables(segs, D, D.replace(day=21), CFG, lambda d: 60.0)
    # FOH = todas las horas forzadas (correo de Operaciones 30/11/2026)
    assert (v["sh"], v["foh"], v["otras"], v["rsh"]) == (21.5, 2.5, 0, 13.5)   # SH incluye la parada
    # exitoso = ingreso a servicio desde parada (6:00) o tras una forzada (14:30)
    assert (v["salidas"], v["intentos"], v["exitosos"]) == (1, 1, 2)
    # EFDH con la potencia NO disponible: (Pef − Plim)·t / Pef
    assert v["plim_eq"] == pytest.approx((60 - 30) * 4 / 60)
    r = indices(v)
    assert r["for"] == pytest.approx(2.5 / 24 * 100)
    assert r["efor"] == pytest.approx((2.5 + 2) / (2.5 + 21.5) * 100)
    f = (1 / 2.5 + 1 / 13.5) / (1 / 2.5 + 1 / 13.5 + 2 / 21.5)
    fp = 21.5 / 35   # AH = SH + RSH (ecuación del documento)
    assert r["eford"] == pytest.approx((f * 2.5 + fp * 2) / (21.5 + f * 2.5) * 100)


def test_variantes_de_falla_en_arranque_y_otras_forzadas_suman_foh():
    segs = [seg(156, 1, 2, "Falla en arranque."), seg(156, 3, 4, "Falla en el sistema de arranque."),
            seg(156, 5, 6, "Retraso en el arranque."), seg(152, 6, 8),
            seg(156, 8, 9, "Disparo, x"), seg(155, 9, 12, "Mantenimiento")]
    v = variables(segs, D, D.replace(day=21), CFG, lambda d: None)
    assert (v["intentos"], v["salidas"], v["foh"]) == (2, 1, 4)
    assert v["otras"] == 1          # el retraso: sólo informativo, ya está en FOH
    assert v["exitosos"] == 1       # el servicio de las 6 viene de una forzada


def test_potencia_limitada_mayor_que_la_efectiva_no_resta():
    v = variables([seg(153, 0, 2, plim=70)], D, D.replace(day=21), CFG, lambda d: 60.0)
    assert v["plim_eq"] == 0


def test_forzada_partida_por_dia_es_una_salida_y_otras_causas_sin_clasificar():
    ayer = D.replace(day=19)
    segs = [seg(152, 0, 20, dia=ayer), seg(156, 20, 24, "Disparo, x", dia=ayer),
            seg(156, 0, 3, "Disparo, x"), seg(156, 5, 6, "Falla de comunicación.")]
    v = variables(segs, D, D.replace(day=21), CFG, lambda d: None)
    assert (v["foh"], v["salidas"], v["otras"]) == (4, 0, 1)   # la salida empezó ayer
    assert v["rsh"] == 20


def test_sin_eventos_contables_no_inventa_indices():
    v = variables([], D, D.replace(day=21), CFG, lambda d: None)
    r = indices(v)
    assert v["rsh"] == 24
    assert (r["for"], r["f"], r["eford"]) == (0, None, 0)   # f no calculable: EFORd = 0
    assert r["efor"] is None or r["efor"] == 0


def test_continuacion_sin_clasificador_hereda_el_origen():
    # 19/11 «Disparo, …»; el 20/11 sólo el complemento: es la misma salida forzada.
    ayer = D.replace(day=19)
    segs = [seg(152, 0, 22, dia=ayer), seg(156, 22, 24, "Disparo, desconexión de la línea X.", dia=ayer),
            seg(156, 0, 4, "Desconexión de la línea X.")]
    v = variables(segs, D, D.replace(day=21), CFG, lambda d: None)
    assert (v["foh"], v["otras"]) == (4, 0)


def test_origen_busca_el_inicio_de_la_cadena_y_su_estado_previo():
    from app.reports.indices import origen
    d17, d18, d19 = (D.replace(day=x) for x in (17, 18, 19))
    previos = [seg(152, 0, 5, dia=d17), seg(152, 6, 20, dia=d17),
               seg(156, 20, 24, "Disparo, x", dia=d17), seg(156, 0, 24, "X", dia=d18),
               seg(156, 0, 24, "X", dia=d19)]
    cadena = origen(previos, D)
    assert [(s["tipo"], s["ini"].day) for s in cadena] == [(152, 17), (156, 17), (156, 18), (156, 19)]
    assert origen([seg(152, 0, 5, dia=d19)], D) == []   # no termina en el borde: no hay cadena


def test_forzada_y_programada_con_huecos_internos():
    segs = [seg(152, 0, 4), seg(156, 4, 10, "Disparo, x"), seg(155, 12, 20)]
    v = variables(segs, D, D.replace(day=21), CFG, lambda d: None)
    assert (v["foh"], v["salidas"], v["otras"]) == (6, 1, 0)   # una sola salida, las 6 h seguidas
    assert [(s["tipo"], s["ini"].hour, s["fin"].hour) for s in linea_de_tiempo(segs)] == [
        (152, 0, 4), (156, 4, 10), (155, 12, 20)]


def test_limitada_gana_a_normal_y_forzada_a_todo():
    tr = linea_de_tiempo([seg(152, 0, 10), seg(153, 2, 4, plim=30), seg(156, 3, 5, "x")])
    assert [(s["tipo"], s["ini"].hour, s["fin"].hour) for s in tr] == [
        (152, 0, 2), (153, 2, 3), (156, 3, 5), (152, 5, 10)]


def test_cualquier_hueco_es_parada_y_el_siguiente_ingreso_es_arranque_exitoso():
    from datetime import timedelta
    a = seg(152, 0, 10)
    b = {**seg(152, 10, 12), "ini": D + timedelta(hours=10, seconds=1)}
    v = variables([a, b], D, D.replace(day=21), CFG, lambda d: None)
    assert v["exitosos"] == 2 and v["rsh"] == pytest.approx(12 + 1 / 3600)


def test_unidad_nueva_usa_la_vigencia_mas_cercana_que_la_trae(monkeypatch):
    from datetime import date

    from app.reports import indices as ix
    monkeypatch.setattr(ix, "EFECTIVA", {date(2026, 5, 1): {"AGU02": 55.0},
                                         date(2026, 11, 1): {"AGU02": 55.0, "AGU03": 52.09}})
    assert ix.efectiva("AGU03", date(2026, 10, 23)) == 52.09
    assert ix.efectiva("AGU02", date(2026, 10, 23)) == 55.0
    assert ix.efectiva("XXX99", date(2026, 10, 23)) is None


def test_agregar_suma_simple_por_grupo_y_aplica_las_mismas_formulas():
    from app.reports.indices import agregar, indices
    base = {"sh": 0, "rsh": 0, "foh": 0, "otras": 0, "salidas": 0, "intentos": 0, "exitosos": 0,
            "plim_eq": 0, "sin_efectiva": False}
    u = {
        "A1": {**base, "sh": 90, "foh": 10, "salidas": 2, "exitosos": 1},
        "A2": {**base, "sh": 190, "foh": 10, "salidas": 1, "exitosos": 1, "sin_efectiva": True},
        "B1": {**base, "sh": 50, "foh": 50},
    }
    g = agregar(u, {"A1": "Central A", "A2": "Central A", "B1": "Central B"})
    assert g["Central A"]["sh"] == 280 and g["Central A"]["foh"] == 20 and g["Central A"]["unidades"] == 2
    assert g["Central A"]["salidas"] == 3 and g["Central A"]["sin_efectiva"] is True
    assert g["Central B"]["unidades"] == 1
    # FOR del grupo = suma de horas, no promedio de los FOR de cada unidad
    assert indices(g["Central A"])["for"] == pytest.approx(20 / 300 * 100)
    # unidad sin grupo conocido: no se pierde
    assert "Sin asignar" in agregar({"Z": base}, {})
