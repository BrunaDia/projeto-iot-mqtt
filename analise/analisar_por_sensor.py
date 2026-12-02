
import csv
from pathlib import Path
import unicodedata

PASTA = Path(__file__).resolve().parent.parent / "resultados"

FICHEIROS = [
    PASTA / "C3_10min_monitor-a.csv",
    PASTA / "C3_10min_monitor-b.csv",
]

registos = []

for ficheiro in FICHEIROS:
    with ficheiro.open("r", newline="", encoding="utf-8") as f:
        registos.extend(csv.DictReader(f))


def normalizar(texto):
    texto = str(texto).strip().lower()
    return "".join(
        c for c in unicodedata.normalize("NFD", texto)
        if unicodedata.category(c) != "Mn"
    )


def percentil(valores, p):
    valores = sorted(valores)
    pos = (len(valores) - 1) * p
    baixo = int(pos)
    cima = min(baixo + 1, len(valores) - 1)
    frac = pos - baixo
    return valores[baixo] * (1 - frac) + valores[cima] * frac


sensores = ["temperatura", "humidade", "pressao"]

print("\n======= RESULTADOS C3 POR SENSOR =======")

for sensor in sensores:
    dados = [
        r for r in registos
        if normalizar(r["sensor"]) == sensor
    ]

    latencias = [
        (int(r["t_rec_ns"]) - int(r["t_env_ns"])) / 1_000_000
        for r in dados
    ]

    ordenados = sorted(dados, key=lambda r: int(r["t_rec_ns"]))

    jitter_valores = []
    latencias_ordenadas = [
        (int(r["t_rec_ns"]) - int(r["t_env_ns"])) / 1_000_000
        for r in ordenados
    ]

    for i in range(1, len(latencias_ordenadas)):
        jitter_valores.append(
            abs(latencias_ordenadas[i] - latencias_ordenadas[i - 1])
        )

    alarmes = [
        r for r in dados
        if normalizar(r["tipo"]) == "alarme"
    ]

    alarmes_tardios = [
        r for r in alarmes
        if (int(r["t_rec_ns"]) - int(r["t_env_ns"])) / 1_000_000 > 200
    ]

    print(f"\n--- {sensor.upper()} ---")
    print(f"Mensagens: {len(dados)}")
    print(f"Latência média: {sum(latencias) / len(latencias):.3f} ms")
    print(f"P95: {percentil(latencias, 0.95):.3f} ms")
    print(
        f"Jitter médio: "
        f"{sum(jitter_valores) / len(jitter_valores):.3f} ms"
        if jitter_valores else "Jitter: sem dados suficientes"
    )
    print(f"Alarmes: {len(alarmes)}")
    print(f"Alarmes tardios: {len(alarmes_tardios)}")

    if alarmes:
        percentagem = len(alarmes_tardios) / len(alarmes) * 100
        print(f"Percentagem de alarmes tardios: {percentagem:.2f}%")
