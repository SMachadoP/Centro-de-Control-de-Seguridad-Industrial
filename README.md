# Cuenca MON – Sistema de Monitoreo en Tiempo Real

## Arquitectura
Productores (sensores simulados) -> RabbitMQ (exchange `mon.events`, cola `mon.raw`) -> Procesador -> FastAPI WebSocket Server -> Clientes Web (dashboard).

## Componentes
- `mon_producers/`: simulador y envío puntual.
- `mon_processor/`: consumidor RabbitMQ que clasifica y reenvía.
- `ws_server/`: servidor FastAPI con `/ws` y `/ingest`.
- `ws_client/index.html`: dashboard.

## Requisitos
Python 3.11+, RabbitMQ (credenciales: monuser/monpass).

## Instalación
```bash
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Puesta en marcha (manual)
1. Iniciar RabbitMQ (Docker):
   ```bash
   docker compose up -d rabbitmq
   ```
2. Servidor WebSocket:
   ```bash
   python -m ws_server.run_server
   ```
3. Procesador (con envío):
   ```bash
   $env:ENABLE_HTTP_FORWARD="1"
   python -m mon_processor.run_processor
   ```
4. Simulador:
   ```bash
   python -m mon_producers.simulator --num 6 --interval 2.2 --jitter 1.0 --duracion 25
   ```
5. Abrir `ws_client/index.html` en el navegador.

## Prueba rápida
Enviar una alerta manual:
```bash
curl -X POST http://localhost:9000/ingest \
  -H "Content-Type: application/json" \
  -d '{"alerta":"Test manual","nivel":"amarillo","mensaje":"Prueba directa","timestamp":"2025-11-19T23:30:00Z","sensor_id":"S-MAN","tipo":"temperatura","valor":40.1}'
```

## Tests
```bash
pytest
```

## Variables de entorno
- `RABBITMQ_URL`: URL AMQP (default `amqp://monuser:monpass@localhost:5672/%2F`)
- `ENABLE_HTTP_FORWARD`: `1` para reenviar al servidor WS.
- `WS_SERVER_INGEST_URL`: URL del endpoint /ingest.

## TODO
- Persistencia en SQLite.
- Token de seguridad para /ingest.
- Exportar CSV.