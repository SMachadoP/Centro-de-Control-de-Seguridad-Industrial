from common.schemas import RawEvent
from common.rules import classify_event

samples = [
    {"sensor_id": "S-101", "tipo": "temperatura", "valor": 48.5},
    {"sensor_id": "S-102", "tipo": "temperatura", "valor": 36.1},
    {"sensor_id": "S-103", "tipo": "puerta", "valor": "abierta"},
    {"sensor_id": "S-104", "tipo": "alarma_manual", "valor": "activada"},
    {"sensor_id": "S-105", "tipo": "movimiento", "valor": "detectado"},
    {"sensor_id": "S-106", "tipo": "vibracion", "valor": 8.1},
    {"sensor_id": "S-107", "tipo": "humo", "valor": 60},
]

if __name__ == "__main__":
    for i, d in enumerate(samples, 1):
        ev = RawEvent(**d)
        alert = classify_event(ev)
        print(f"[{i}] {alert.model_dump_json(exclude_none=True)}")