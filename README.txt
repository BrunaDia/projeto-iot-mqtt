# Projeto IoT distribuído com MQTT

## Arquitetura preparada
- Broker Mosquitto no Windows: `192.168.160.1:1883`
- Monitor-A e Monitor-B: Ubuntu Server, subscrição partilhada `$share/monitores/sensores/#`
- Sensores simulados no Windows: temperatura, humidade e pressão.

## Atenção à medição
Os timestamps `t_env_ns` e `t_rec_ns` usam relógio de parede (`time.time_ns`) em máquinas diferentes. Antes de medir latência unidirecional, confirmar sincronização dos relógios (Windows NTP e `timedatectl` nas VMs) e registar a incerteza. Os resultados de ensaios sem sincronização confirmada não devem ser apresentados como latência unidirecional rigorosa.

## Preparação dos monitores (em ambas as VMs)
```bash
mkdir -p ~/projeto/monitores ~/projeto/logs
python3 -m venv ~/projeto/.venv
~/projeto/.venv/bin/pip install paho-mqtt
cp monitor.py ~/projeto/monitores/monitor.py
```
O monitor usa o broker em `192.168.160.1`. Pode ser alterado com `MQTT_BROKER`.

## Executar monitor
Em cada VM, numa janela de terminal:
```bash
~/projeto/.venv/bin/python ~/projeto/monitores/monitor.py
```
Parar com Ctrl+C. Os CSV ficam em `~/projeto/logs/`.

## Executar sensores no Windows
Instalar dependência:
```powershell
py -m pip install paho-mqtt
```
Abrir PowerShell na pasta `sensores` e executar:
```powershell
py sensores.py --cenario C1 --taxa 1 --duracao 60
py sensores.py --cenario C2 --taxa 10 --duracao 60
py sensores.py --cenario C2 --taxa 100 --duracao 60
py sensores.py --cenario C2 --taxa 500 --duracao 60
py sensores.py --cenario C3 --taxa 1 --duracao 60
```
Estes são ensaios curtos de verificação. Para o protocolo final, usar as durações previstas no guião (10 min por execução, e etapas de carga de 3 min), se o equipamento aguentar. Fazer três repetições dos cenários principais, guardar os CSV e registar data/hora e parâmetros.

## Analisar CSV
Copiar os CSV de ambas as VMs para a mesma pasta no Windows ou executar o analisador em Linux:
```bash
python3 analisar.py --pasta ~/projeto/logs
```

## Teste de failover
1. Iniciar o monitor na Monitor-A e na Monitor-B.
2. Executar sensores C1.
3. Confirmar que ambos os nós recebem parte das mensagens (partilha).
4. Parar o processo do monitor na Monitor-A com Ctrl+C.
5. Continuar a publicar sensores.
6. Confirmar que a Monitor-B continua a receber e a guardar mensagens.

A subscrição partilhada distribui cada publicação por um dos consumidores ativos; não replica todas as mensagens para ambos. O broker continua a ser um ponto único de falha neste protótipo.

## Limitações importantes para o relatório
- Broker e sensores estão no Windows host; monitores em VMs na mesma máquina física.
- A rede VMware é virtual, não uma rede física entre servidores independentes.
- O failover demonstrado é de consumidor/monitor, não de broker.
- `C3` injeta atraso antes da publicação, depois de capturar `t_env_ns`.
- O script básico não simula perda/duplicação deliberada; esses testes devem ser acrescentados e documentados separadamente se forem exigidos.
- Nunca inventar resultados: usar apenas os CSV efetivamente recolhidos.
