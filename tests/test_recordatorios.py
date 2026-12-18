from datetime import date

from app.recordatorios import recordatorios_para

FECHA = date(2026, 12, 1)


def de(apoderado, recordatorios):
    return [r for r in recordatorios if r["apoderado"] == apoderado]


def test_cuota_vencida_recibe_recordatorio(conn):
    recordatorios = de("Felipe Araya", recordatorios_para(conn, FECHA))

    assert len(recordatorios) == 1
    assert recordatorios[0]["tipo"] == "vencida"
    assert recordatorios[0]["link_pago"] == "https://pagos.toku.example/cordillera-azul-puente-alto"


def test_cuota_pagada_no_recibe_recordatorio(conn):
    assert de("Sofía Herrera", recordatorios_para(conn, FECHA)) == []


def test_solo_pendientes_incluso_si_el_pago_fue_rechazado(conn):
    recordatorios = recordatorios_para(conn, FECHA)
    assert de("Paula Muñoz", recordatorios) == []  # En proceso desde el viernes.
    assert de("Marcela Díaz", recordatorios) == []  # Fuera del plazo bancario.
    assert de("Andrea Lagos", recordatorios) == []  # Anulada.
    [luis] = de("Luis Vidal", recordatorios)
    assert luis["cuotas"] == [{
        "cuota_id": 18,
        "alumno": "Catalina Vidal",
        "periodo": "2026-11",
        "monto_clp": 185000,
        "vencimiento": date(2026, 11, 24),
        "tipo": "vencida",
    }]


def test_rodrigo_recibe_un_resumen_por_cuenta_con_su_propio_link(conn):
    florida, nunoa = de("Rodrigo Soto", recordatorios_para(conn, FECHA))

    assert florida["email"] == nunoa["email"] == "rodrigo.soto@example.com"
    assert florida["remitente"] == "Colegio Cordillera Azul La Florida"
    assert florida["link_pago"] == "https://pagos.toku.example/cordillera-azul-la-florida"
    assert [c["alumno"] for c in florida["cuotas"]] == ["Lucas Soto", "Martina Soto"]
    assert florida["total_clp"] == 370000

    assert nunoa["remitente"] == "Colegio Cordillera Azul Ñuñoa"
    assert nunoa["link_pago"] == "https://pagos.toku.example/cordillera-azul-nunoa"
    assert [c["alumno"] for c in nunoa["cuotas"]] == ["Emilia Soto"]
    assert nunoa["total_clp"] == 210000


def test_apoderados_homonimos_del_mismo_colegio_no_se_mezclan(conn):
    conn.execute("UPDATE apoderados SET nombre = 'Rodrigo Soto' WHERE id = 4")
    grupos = de("Rodrigo Soto", recordatorios_para(conn, FECHA))
    assert {(r["apoderado_id"], r["colegio_id"]): r["total_clp"] for r in grupos} == {
        (1, 1): 370000, (1, 2): 210000, (4, 1): 185000,
    }


def test_varios_periodos_mismo_alumno_y_limites_de_la_ventana(conn):
    # El 24 de noviembre queda a -30 días y el 24 de diciembre vence hoy.
    [grupo] = de("Luis Vidal", recordatorios_para(conn, date(2026, 12, 24)))
    assert grupo["total_clp"] == 370000
    assert grupo["tipo"] == "vencida"
    assert [(c["periodo"], c["tipo"]) for c in grupo["cuotas"]] == [
        ("2026-11", "vencida"), ("2026-12", "por_vencer"),
    ]

    for dia, ids in [(20, [18]), (21, [18, 30]), (25, [30])]:
        [grupo] = de("Luis Vidal", recordatorios_para(conn, date(2026, 12, dia)))
        assert [c["cuota_id"] for c in grupo["cuotas"]] == ids
        assert grupo["total_clp"] == 185000 * len(ids)


def test_una_cuota_en_proceso_no_oculta_otras_ni_suma_al_total(conn):
    # El 17 de diciembre la cuota de noviembre sigue en proceso y diciembre entra en la ventana.
    fecha = date(2026, 12, 17)
    [grupo] = de("Marcela Díaz", recordatorios_para(conn, fecha))
    assert [c["cuota_id"] for c in grupo["cuotas"]] == [33]
    assert grupo["total_clp"] == 210000
    assert grupo["tipo"] == "por_vencer"

    conn.execute("UPDATE cuotas SET estado = 'pendiente' WHERE id = 21")
    [grupo] = de("Marcela Díaz", recordatorios_para(conn, fecha))
    assert [c["cuota_id"] for c in grupo["cuotas"]] == [21, 33]
    assert grupo["total_clp"] == 420000
