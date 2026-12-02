
import csv
import statistics
from pathlib import Path

PASTA = Path(__file__).resolve().parent.parent / "resultados"
FICHEIROS = [
    PASTA / "C3_10min_monitor-a.csv",
    PASTA / "C3_10min_monitor-b.csv",
]

registos = []

for ficheiro in FICHEIROS:
    with ficheiro.open("r", newline="", encoding="utf-8") as f:
        registos.extend(csv.DictReader(f))

def verdadeiro(valor):
    return str(valor).strip().lower() in ("1", "true", "sim", "yes")

def percentil(valores, p):
    valores = sorted(valores)
    if not valores:
        return 0
    posicao = (len(valores) - 1) * p
    inferior = int(posicao)
    superior = min(inferior + 1, len(valores) - 1)
    fracao = posicao - inferior
    return valores[inferior] * (1 - fracao) + valores[superior] * fracao

latencias = [float(r["latencia_ms"]) for r in registos]
leituras = [r for r in registos if r["tipo"] == "leitura"]
alarmes = [r for r in registos if r["tipo"] == "alarme"]

alarmes_tardios = [
    r for r in alarmes
    if verdadeiro(r["atrasada"]) or verdadeiro(r["descartada"])
]

leituras_tardias = [
    r for r in leituras if verdadeiro(r["atrasada"])
]

print("\n========== RESULTADOS C3 ==========")
print(f"Mensagens recebidas/registadas: {len(registos)}")
print(f"Leituras: {len(leituras)}")
print(f"Alarmes: {len(alarmes)}")
print(f"Alarmes tardios/descartados: {len(alarmes_tardios)}")

if alarmes:
    percentagem = len(alarmes_tardios) / len(alarmes) * 100
    print(f"Percentagem de alarmes tardios: {percentagem:.2f}%")

print(f"Leituras tardias: {len(leituras_tardias)}")

if latencias:
    print(f"Latência média: {statistics.mean(latencias):.3f} ms")
    print(f"Latência máxima: {max(latencias):.3f} ms")
    print(f"P95: {percentil(latencias, 0.95):.3f} ms")
    print(f"P99: {percentil(latencias, 0.99):.3f} ms")

    por_sensor = {}
    for r in registos:
        por_sensor.setdefault(r["sensor"], []).append(r)

    variacoes = []
    for mensagens in por_sensor.values():
        mensagens.sort(key=lambda r: int(r["t_rec_ns"]))
        valores = [float(r["latencia_ms"]) for r in mensagens]
        variacoes.extend(
            abs(valores[i] - valores[i - 1])
            for i in range(1, len(valores))
        )

    if variacoes:
        print(f"Jitter médio: {statistics.mean(variacoes):.3f} ms")

print("\nDistribuição pelos monitores:")
for ficheiro in FICHEIROS:
    with ficheiro.open("r", newline="", encoding="utf-8") as f:
        quantidade = sum(1 for _ in csv.DictReader(f))
    print(f"{ficheiro.name}: {quantidade} mensagens")

print("===================================")
