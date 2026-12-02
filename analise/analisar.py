#!/usr/bin/env python3
"""Agrega CSV dos dois monitores e calcula métricas básicas."""
import argparse
import csv
import glob
import math
import statistics
from collections import defaultdict
from pathlib import Path

def percentile(values, p):
    if not values:
        return float("nan")
    vals = sorted(values)
    index = max(0, math.ceil((p / 100) * len(vals)) - 1)
    return vals[index]

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("ficheiros", nargs="*", help="CSV(s) dos monitores")
    parser.add_argument("--pasta", default=str(Path(__file__).resolve().parent.parent / "resultados"))
    args = parser.parse_args()
    files = args.ficheiros or glob.glob(str(Path(args.pasta) / "resultados_*.csv"))
    rows = []
    for name in files:
        with open(name, newline="", encoding="utf-8") as f:
            rows.extend(csv.DictReader(f))
    if not rows:
        print("Não foram encontrados CSV com dados.")
        return

    latencies = [float(r["latencia_ms"]) for r in rows]
    alarms = [r for r in rows if r["tipo"] == "alarme"]
    late_alarms = [r for r in alarms if r["atrasada"] == "1"]
    readings = [r for r in rows if r["tipo"] == "leitura"]
    late_readings = [r for r in readings if r["atrasada"] == "1"]

    # Jitter: média do valor absoluto da diferença entre latências consecutivas
    # por sensor, ordenadas pelo timestamp de receção.
    by_sensor = defaultdict(list)
    for r in rows:
        by_sensor[r["sensor"]].append((int(r["t_rec_ns"]), float(r["latencia_ms"])))
    diffs = []
    for seq in by_sensor.values():
        seq.sort()
        diffs.extend(abs(seq[i][1] - seq[i-1][1]) for i in range(1, len(seq)))
    jitter = statistics.mean(diffs) if diffs else 0.0

    print(f"Mensagens recebidas: {len(rows)}")
    print(f"Alarmes recebidos: {len(alarms)}")
    print(f"Alarmes acima de 200 ms: {len(late_alarms)} ({100*len(late_alarms)/len(alarms):.2f}% dos alarmes)" if alarms else "Sem alarmes")
    print(f"Leituras acima de 1000 ms: {len(late_readings)}")
    print(f"Latência média: {statistics.mean(latencies):.3f} ms")
    print(f"Latência máxima: {max(latencies):.3f} ms")
    print(f"P95: {percentile(latencies,95):.3f} ms")
    print(f"P99: {percentile(latencies,99):.3f} ms")
    print(f"Jitter médio: {jitter:.3f} ms")
    print("Nota: com subscrição partilhada, lacunas de sequência num único monitor não significam perdas; combinar os CSV dos dois nós.")

if __name__ == "__main__":
    main()
