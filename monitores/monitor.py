
#!/usr/bin/env python3
"""Monitor MQTT distribuído. Executar em cada VM Ubuntu."""

import csv
import json
import os
import signal
import socket
import time
from datetime import datetime
from pathlib import Path

import paho.mqtt.client as mqtt

BROKER = os.getenv("MQTT_BROKER", "192.168.160.1")
PORT = int(os.getenv("MQTT_PORT", "1883"))
TOPIC = "$share/monitores/sensores/#"

DEADLINE_ALARM_MS = 200.0
DEADLINE_READING_MS = 1000.0

NODE = socket.gethostname()
LOG_DIR = Path.home() / "projeto" / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
CSV_PATH = LOG_DIR / f"resultados_{NODE}_{stamp}.csv"

running = True
count = 0
late_alarm_count = 0
late_reading_count = 0
invalid_count = 0

def stop_handler(signum, frame):
    global running
    running = False

signal.signal(signal.SIGINT, stop_handler)
signal.signal(signal.SIGTERM, stop_handler)

csv_file = CSV_PATH.open("w", newline="", encoding="utf-8")
writer = csv.writer(csv_file)

writer.writerow([
    "node", "topic", "sensor", "seq", "tipo", "valor",
    "t_env_ns", "t_rec_ns", "latencia_ms", "deadline_ms",
    "atrasada", "descartada", "qos"
])
csv_file.flush()


def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code == 0:
        print(f"[{NODE}] Ligado a {BROKER}:{PORT}")
        client.subscribe(TOPIC, qos=1)
        print(f"[{NODE}] Subscrito em {TOPIC}")
    else:
        print(f"[{NODE}] Falha MQTT: {reason_code}")


def on_message(client, userdata, msg):
    global count, late_alarm_count, late_reading_count, invalid_count

    t_rec_ns = time.time_ns()

    try:
        data = json.loads(msg.payload.decode("utf-8"))

        sensor = str(data["id"])
        seq = int(data["seq"])
        tipo = str(data["tipo"])
        valor = data["valor"]
        t_env_ns = int(data["t_env_ns"])

        latency_ms = (t_rec_ns - t_env_ns) / 1_000_000

        if tipo == "alarme":
            deadline = DEADLINE_ALARM_MS
            late = latency_ms > deadline
            discarded = late

            if late:
                late_alarm_count += 1

        elif tipo == "leitura":
            deadline = DEADLINE_READING_MS
            late = latency_ms > deadline
            discarded = False

            if late:
                late_reading_count += 1

        else:
            raise ValueError(f"Tipo de mensagem desconhecido: {tipo}")

        writer.writerow([
            NODE, msg.topic, sensor, seq, tipo, valor,
            t_env_ns, t_rec_ns, round(latency_ms, 3),
            deadline, int(late), int(discarded), msg.qos
        ])

        count += 1

        if count % 100 == 0:
            csv_file.flush()
            print(
                f"[{NODE}] {count} mensagens; "
                f"alarmes tardios={late_alarm_count}; "
                f"leituras tardias={late_reading_count}"
            )

    except Exception as exc:
        invalid_count += 1
        print(f"[{NODE}] Mensagem inválida em {msg.topic}: {exc}")


client = mqtt.Client(
    callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
    client_id=f"monitor-{NODE}",
    protocol=mqtt.MQTTv311
)

client.on_connect = on_connect
client.on_message = on_message
client.reconnect_delay_set(min_delay=1, max_delay=10)

print(f"A iniciar {NODE}; CSV: {CSV_PATH}")

try:
    client.connect(BROKER, PORT, keepalive=60)
    client.loop_start()

    while running:
        time.sleep(0.5)

except KeyboardInterrupt:
    pass

except Exception as exc:
    print(f"Erro de execução: {exc}")

finally:
    try:
        client.disconnect()
        client.loop_stop()
    finally:
        csv_file.flush()
        csv_file.close()

    print(
        f"Terminado: {count} mensagens; "
        f"alarmes tardios={late_alarm_count}; "
        f"leituras tardias={late_reading_count}; "
        f"inválidas={invalid_count}"
    )
