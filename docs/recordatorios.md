# Recordatorios de Colegios Cordillera Azul

## 1. Cuándo volver a pedir un pago

El banco suele tardar dos o tres días hábiles en responder. Si se pierde el archivo de respuesta, un cargo exitoso puede seguir figurando como `en_proceso`. Volver a cobrarlo expone al apoderado a un pago doble. Mantenerlo sin revisión puede dejar una deuda real sin cobrar.

| Estado de la cuota | ¿Se incluye en el correo? | Acción de Operaciones |
|---|---|---|
| `pendiente`, incluso tras rechazo | Sí, dentro de la ventana de envío | Ninguna por esta regla |
| `pagada` o `anulada` | Nunca | Ninguna |
| `en_proceso` hasta el tercer día hábil inclusive | Nunca | Esperar la respuesta |
| `en_proceso` desde el cuarto día hábil | Nunca | Verificar el cargo con el banco |
| `en_proceso` sin fecha de inicio | Nunca | Verificar de inmediato porque falta el dato para calcular el plazo |

Se cuenta desde el día siguiente al inicio hasta la fecha de ejecución inclusive, sin fines de semana ni feriados del calendario chileno de la aplicación. El calendario disponible cubre 2026.

**Caso Paula Muñoz.** Su cargo comenzó el viernes 27 de noviembre. Al martes 1 de diciembre han transcurrido dos días hábiles. El jueves 3 se genera una alerta si sigue en proceso. En ninguno de esos días se le solicita otro pago por esa cuota.

### Seguimiento de Operaciones

Se reutiliza `avisar_operaciones`, el canal existente para rebotes. La revisión abarca todos los cargos en proceso, incluso si el vencimiento queda fuera de la ventana de envío. Operaciones debe revisar las alertas de pago junto con las de rebotes cada mañana y verificar el resultado antes de reintentar un cargo. El servicio registra la alerta sin cambiar el estado de la cuota. Solo vuelve a incluirla si Pagos la deja `pendiente` y sigue dentro de la ventana.

El índice único de `alertas_operaciones` evita alertas repetidas ante reintentos o ejecuciones simultáneas sobre la misma base. Cada intento se identifica por cuota y fecha de inicio. Otra fecha habilita una nueva alerta. Sin fecha se registra una sola incidencia por cuota. El modelo actual no permite distinguir dos intentos sin fecha o iniciados el mismo día. Los rebotes conservan su comportamiento porque dejan la clave en `NULL`.

## 2. Un resumen por apoderado y colegio

Cada colegio tiene su propia cuenta Toku, remitente y enlace de pago. Usar el enlace de un colegio para cobrar el total de la red podría dirigir el pago a la cuenta equivocada. Se agrupa por los identificadores de apoderado y colegio, incluso si dos personas tienen el mismo nombre.

**Caso Rodrigo Soto, 1 de diciembre de 2026.** Se generan dos resúmenes en lugar de tres. Esta es la excepción al pedido de un único correo para toda la red.

| Colegio | Alumnos | Total del resumen |
|---|---|---:|
| La Florida | Lucas y Martina | $370.000 |
| Ñuñoa | Emilia | $210.000 |

El total suma únicamente las cuotas pendientes que vencen entre 30 días antes y 3 días después de la fecha de envío, ambos inclusive. Si hay cuotas de varios meses se detallan todas las que cumplen ese criterio. Una cuota en proceso no impide recordar otras pendientes.

## Contrato del servicio de envío

Cada elemento de la respuesta representa un correo. El servicio de envío debe recorrer `cuotas` dentro de la plantilla, conservar el remitente y enlace del grupo y mostrar `total_clp`. El `tipo` del resumen es `vencida` si al menos una cuota está vencida. Para describir cada cuota se usa su propio `tipo`.

Ejemplo del resumen de La Florida para el 1 de diciembre.

```json
{
  "apoderado_id": 1,
  "apoderado": "Rodrigo Soto",
  "email": "rodrigo.soto@example.com",
  "colegio_id": 1,
  "colegio": "Cordillera Azul La Florida",
  "remitente": "Colegio Cordillera Azul La Florida",
  "link_pago": "https://pagos.toku.example/cordillera-azul-la-florida",
  "total_clp": 370000,
  "tipo": "por_vencer",
  "cuotas": [
    {
      "cuota_id": 26,
      "alumno": "Lucas Soto",
      "periodo": "2026-12",
      "monto_clp": 185000,
      "vencimiento": "2026-12-03",
      "tipo": "por_vencer"
    },
    {
      "cuota_id": 25,
      "alumno": "Martina Soto",
      "periodo": "2026-12",
      "monto_clp": 185000,
      "vencimiento": "2026-12-03",
      "tipo": "por_vencer"
    }
  ]
}
```

La agrupación garantiza un resumen por par en cada ejecución. Si el servicio de envío reintenta el lote, debe evitar volver a enviar la misma combinación de fecha, `apoderado_id` y `colegio_id`. Este repositorio no registra entregas.

## Cómo verificar el cambio

1. Desde la raíz del proyecto y con el entorno activado, ejecutar `python -m pytest -q`. La suite usa SQLite para probar las reglas de cobranza, el contrato HTTP y la persistencia de las alertas entre conexiones. Si la conexión ya tiene una transacción abierta, quien inició la transacción debe confirmarla o revertirla.
2. En PostgreSQL, ejecutar `psql -X -d BASE_DE_PRUEBAS -f tests/alertas_postgresql.sql`. La prueba usa una tabla temporal con IDs automáticos para verificar que la migración conserve el rebote previo y descarte la alerta repetida. La generación de IDs en la base real se verifica por separado.
3. Levantar la API con `uvicorn app.main:app` y consultar `curl "http://127.0.0.1:8000/recordatorios?fecha=2026-12-01"`. Se esperan cinco resúmenes con siete cuotas por un total de $1.253.000. Rodrigo debe tener dos resúmenes y Jorge uno por $336.000. Paula y Marcela deben quedar fuera. La alerta de Marcela por la cuota 21 se verifica en la base de pruebas, pues el endpoint solo devuelve resúmenes.
4. Antes de habilitar los envíos reales, procesar ese lote dos veces en un entorno de prueba del servicio de correo con destinatarios de prueba. Verificar cinco entregas en total, los remitentes y enlaces por colegio y la presentación de cada alumno, cuota y total. Comprobar que Operaciones vea una sola alerta de pago para la cuota 21 en la base compartida.
