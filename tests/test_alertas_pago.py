from datetime import date

from app.rebotes import registrar_rebote
from app.recordatorios import recordatorios_para


def alertas(conn, cuota_id):
    return [
        fila["motivo"] for fila in conn.execute(
            "SELECT motivo FROM alertas_operaciones WHERE cuota_id = ? ORDER BY id",
            (cuota_id,),
        )
    ]


def test_alerta_al_cuarto_dia_habil_excluyendo_fin_de_semana_y_feriado(conn):
    # Jueves 3. Se cuentan el 4, 7, 9 y 10. El martes 8 es feriado en Chile.
    conn.execute("UPDATE cuotas SET en_proceso_desde = '2026-12-03' WHERE id = 29")
    recordatorios_para(conn, date(2026, 12, 9))
    assert alertas(conn, 29) == []

    grupos = recordatorios_para(conn, date(2026, 12, 10))
    assert all(r["apoderado"] != "Paula Muñoz" for r in grupos)
    assert len(alertas(conn, 29)) == 1
    assert "2026-12-03" in alertas(conn, 29)[0]
    assert conn.execute("SELECT estado FROM cuotas WHERE id = 29").fetchone()[0] == "en_proceso"


def test_sin_fecha_alerta_inmediata_sin_cobrar_ni_duplicar(conn):
    conn.execute("UPDATE cuotas SET en_proceso_desde = NULL WHERE id = 29")
    for dia in [1, 1, 2]:
        grupos = recordatorios_para(conn, date(2026, 12, dia))
        assert all(r["apoderado"] != "Paula Muñoz" for r in grupos)
    [motivo] = alertas(conn, 29)
    assert "sin fecha" in motivo


def test_alertas_una_por_intento_aunque_la_cuota_ya_no_se_recuerde(conn):
    for dia in [1, 1, 2]:
        recordatorios_para(conn, date(2026, 12, dia))
    assert len(alertas(conn, 21)) == 1

    conn.execute("UPDATE cuotas SET en_proceso_desde = '2026-12-10' WHERE id = 21")
    recordatorios_para(conn, date(2026, 12, 22))  # Cuota vencida hace 32 días.
    assert len(alertas(conn, 21)) == 2
    assert "2026-12-10" in alertas(conn, 21)[1]


def test_rebotes_y_alertas_bancarias_son_independientes(conn):
    fecha = date(2026, 12, 1)
    registrar_rebote(conn, 21, date(2026, 11, 25), fecha)
    recordatorios_para(conn, fecha)
    rebote, pago = alertas(conn, 21)
    assert "rebota" in rebote
    assert "en_proceso" in pago


def test_paula_confirmada_por_el_banco_antes_del_cuarto_dia(conn):
    recordatorios_para(conn, date(2026, 12, 2))
    assert alertas(conn, 29) == []
    conn.execute("UPDATE cuotas SET estado = 'pagada' WHERE id = 29")
    grupos = recordatorios_para(conn, date(2026, 12, 3))
    assert all(r["apoderado"] != "Paula Muñoz" for r in grupos)
    assert alertas(conn, 29) == []


def test_alerta_no_confirma_cambios_pendientes_de_quien_llama(conn):
    conn.execute("UPDATE cuotas SET estado = 'pagada' WHERE id = 18")
    recordatorios_para(conn, date(2026, 12, 1))
    assert len(alertas(conn, 21)) == 1
    conn.rollback()
    assert conn.execute("SELECT estado FROM cuotas WHERE id = 18").fetchone()[0] == "pendiente"
    assert alertas(conn, 21) == []
