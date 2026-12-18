import sqlite3
from contextlib import closing
from datetime import date
from pathlib import Path

from app.db import cargar_datos_demo, conectar
from app.recordatorios import recordatorios_para

MIGRACION = Path(__file__).resolve().parents[1] / "migrations" / "001_alertas_pago.sql"


def test_migracion_preserva_rebote_y_alerta_una_vez_entre_conexiones(tmp_path):
    ruta = tmp_path / "recordatorios.sqlite"
    with closing(conectar(ruta)) as conn:
        cargar_datos_demo(conn)
        # Reproducir la tabla previa en la base temporal.
        conn.executescript("""
            DROP TABLE alertas_operaciones;
            CREATE TABLE alertas_operaciones (
                id INTEGER PRIMARY KEY,
                cuota_id INTEGER NOT NULL REFERENCES cuotas (id),
                motivo TEXT NOT NULL,
                creada_en TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            INSERT INTO alertas_operaciones (cuota_id, motivo) VALUES (21, 'Rebote previo');
        """)
        conn.executescript(MIGRACION.read_text(encoding="utf-8"))
        recordatorios_para(conn, date(2026, 12, 1))

    with closing(sqlite3.connect(ruta, detect_types=sqlite3.PARSE_DECLTYPES)) as conn:
        conn.row_factory = sqlite3.Row
        recordatorios_para(conn, date(2026, 12, 2))
        registros = conn.execute("SELECT cuota_id, motivo FROM alertas_operaciones ORDER BY id")
        anterior, pago = registros.fetchall()
        assert tuple(anterior) == (21, "Rebote previo")
        assert pago["cuota_id"] == 21
        assert "en_proceso" in pago["motivo"]
