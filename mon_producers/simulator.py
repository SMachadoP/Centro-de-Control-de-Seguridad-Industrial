import json
import random
import threading
import time
from datetime import datetime, timezone
from typing import List, Optional

import pika

from common.schemas import RawEvent
from .config import RABBITMQ_URL
from .topology import EXCHANGE_NAME

TIPOS_BASE = ["temperatura", "puerta", "alarma_manual", "movimiento", "vibracion", "humo"]


def _valor_random(tipo: str) -> float | int | str:
    if tipo == "temperatura":
        # Mayor probabilidad de valores normales + algunos críticos
        base = random.gauss(32, 5)
        if random.random() < 0.08:  # 8% chance de crítico >45
            base = random.uniform(46, 55)
        return round(base, 1)
    if tipo == "puerta":
        return random.choice(["abierta", "cerrada"])
    if tipo == "alarma_manual":
        # Muy rara vez activada
        return "activada" if random.random() < 0.02 else "desactivada"
    if tipo == "movimiento":
        return "detectado" if random.random() < 0.4 else "no_detectado"
    if tipo == "vibracion":
        base = abs(random.gauss(2.0, 1.2))
        if random.random() < 0.07:
            base = random.uniform(7.5, 10.0)
        return round(base, 2)
    if tipo == "humo":
        base = abs(random.gauss(15, 10))
        if random.random() < 0.1:
            base = random.uniform(55, 80)
        return round(base, 1)
    return "n/a"


class SensorThread(threading.Thread):
    def __init__(
        self,
        sensor_id: str,
        tipo: str,
        interval_base: float,
        jitter: float,
        stop_event: threading.Event,
        parque_id: Optional[str] = None,
        ubicacion: Optional[str] = None,
    ):
        super().__init__(daemon=True)
        self.sensor_id = sensor_id
        self.tipo = tipo
        self.interval_base = interval_base
        self.jitter = jitter
        self.stop_event = stop_event
        self.parque_id = parque_id
        self.ubicacion = ubicacion
        self._connection: Optional[pika.BlockingConnection] = None
        self._channel: Optional[pika.channel.Channel] = None

    def _ensure_channel(self):
        if self._connection and self._channel and self._channel.is_open:
            return
        params = pika.URLParameters(RABBITMQ_URL)
        self._connection = pika.BlockingConnection(params)
        self._channel = self._connection.channel()
        self._channel.exchange_declare(exchange=EXCHANGE_NAME, exchange_type="topic", durable=True)

    def run(self):
        while not self.stop_event.is_set():
            try:
                self._ensure_channel()
                val = _valor_random(self.tipo)
                event = RawEvent(
                    sensor_id=self.sensor_id,
                    tipo=self.tipo,
                    valor=val,
                    timestamp=datetime.now(timezone.utc),
                    parque_id=self.parque_id,
                    ubicacion=self.ubicacion,
                )
                body = event.model_dump_json(exclude_none=True)
                rk = f"evento.{self.tipo}"
                props = pika.BasicProperties(
                    content_type="application/json",
                    delivery_mode=2,
                    type=self.tipo,
                    app_id="mon_producers.simulator",
                )
                self._channel.basic_publish(
                    exchange=EXCHANGE_NAME,
                    routing_key=rk,
                    body=body.encode("utf-8"),
                    properties=props,
                )
                print(f"[{self.sensor_id}] -> {rk} {body}")
            except Exception as e:
                print(f"[{self.sensor_id}] Error publicando: {e}. Reintentará en 3s.")
                time.sleep(3)

            # Intervalo con jitter
            sleep_secs = max(0.1, random.uniform(self.interval_base - self.jitter, self.interval_base + self.jitter))
            time.sleep(sleep_secs)

        # Cierre al terminar
        try:
            if self._connection and self._connection.is_open:
                self._connection.close()
        except Exception:
            pass


def start_simulation(
    num_sensors: int = 5,
    tipos: Optional[List[str]] = None,
    interval_base: float = 2.0,
    jitter: float = 1.0,
    duracion: Optional[int] = None,
):
    """
    Inicia múltiples threads de sensores simulados.
    num_sensors: cantidad total de sensores.
    tipos: lista de tipos; si None, se seleccionan aleatoriamente de TIPOS_BASE.
    interval_base: intervalo medio entre eventos por sensor.
    jitter: variación +/- en segundos.
    duracion: si se especifica (segundos), detiene la simulación al cumplirse.
    """
    if tipos is None:
        tipos = random.sample(TIPOS_BASE, k=min(len(TIPOS_BASE), num_sensors))
        # Si hay más sensores que tipos, se repetirán tipos
        while len(tipos) < num_sensors:
            tipos.append(random.choice(TIPOS_BASE))

    stop_event = threading.Event()
    threads: List[SensorThread] = []

    for i in range(num_sensors):
        tipo = tipos[i]
        sensor_id = f"S-{100 + i}"
        t = SensorThread(
            sensor_id=sensor_id,
            tipo=tipo,
            interval_base=interval_base,
            jitter=jitter,
            stop_event=stop_event,
            parque_id="P-01",
            ubicacion=f"Zona-{i+1}",
        )
        t.start()
        threads.append(t)

    print(f"Simulación iniciada con {num_sensors} sensores. Ctrl+C para detener.")
    inicio = time.time()

    try:
        while True:
            time.sleep(1)
            if duracion is not None and (time.time() - inicio) >= duracion:
                print("Duración cumplida, deteniendo simulación...")
                break
    except KeyboardInterrupt:
        print("Interrupción manual, deteniendo...")

    stop_event.set()
    for t in threads:
        t.join(timeout=3.0)
    print("Simulación finalizada.")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Simulador de sensores múltiples")
    parser.add_argument("--num", type=int, default=5, help="Número de sensores")
    parser.add_argument("--interval", type=float, default=2.0, help="Intervalo base entre eventos (segundos)")
    parser.add_argument("--jitter", type=float, default=1.0, help="Jitter +/- (segundos)")
    parser.add_argument("--duracion", type=int, help="Segundos totales a simular (si se omite, corre indefinido)")
    parser.add_argument("--tipos", nargs="*", help=f"Lista opcional de tipos. Disponibles: {', '.join(TIPOS_BASE)}")

    args = parser.parse_args()
    start_simulation(
        num_sensors=args.num,
        tipos=args.tipos,
        interval_base=args.interval,
        jitter=args.jitter,
        duracion=args.duracion,
    )