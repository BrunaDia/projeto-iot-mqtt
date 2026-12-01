#!/usr/bin/env python3
"""Simulador dos três sensores IoT. Executar no Windows com Python + paho-mqtt."""
import argparse
import json
import random
import threading
import time
from datetime import datetime, timezone

import paho.mqtt.client as mqtt

SENSORS = {
    "temperatura": (20.0, 30.0, 35.0, "C"),
    "humidade": (35.0, 65.0, 80.0, "%"),
    "pressao": (990.0, 1020.0, 1040.0, "hPa"),
}

def sensor_worker(sensor_id, rate, duration, scenario, broker, port):
    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id=f"sensor-{sensor_id}-{random.randint(1000,9999)}",
        protocol=mqtt.MQTTv311
    )
    client.connect(broker, port, keepalive=60)
    client.loop_start()

    low, high, threshold, unit = SENSORS[sensor_id]
    seq = 0
    interval = 1.0 / rate
    end_at = time.monotonic() + duration
    next_at = time.monotonic()

    while time.monotonic() < end_at:
        now = time.monotonic()
        if now < next_at:
            time.sleep(min(next_at - now, 0.01))
            continue
        next_at += interval
        seq += 1

        # A maioria das leituras fica na zona normal; 20% gera alarme.
        if random.random() < 0.20:
            value = round(random.uniform(threshold + 0.1, threshold + 5.0), 2)
            kind = "alarme"
            qos = 1
        else:
            value = round(random.uniform(low, min(high, threshold - 0.1)), 2)
            kind = "leitura"
            qos = 0

        # Timestamp de envio é capturado antes do atraso artificial.
        t_env_ns = time.time_ns()
        payload = {
            "id": sensor_id,
            "seq": seq,
            "tipo": kind,
            "valor": value,
            "unidade": unit,
            "t_env_ns": t_env_ns,
            "cenario": scenario,
        }

        if scenario == "C3" and random.random() < 0.30:
            time.sleep(random.uniform(0.100, 0.400))

        topic = f"sensores/{sensor_id}"
        info = client.publish(topic, json.dumps(payload), qos=qos)
        info.wait_for_publish(timeout=2)

    client.loop_stop()
    client.disconnect()
    print(f"{sensor_id}: {seq} mensagens publicadas.")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--broker", default="192.168.160.1")
    parser.add_argument("--port", type=int, default=1883)
    parser.add_argument("--cenario", choices=["C1", "C2", "C3"], required=True)
    parser.add_argument("--taxa", type=int, default=1, help="mensagens por segundo por sensor")
    parser.add_argument("--duracao", type=int, default=60, help="segundos")
    args = parser.parse_args()

    if args.taxa <= 0 or args.duracao <= 0:
        parser.error("--taxa e --duracao têm de ser positivos")

    print(f"Início {datetime.now(timezone.utc).isoformat()} | {args.cenario} | {args.taxa} msg/s/sensor | {args.duracao}s")
    threads = []
    for sensor_id in SENSORS:
        t = threading.Thread(
            target=sensor_worker,
            args=(sensor_id, args.taxa, args.duracao, args.cenario, args.broker, args.port),
            daemon=False
        )
        t.start()
        threads.append(t)
    for t in threads:
        t.join()
    print("Simulação terminada.")

if __name__ == "__main__":
    main()
