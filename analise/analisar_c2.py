
#!/usr/bin/env python3
"""Analisa separadamente as três etapas do cenário C2."""

import csv
import math
import statistics
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

PASTA = Path(__file__).resolve().parent.parent / "resultados"

FICHEIROS = [
    PASTA / "C2_monitor-a.csv",
    PASTA / "C2_monitor-b.csv",
]

CENARIOS = [
    ("C2-1 - 10 mensagens/s/sensor", "2026-12-01T23:57:53.993369+00:00"),
    ("C2-2 - 100 mensagens/s/sensor", "2026-12-02T00:01:27.672931+00:00"),
    ("C2-3 - 500 mensagens/s/sensor", "2026-12-02T00:04:38.423733+00:00"),
]

DURACAO = 180


def para_ns(data):
    return int(datetime.fromisoformat(data).timestamp() * 1_000_000_000)


def percentil(valores, p):
    valores = sorted(valores)
    if not valores:
        return float("nan")
    indice = max(0, math.ceil(p / 100 * len(valores)) - 1)
    return valores[indice]


def carregar_dados():
    registos = []

    for ficheiro in FICHEIROS:
        if not ficheiro.exists():
            raise FileNotFoundError(f"Ficheiro não encontrado: {ficheiro}")

        with open(ficheiro, newline="", encoding="utf-8") as f:
            registos.extend(csv.DictReader(f))

    return registos


def analisar(nome, inicio, registos):
    inicio_ns = para_ns(inicio)
    fim_ns = inicio_ns + DURACAO * 1_000_000_000

    dados = [
        r for r in registos
        if inicio_ns <= int(r["t_env_ns"]) < fim_ns
    ]

    if not dados:
        print(f"\n{nome}: sem registos encontrados.")
        return

    latencias = [float(r["latencia_ms"]) for r in dados]

    alarmes = [r for r in dados if r["tipo"] == "alarme"]
    leituras = [r for r in dados if r["tipo"] == "leitura"]

    alarmes_tardios = [r for r in alarmes if r["atrasada"] == "1"]
    alarmes_descartados = [r for r in alarmes if r["descartada"] == "1"]
    leituras_tardias = [r for r in leituras if r["atrasada"] == "1"]

    por_sensor = defaultdict(list)

    for r in dados:
        por_sensor[r["sensor"]].append(
            (int(r["t_rec_ns"]), float(r["latencia_ms"]))
        )

    diferencas = []

    for sequencia in por_sensor.values():
        sequencia.sort()
        diferencas.extend(
            abs(sequencia[i][1] - sequencia[i - 1][1])
            for i in range(1, len(sequencia))
        )

    jitter = statistics.mean(diferencas) if diferencas else 0.0

    por_monitor = defaultdict(int)
    for r in dados:
        por_monitor[r["node"]] += 1

    print("\n" + "=" * 55)
    print(nome)
    print("=" * 55)
    print(f"Mensagens recebidas: {len(dados)}")
    print(f"Leituras: {len(leituras)}")
    print(f"Alarmes: {len(alarmes)}")
    print(f"Alarmes tardios: {len(alarmes_tardios)}")
    print(f"Alarmes descartados: {len(alarmes_descartados)}")
    print(f"Leituras tardias: {len(leituras_tardias)}")
    print(f"Latência média: {statistics.mean(latencias):.3f} ms")
    print(f"Latência máxima: {max(latencias):.3f} ms")
    print(f"P95: {percentil(latencias, 95):.3f} ms")
    print(f"P99: {percentil(latencias, 99):.3f} ms")
    print(f"Jitter médio: {jitter:.3f} ms")
    print("Distribuição pelos monitores:")

    for monitor, quantidade in sorted(por_monitor.items()):
        print(f"  {monitor}: {quantidade} mensagens")


def main():
    registos = carregar_dados()

    print(f"Total de registos carregados: {len(registos)}")

    for nome, inicio in CENARIOS:
        analisar(nome, inicio, registos)


if __name__ == "__main__":
    main()
