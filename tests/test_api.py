import httpx
import pytest

from app.main import app


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def cliente():
    transporte = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transporte, base_url="http://test") as cliente:
        yield cliente


@pytest.mark.anyio
async def test_resumen_diario_por_http(cliente):
    respuesta = await cliente.get("/recordatorios?fecha=2026-12-01")
    assert respuesta.status_code == 200
    grupos = respuesta.json()
    assert len(grupos) == 5
    assert {(r["apoderado"], r["colegio_id"]): r["total_clp"] for r in grupos} == {
        ("Rodrigo Soto", 1): 370000,
        ("Rodrigo Soto", 2): 210000,
        ("Jorge Pino", 3): 336000,
        ("Luis Vidal", 1): 185000,
        ("Felipe Araya", 4): 152000,
    }

    cuotas = [c for r in grupos for c in r["cuotas"]]
    assert sorted(c["cuota_id"] for c in cuotas) == [18, 22, 25, 26, 27, 31, 32]
    assert next(c for c in cuotas if c["cuota_id"] == 25) == {
        "cuota_id": 25,
        "alumno": "Martina Soto",
        "periodo": "2026-12",
        "monto_clp": 185000,
        "vencimiento": "2026-12-03",
        "tipo": "por_vencer",
    }
    for grupo in grupos:
        assert grupo["total_clp"] == sum(c["monto_clp"] for c in grupo["cuotas"])


@pytest.mark.anyio
async def test_sin_cuotas_elegibles_devuelve_lista_vacia(cliente):
    respuesta = await cliente.get("/recordatorios?fecha=2026-10-01")
    assert respuesta.status_code == 200
    assert respuesta.json() == []


@pytest.mark.anyio
async def test_fecha_invalida_devuelve_error_de_validacion(cliente):
    respuesta = await cliente.get("/recordatorios?fecha=2026-12-32")
    assert respuesta.status_code == 422
