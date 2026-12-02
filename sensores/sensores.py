
#!/usr/bin/env python3
"""Simulador dos tres sensores IoT com MQTT."""

import argparse
import heapq
import json
import random
import threading
import time
from itertools import count
from datetime import datetime, timezone

import paho.mqtt.client as mqtt


SENSORS = {
    "temperatura": (20.0, 30.0, 35.0, "C"),
    "humidade": (35.0, 65.0, 80.0, "%"),
    "pressao": (990.0, 1020.0, 1040.0, "hPa"),
}

ALARM_PROBABILITY = 0.20
C3_DELAY_PROBABILITY = 0.30
C3_DELAY_MIN = 0.100
C3_DELAY_MAX = 0.400


def sensor_worker(sensor_id, rate, duration, scenario, broker, port):

    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id=f"sensor-{sensor_id}-{random.randint(1000, 9999)}",
        protocol=mqtt.MQTTv311
    )

    client.connect(broker, port, keepalive=60)
    client.loop_start()

    low, high, threshold, unit = SENSORS[sensor_id]

    seq = 0
    interval = 1.0 / rate

    start_at = time.monotonic()
    end_at = start_at + duration
    next_reading_at = start_at
    next_alarm_at = start_at + 1.0

    pending = []
    condition = threading.Condition()
    order = count()
    producer_done = False
    publish_infos = []

    def schedule_message(payload, qos):

        topic = f"sensores/{sensor_id}"

        delay = 0.0

        if scenario == "C3" and random.random() < C3_DELAY_PROBABILITY:
            delay = random.uniform(C3_DELAY_MIN, C3_DELAY_MAX)

        publish_at = time.monotonic() + delay

        with condition:
            heapq.heappush(
                pending,
                (publish_at, next(order), topic, payload, qos)
            )
            condition.notify()

    def publisher_worker():

        while True:

            with condition:

                while not pending and not producer_done:
                    condition.wait()

                if not pending and producer_done:
                    break

                publish_at, _, topic, payload, qos = pending[0]

                remaining = publish_at - time.monotonic()

                if remaining > 0:
                    condition.wait(timeout=remaining)
                    continue

                heapq.heappop(pending)

            try:
                info = client.publish(topic, payload, qos=qos)
                publish_infos.append(info)

            except Exception as exc:
                print(f"{sensor_id}: erro ao publicar: {exc}")

    publisher = threading.Thread(target=publisher_worker)
    publisher.start()

    try:

        while time.monotonic() < end_at:

            now = time.monotonic()

            if now >= next_reading_at:

                seq += 1

                value = round(
                    random.uniform(low, min(high, threshold - 0.1)), 2
                )

                payload = {
                    "id": sensor_id,
                    "seq": seq,
                    "tipo": "leitura",
                    "valor": value,
                    "unidade": unit,
                    "t_env_ns": time.time_ns(),
                    "cenario": scenario,
                }

                schedule_message(json.dumps(payload), qos=0)

                next_reading_at += interval

                if next_reading_at < now - interval:
                    next_reading_at = now + interval

            if now >= next_alarm_at:

                while next_alarm_at <= now and next_alarm_at < end_at:
                    next_alarm_at += 1.0

                if random.random() < ALARM_PROBABILITY:

                    seq += 1

                    value = round(
                        random.uniform(threshold + 0.1, threshold + 5.0), 2
                    )

                    payload = {
                        "id": sensor_id,
                        "seq": seq,
                        "tipo": "alarme",
                        "valor": value,
                        "unidade": unit,
                        "t_env_ns": time.time_ns(),
                        "cenario": scenario,
                    }

                    schedule_message(json.dumps(payload), qos=1)

            time.sleep(0.0005)

    finally:

        generation_end = time.monotonic()

        with condition:
            producer_done = True
            condition.notify_all()

        publisher.join()

        # Aguarda a confirmação das mensagens QoS 1.
        for info in publish_infos:
            if info.rc == mqtt.MQTT_ERR_SUCCESS:
                info.wait_for_publish(timeout=5)

        client.disconnect()
        client.loop_stop()

    elapsed = generation_end - start_at

    print(
        f"{sensor_id}: {seq} mensagens geradas | "
        f"geração: {elapsed:.3f}s | "
        f"fila esvaziada."
    )


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("--broker", default="192.168.160.1")
    parser.add_argument("--port", type=int, default=1883)

    parser.add_argument(
        "--cenario",
        choices=["C1", "C2", "C3"],
        required=True
    )

    parser.add_argument(
        "--taxa",
        type=int,
        default=1,
        help="leituras por segundo por sensor"
    )

    parser.add_argument(
        "--duracao",
        type=int,
        default=60,
        help="duracao da simulacao em segundos"
    )

    args = parser.parse_args()

    if args.taxa <= 0 or args.duracao <= 0:
        parser.error("--taxa e --duracao têm de ser positivos")

    print(
        f"Início {datetime.now(timezone.utc).isoformat()} | "
        f"{args.cenario} | "
        f"{args.taxa} leituras/s/sensor | "
        f"{args.duracao}s"
    )

    threads = []

    for sensor_id in SENSORS:

        thread = threading.Thread(
            target=sensor_worker,
            args=(
                sensor_id,
                args.taxa,
                args.duracao,
                args.cenario,
                args.broker,
                args.port
            ),
            daemon=False
        )

        thread.start()
        threads.append(thread)

    for thread in threads:
        thread.join()

    print("Simulação terminada.")


if __name__ == "__main__":
    main()
