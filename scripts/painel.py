#!/usr/bin/env python3
"""Painel do ZenFone: saude do celular e monitor de hosts (ping ou HTTP 200).

Uso: painel.py           serve a pagina e verifica os hosts
     painel.py testar    faz uma verificacao de cada coisa e sai
     painel.py enviar    verifica os hosts, envia um resumo para a nuvem e sai

Envio para a nuvem (opcional): so acontece se existirem os arquivos
~/monitor/nuvem-url e ~/monitor/chave-nuvem. Vao os nomes dos hosts e a
situacao de cada um, nunca os enderecos, e os nomes e temperaturas dos
comodos.

So para a rede de casa: a pagina nao tem senha. Nao abra a porta no roteador.
Temperatura dos comodos (opcional): so aparece se existirem o ar_lg.py ao
lado deste arquivo e a chave em ~/monitor/chave-lg. So leitura; os nomes e as
temperaturas ficam no celular e nao vao no resumo para a nuvem.

Usa apenas a biblioteca padrao do Python.
"""
import csv
import ctypes
import html
import json
import os
import re
import subprocess
import sys
import threading
import time
import urllib.request
from collections import deque
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

try:
    import ar_lg  # leitura dos ar-condicionados LG, opcional
except ImportError:
    ar_lg = None

PASTA = os.path.expanduser("~/monitor")
SAUDE = os.path.join(PASTA, "saude.csv")
HOSTS = os.path.join(PASTA, "hosts.txt")
EVENTOS = os.path.join(PASTA, "hosts-eventos.csv")
LATENCIA = os.path.join(PASTA, "latencia.csv")
FATIA_LATENCIA = 60   # cada ponto do grafico e a media de 1 min
LINHAS_LATENCIA = 10000  # guarda 24 h de ate 6 hosts de ping
NUVEM_URL = os.path.join(PASTA, "nuvem-url")
NUVEM_CHAVE = os.path.join(PASTA, "chave-nuvem")
INTERVALO_NUVEM = 60  # segundos entre envios para a nuvem
COMODOS = os.path.join(PASTA, "comodos.csv")
INTERVALO_AR = 300    # segundos entre consultas a LG
ESPERA_LIMITE_AR = 1800  # pausa quando a LG diz que houve consultas demais
AR_ATRASADO = 900     # s sem leitura do ar
LINHAS_COMODOS = 3000  # guarda 24 h de ate 10 ares

PORTA = 8080
INTERVALO = 10       # segundos entre verificacoes por ping
INTERVALO_HTTP = 60  # segundos entre verificacoes HTTP
FALHAS_PARA_CAIR = {"ping": 5, "http": 3}  # falhas seguidas para marcar como fora
ESPERA = 10          # tempo maximo de cada verificacao
AGENTE = "zenfone-painel/1.0"

# Limites de atencao (amarelo) e de problema (vermelho).
TEMP_ALTA, TEMP_CRITICA = 40, 45       # graus da bateria
MEMORIA_BAIXA = 150                    # MB disponiveis
LENTO_MS = {"ping": 200, "http": 2000}
SAUDE_ATRASADA = 660                   # s sem leitura do monitor.sh

ERROS = {"gaierror": "endereço não encontrado (DNS)",
         "ConnectionRefusedError": "conexão recusada",
         "ConnectionResetError": "conexão interrompida",
         "RemoteDisconnected": "conexão interrompida",
         "TimeoutError": "tempo esgotado", "timeout": "tempo esgotado",
         "SSLCertVerificationError": "certificado inválido",
         "SSLError": "erro de TLS", "OSError": "rede indisponível"}

trava = threading.Lock()
estado = {}          # (nome, tipo, alvo) -> dados do host
cpu_anterior = None
erro_hosts = []
amostras = {}        # nome -> pings da fatia atual, em ms
fatia_atual = None
comodos = {}         # nome do ar -> ultima leitura
erro_ar = ""


def agora():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def ler_hosts():
    """Uma linha por host: nome | ping ou http | endereco"""
    hosts, erros = [], []
    try:
        with open(HOSTS, encoding="utf-8") as arq:
            for numero, linha in enumerate(arq, 1):
                linha = linha.strip()
                if not linha or linha.startswith("#"):
                    continue
                partes = [p.strip() for p in linha.split("|")]
                valido = len(partes) == 3 and all(partes)
                if valido and partes[1] == "http":
                    valido = partes[2].startswith(("http://", "https://"))
                elif valido:
                    # "-" no inicio viraria opcao do ping.
                    valido = partes[1] == "ping" and not partes[2].startswith("-")
                if valido:
                    hosts.append(tuple(partes))
                else:
                    erros.append(numero)
    except FileNotFoundError:
        pass
    return hosts, erros


def verificar(tipo, alvo):
    """Devolve (ok, detalhe)."""
    inicio = time.monotonic()
    try:
        if tipo == "ping":
            r = subprocess.run(["ping", "-c", "1", "-W", "5", alvo],
                               capture_output=True, timeout=ESPERA)
            if r.returncode != 0:
                return False, "sem resposta"
            # O tempo do proprio ping: sem a demora de abrir o programa.
            medido = re.search(rb"time[=<]([0-9.]+) ?ms", r.stdout)
            if medido:
                return True, "%d ms" % round(float(medido.group(1)))
        else:
            pedido = urllib.request.Request(alvo, headers={"User-Agent": AGENTE})
            with urllib.request.urlopen(pedido, timeout=ESPERA) as resposta:
                if resposta.status != 200:
                    return False, "HTTP %d" % resposta.status
    except urllib.error.HTTPError as e:
        return False, "HTTP %d" % e.code
    except subprocess.TimeoutExpired:
        return False, "tempo esgotado"
    except Exception as e:  # qualquer outro erro conta como falha
        tipo_erro = type(getattr(e, "reason", e)).__name__
        return False, ERROS.get(tipo_erro, "erro: " + tipo_erro)
    return True, "%d ms" % ((time.monotonic() - inicio) * 1000)


def ler_eventos():
    try:
        with open(EVENTOS, newline="", encoding="utf-8") as arq:
            return [l for l in csv.reader(arq) if len(l) == 3]
    except FileNotFoundError:
        return []


def gravar_evento(nome, situacao, quando):
    with open(EVENTOS, "a", newline="", encoding="utf-8") as arq:
        csv.writer(arq).writerow([quando, nome, situacao])


def registrar(chave, ok, detalhe, quando):
    """Atualiza o host e grava quando ele cai ou volta."""
    nome = chave[0]
    h = estado.get(chave)
    if h is None:
        h = estado[chave] = {"fora": False, "desde": "", "falhas": 0,
                             "primeira_falha": "", "historico": deque(maxlen=60)}
        # Recupera uma queda ainda aberta de antes de reiniciar o painel.
        for data, n, situacao in ler_eventos():
            if n == nome:
                h["fora"], h["desde"] = situacao == "caiu", data
    h["detalhe"], h["quando"] = detalhe, quando
    h["verificado"] = time.monotonic()
    h["verificado_em"] = time.time()
    h["historico"].append(ok)
    if ok and chave[1] == "ping":
        try:
            amostras.setdefault(nome, []).append(int(detalhe.split()[0]))
        except (ValueError, IndexError):
            pass
    if ok:
        h["falhas"] = 0
        if h["fora"]:
            h["fora"], h["desde"] = False, quando
            gravar_evento(nome, "voltou", quando)
        return
    if h["falhas"] == 0:
        h["primeira_falha"] = quando
    h["falhas"] += 1
    if not h["fora"] and h["falhas"] >= FALHAS_PARA_CAIR[chave[1]]:
        h["fora"], h["desde"] = True, h["primeira_falha"]
        gravar_evento(nome, "caiu", h["desde"])


def gravar_latencia(quando):
    """Na virada de cada fatia, grava a media de cada host e limita o arquivo."""
    global fatia_atual
    fatia = int(time.time() // FATIA_LATENCIA)
    if fatia_atual is not None and fatia != fatia_atual and amostras:
        with open(LATENCIA, "a", newline="", encoding="utf-8") as arq:
            escritor = csv.writer(arq)
            for nome, ms in amostras.items():
                escritor.writerow([quando, nome, round(sum(ms) / len(ms))])
        amostras.clear()
        if os.path.getsize(LATENCIA) > 600000:
            with open(LATENCIA, encoding="utf-8") as arq:
                ultimas = deque(arq, maxlen=LINHAS_LATENCIA)
            with open(LATENCIA + ".novo", "w", encoding="utf-8") as arq:
                arq.writelines(ultimas)
            os.replace(LATENCIA + ".novo", LATENCIA)
    fatia_atual = fatia


def ler_latencia():
    try:
        with open(LATENCIA, newline="", encoding="utf-8") as arq:
            return [l for l in csv.reader(deque(arq, maxlen=LINHAS_LATENCIA)) if len(l) == 3]
    except FileNotFoundError:
        return []


def na_hora(chave):
    """O ping vai em toda rodada; o HTTP, so a cada INTERVALO_HTTP."""
    h = estado.get(chave)
    if chave[1] != "http" or h is None:
        return True
    return time.monotonic() - h["verificado"] >= INTERVALO_HTTP - INTERVALO / 2


def rodada():
    global erro_hosts
    hosts, erros = ler_hosts()
    resultados = {}
    vez = [h for h in hosts if na_hora(h)]
    fios = [threading.Thread(target=lambda h=h: resultados.update({h: verificar(h[1], h[2])}),
                             daemon=True) for h in vez]
    for f in fios:
        f.start()
    limite = time.monotonic() + ESPERA * 3
    for f in fios:
        f.join(max(0, limite - time.monotonic()))
    quando = agora()
    with trava:
        erro_hosts = erros
        for chave in list(estado):
            if chave not in hosts:
                del estado[chave]
        for h in vez:
            ok, detalhe = resultados.get(h, (False, "tempo esgotado"))
            registrar(h, ok, detalhe, quando)
        gravar_latencia(quando)


def vigiar():
    while True:
        inicio = time.monotonic()
        try:
            rodada()
        except Exception as e:  # o monitor nao pode parar por um erro
            print(agora(), "erro na verificacao:", e, flush=True)
        time.sleep(max(5, INTERVALO - (time.monotonic() - inicio)))


def ler_texto(caminho):
    try:
        with open(caminho, encoding="utf-8") as arq:
            return arq.read().strip()
    except OSError:
        return ""


def comodos_nuvem():
    """Ultima temperatura de cada comodo que ja teve leitura."""
    with trava:
        itens = sorted(comodos.items())
    series = ler_comodos()
    lista = []
    for nome, c in itens:
        graus, quando = c["graus"], c["quando"]
        if graus is None and series.get(nome):
            graus, quando = float(series[nome][-1]["graus"]), series[nome][-1]["data"]
        if graus is None:  # nunca deu leitura (ar desativado)
            continue
        item = {"nome": nome, "graus": graus, "lido_em": quando,
                "ar": {"POWER_ON": "ligado", "POWER_OFF": "desligado"}.get(
                    c["ligado"], "não informado")}
        if c["falha"]:
            item["sem_leitura_nova"] = True  # "graus" e da hora em lido_em
        lista.append(item)
    return lista


def latencia_nuvem():
    """nome -> latencia media (ms) dos ultimos 5 min, para o grafico da nuvem."""
    medias = {}
    for nome, pontos in latencias().items():
        ms = [int(x["ms"]) for x in pontos if segundos_desde(x["data"]) <= 300]
        if ms:
            medias[nome] = round(sum(ms) / len(ms))
    return medias


def resumo_nuvem():
    """O que vai para a nuvem: sem enderecos e sem detalhes de rede."""
    with trava:
        hosts = []
        for (nome, _, _), h in estado.items():
            item = {"nome": nome, "situacao": "fora" if h["fora"] else
                    "falhando" if h["falhas"] else "no ar"}
            if h["fora"]:
                item["desde"] = h["desde"]
            hosts.append(item)
    u = (ler_saude(1) or [{}])[0]
    return {"hosts": hosts,
            "celular": {c: u.get(c) for c in
                        ("data", "bateria", "temperatura", "estado", "memoria_mb")},
            "comodos": comodos_nuvem(),
            "latencia": latencia_nuvem(),
            "quedas_recentes": [dict(zip(("data", "nome", "situacao"), l))
                                for l in ler_eventos()[-10:]]}


def enviar():
    """Envia o resumo. Devolve "ok", o erro, ou None se nao foi configurado."""
    url, chave = ler_texto(NUVEM_URL), ler_texto(NUVEM_CHAVE)
    if not url or not chave:
        return None
    # A chave so sai por HTTPS.
    if not url.startswith("https://"):
        return "o endereço em nuvem-url precisa começar com https://"
    try:
        pedido = urllib.request.Request(
            url, data=json.dumps(resumo_nuvem()).encode("utf-8"),
            headers={"User-Agent": AGENTE, "Content-Type": "application/json",
                     "Authorization": "Bearer " + chave})
        with urllib.request.urlopen(pedido, timeout=ESPERA):
            return "ok"
    except urllib.error.HTTPError as e:
        return "HTTP %d" % e.code
    except Exception as e:
        tipo_erro = type(getattr(e, "reason", e)).__name__
        return ERROS.get(tipo_erro, "erro: " + tipo_erro)


def enviar_sempre():
    anterior = None
    while True:
        time.sleep(INTERVALO_NUVEM)
        try:
            resultado = enviar()
        except Exception as e:  # o envio nao pode parar por um erro
            resultado = "erro: %s" % e
        # So registra quando muda, para o log nao crescer sem parar.
        if resultado != anterior and resultado is not None:
            print(agora(), "envio para a nuvem:", resultado, flush=True)
        anterior = resultado


def gravar_comodos(linhas):
    """Acrescenta [data, nome, graus] e limita o tamanho do arquivo."""
    if not linhas:
        return
    with open(COMODOS, "a", newline="", encoding="utf-8") as arq:
        csv.writer(arq).writerows(linhas)
    if os.path.getsize(COMODOS) > 200000:
        with open(COMODOS, encoding="utf-8") as arq:
            ultimas = deque(arq, maxlen=LINHAS_COMODOS)
        with open(COMODOS + ".novo", "w", encoding="utf-8") as arq:
            arq.writelines(ultimas)
        os.replace(COMODOS + ".novo", COMODOS)


def ler_ares():
    """Uma consulta a LG. Devolve quantos segundos esperar ate a proxima."""
    global erro_ar
    token = ler_texto(ar_lg.CHAVE)
    if not token:
        with trava:
            comodos.clear()
            erro_ar = ""
        return INTERVALO_AR
    try:
        aparelhos = ar_lg.pedir("devices", token) or []
    except Exception as e:  # sem internet, chave recusada etc.
        texto = ar_lg.motivo(e)
        with trava:
            erro_ar = texto
        return ESPERA_LIMITE_AR if "codigo 1306:" in texto else INTERVALO_AR
    espera, novos, linhas, quando = INTERVALO_AR, {}, [], agora()
    for ar in aparelhos:
        info = ar.get("deviceInfo", {})
        if info.get("deviceType") != "DEVICE_AIR_CONDITIONER":
            continue
        nome = info.get("alias") or info.get("modelName") or "ar"
        with trava:
            antes = comodos.get(nome, {})
        # Sem leitura nova, mantem a ultima, com a hora dela.
        item = {"graus": antes.get("graus"), "quando": antes.get("quando", ""),
                "ligado": "", "falha": ""}
        try:
            estado = ar_lg.pedir("devices/%s/state" % ar["deviceId"], token) or {}
            if isinstance(estado, list):  # uma unidade interna por item
                estado = estado[0] if estado else {}
            graus = ar_lg.graus_c(estado)
            if graus is None:
                item["falha"] = "temperatura não informada"
            else:
                item.update(graus=float(graus), quando=quando)
                linhas.append([quando, nome, graus])
            item["ligado"] = (estado.get("operation") or {}).get("airConOperationMode", "")
        except Exception as e:
            texto = ar_lg.motivo(e)
            if "codigo 1306:" in texto:
                espera = ESPERA_LIMITE_AR
            item["falha"] = "desconectado" if "codigo 1222:" in texto else texto
        novos[nome] = item
    gravar_comodos(linhas)
    with trava:
        comodos.clear()
        comodos.update(novos)
        erro_ar = ""
    return espera


def vigiar_ares():
    anterior = ""
    while True:
        try:
            espera = ler_ares()
        except Exception as e:  # a consulta nao pode parar por um erro
            espera = INTERVALO_AR
            print(agora(), "erro na leitura dos ares:", e, flush=True)
        # So registra quando muda, para o log nao crescer sem parar.
        if erro_ar != anterior:
            print(agora(), "consulta a LG:", erro_ar or "ok", flush=True)
            anterior = erro_ar
        time.sleep(espera)


def ler_comodos():
    """nome -> leituras gravadas."""
    series = {}
    try:
        with open(COMODOS, newline="", encoding="utf-8") as arq:
            for l in csv.reader(deque(arq, maxlen=LINHAS_COMODOS)):
                if len(l) == 3:
                    series.setdefault(l[1], []).append({"data": l[0], "graus": l[2]})
    except FileNotFoundError:
        pass
    return series


def bloco_comodos():
    """Temperatura de cada comodo com ar; vazio se nao foi configurado."""
    with trava:
        itens, erro = sorted(comodos.items()), erro_ar
    if not itens and not erro:
        return ""
    p = ["<h2>❄️ Cômodos</h2>"]
    if erro:
        p.append("<div>%s</div>" % marca("alerta", "Sem consultar a LG: " + html.escape(erro)))
    series = ler_comodos()
    for nome, c in itens:
        # Depois de reiniciar o painel, a ultima leitura vem do arquivo.
        graus, quando = c["graus"], c["quando"]
        if graus is None and series.get(nome):
            graus, quando = float(series[nome][-1]["graus"]), series[nome][-1]["data"]
        # Um ar que nunca deu leitura (desativado) nao aparece.
        if graus is None:
            continue
        valor = "%s &deg;C" % num(graus)
        situacao = [{"POWER_ON": "ligado", "POWER_OFF": "desligado"}.get(c["ligado"], "")]
        if c["falha"]:
            situacao.append(html.escape(c["falha"]))
        idade = segundos_desde(quando)
        velho = ""
        if idade is not None and (c["falha"] or idade > AR_ATRASADO):
            velho = data_br(quando)
        texto = " · ".join([valor] + [x for x in situacao if x])
        p.append(grafico(series.get(nome, []), "graus", html.escape(nome), texto,
                         15, 40, "&deg;C", velho))
    # So o titulo: nenhum ar com leitura e nenhum erro.
    return "".join(p) if len(p) > 1 else ""


def memoria():
    """(disponivel, total) em MB, ou None.

    Disponivel = livre + cache de arquivos + slab recuperavel, como no
    monitor.sh. O kernel 3.10 nao informa MemAvailable, e so a memoria livre
    deixa de fora o cache, que o Android libera quando precisa.
    """
    try:
        with open("/proc/meminfo") as f:
            kb = {l.split(":")[0]: int(l.split()[1]) for l in f}
        disponivel = sum(kb[c] for c in
                         ("MemFree", "Active(file)", "Inactive(file)", "SReclaimable"))
        return disponivel // 1024, kb["MemTotal"] // 1024
    except (OSError, KeyError, IndexError, ValueError):
        return None


def carga():
    """Carga media de 1 e 5 min pela chamada sysinfo, ou None.

    O Python do Termux nao tem os.getloadavg.
    """
    try:
        # struct sysinfo: long uptime; unsigned long loads[3]; ...
        buf = ctypes.create_string_buffer(256)
        if ctypes.CDLL(None).sysinfo(buf) != 0:
            return None
        v = (ctypes.c_ulong * 4).from_buffer(buf)
        return v[1] / 65536, v[2] / 65536
    except (OSError, AttributeError):
        return None


def cpu():
    """Uso da CPU desde a ultima chamada; se o Android bloquear, a carga media."""
    global cpu_anterior
    try:
        with open("/proc/stat") as arq:
            v = [int(x) for x in arq.readline().split()[1:9]]
        total, parado = sum(v), v[3] + v[4]
        antes, cpu_anterior = cpu_anterior, (total, parado)
        if antes is None or total <= antes[0]:
            return "CPU", "medindo"
        uso = 100 * (1 - (parado - antes[1]) / (total - antes[0]))
        return "CPU", "%.0f%%" % min(100, max(0, uso))
    except (OSError, ValueError, IndexError):
        pass
    c = carga()
    if c is None:
        return "CPU", "sem acesso"
    return ("Carga da CPU", "%s de %d <small>(5 min: %s)</small>"
            % (num(c[0]), os.cpu_count() or 1, num(c[1])))


def ler_saude(linhas=300):
    """Ultimas leituras do monitor.sh (24 h sao 288)."""
    try:
        with open(SAUDE, encoding="utf-8") as arq:
            cabecalho = arq.readline().strip().split(",")
            ultimas = deque(arq, maxlen=linhas)
    except FileNotFoundError:
        return []
    return [dict(zip(cabecalho, l.strip().split(","))) for l in ultimas]


ESTILO = """body{font:1rem system-ui,sans-serif;margin:0 auto;padding:12px;max-width:640px;
color:#1b1b1b;background:#fafafa}h1,.resumo{font-size:1.4rem}h1{margin:0}
h2{font-size:1rem;margin:24px 0 4px}small{font-size:.8rem;color:#666}
.l{display:flex;justify-content:space-between;align-items:baseline;gap:12px}
.l>:last-child{text-align:right}.item{padding:8px 0;border-bottom:1px solid #ddd}
.ok{color:#137333}.alerta{color:#8a5a00}.fora{color:#b3261e;font-weight:bold}
.resumo{font-weight:bold;margin:8px 0}
.velho{opacity:.6}.velho b{font-weight:400}.lat{margin-top:4px}.lat polyline{stroke-width:1}
svg{display:block;width:100%;height:48px;margin:4px 0;background:rgba(128,128,128,.08)}
polyline{fill:none;stroke:#1a73e8;stroke-width:1.5;vector-effect:non-scaling-stroke}
.h{display:flex;gap:1px;align-items:flex-end;height:14px;margin:4px 0 2px}
.h i{flex:1;max-width:3px;height:7px;background:#34a853}.h i.f{height:14px;background:#d93025}
@media(min-width:900px){body{max-width:960px}main{display:grid;column-gap:40px;
grid-template-columns:1fr 1fr;grid-template-rows:auto auto 1fr;align-items:start;
grid-template-areas:"hosts saude" "comodos saude" "quedas saude"}
#comodos{grid-area:comodos}#hosts{grid-area:hosts}#saude{grid-area:saude}#quedas{grid-area:quedas}}
@media(prefers-color-scheme:dark){body{color:#eee;background:#161616}
.item{border-color:#333}.ok{color:#81c995}.alerta{color:#fdd663}.fora{color:#f28b82}
small{color:#aaa}}"""

ESTADOS = {"CHARGING": "carregando", "FULL": "cheia", "DISCHARGING": "descarregando",
           "NOT_CHARGING": "sem carregar", "SEM_RESPOSTA": "sem resposta"}


def par(esquerda, direita):
    return '<div class="l"><span>%s</span><span>%s</span></div>' % (esquerda, direita)


def num(valor, casas=1):
    """Numero com virgula decimal, sem zeros sobrando."""
    texto = "%.*f" % (casas, valor)
    if "." in texto:
        texto = texto.rstrip("0").rstrip(".")
    return texto.replace(".", ",")


def tamanho(mb):
    return "%s GB" % num(mb / 1024) if mb >= 1024 else "%d MB" % mb


def data_br(data, sempre=False):
    """"AAAA-MM-DD HH:MM:SS" vira "HH:MM" (hoje) ou "DD/MM HH:MM"."""
    hora = data[11:16]
    if not sempre and data[:10] == agora()[:10]:
        return hora
    return "%s/%s %s" % (data[8:10], data[5:7], hora)


def duracao(segundos):
    s = max(0, int(segundos))
    if s < 60:
        return "%d s" % s
    if s < 3600:
        return "%d min" % (s // 60)
    if s < 86400:
        horas, minutos = s // 3600, s % 3600 // 60
        return "%d h %d min" % (horas, minutos) if minutos else "%d h" % horas
    return "%d d %d h" % (s // 86400, s % 86400 // 3600)


def segundos_desde(data):
    """Segundos desde "AAAA-MM-DD HH:MM:SS", ou None."""
    try:
        # fromisoformat e bem mais rapido que strptime no Atom.
        return (datetime.now() - datetime.fromisoformat(data)).total_seconds()
    except (ValueError, TypeError):
        return None


def marca(classe, texto):
    """Estado com simbolo, para nao depender so da cor."""
    simbolo = {"ok": "✓", "alerta": "⚠", "fora": "✕"}[classe]
    return '<span class="%s">%s %s</span>' % (classe, simbolo, texto)


def bloco_hosts():
    """(html, total, caidos, avisos, incerto) dos hosts.

    incerto: algum host falhando ou com leitura atrasada.
    """
    e = html.escape
    p, caidos, avisos = [], [], []
    incerto = False
    series = latencias()
    with trava:
        if erro_hosts:
            linhas_erradas = ", ".join(map(str, erro_hosts))
            p.append("<p>%s</p>" % marca("alerta", "Linhas com erro em hosts.txt: " + linhas_erradas))
            avisos.append("erro em hosts.txt")
        if not estado:
            p.append("<p>Aguardando a primeira verificação, ou hosts.txt está vazio.</p>")
        itens = []
        for (nome, tipo, _), h in estado.items():
            intervalo = INTERVALO_HTTP if tipo == "http" else INTERVALO
            idade = time.time() - h["verificado_em"]
            atrasado = idade > max(3 * intervalo, 45)
            ultimo_ok = h["historico"][-1]
            detalhe = e(h["detalhe"])
            if ultimo_ok:
                ms = int(h["detalhe"].split()[0])
                if ms >= 1000:
                    detalhe = "%s s" % num(ms / 1000)
                if ms > LENTO_MS[tipo]:
                    detalhe = marca("alerta", detalhe + " (lento)")
                    avisos.append("%s lento" % e(nome))
            # No ping, o valor atual fica junto do grafico de latencia.
            if tipo == "ping":
                atual = detalhe if ultimo_ok else marca("fora", detalhe)
                partes = []
            else:
                partes = [detalhe]
            ordem = 2
            if h["fora"]:
                ordem = 0
                ha = segundos_desde(h["desde"])
                quanto = "há %s" % duracao(ha) if ha is not None else ""
                sit = marca("fora", "fora")
                partes.insert(0, "%s (%s)" % (quanto, e(data_br(h["desde"]))))
                caidos.append("%s, %s" % (e(nome), quanto))
            elif h["falhas"]:
                ordem = 1
                sit = marca("alerta", "falhando (%d)" % h["falhas"])
                avisos.append("%s falhando" % e(nome))
                incerto = True
            else:
                sit = marca("ok", "no ar")
            if atrasado:
                ordem = min(ordem, 1)
                sit += " · " + marca("alerta", "sem leitura há %s" % duracao(idade))
                partes.append("lido %s" % h["quando"][11:])
                avisos.append("leitura atrasada de %s" % e(nome))
                incerto = True
            barras = "".join("<i></i>" if ok else '<i class="f"></i>' for ok in h["historico"])
            latencia = grafico_latencia(series.get(nome, []), atual) if tipo == "ping" else ""
            itens.append((ordem, '<div class="item">%s<div class="h">%s</div>%s%s</div>' % (
                par(e(nome), sit), barras,
                par("<small>%s</small>" % " · ".join(partes),
                    "<small>últimos %s</small>" % duracao(len(h["historico"]) * intervalo)),
                latencia)))
        # Os caidos primeiro; no mais, a ordem do hosts.txt.
        p.extend(item for _, item in sorted(itens, key=lambda i: i[0]))
        if any(tipo == "ping" for _, tipo, _ in estado):
            p.append("<small>Latência: ping, média a cada 1 min.</small>")
        total = len(estado)
    return "".join(p), total, caidos, avisos, incerto


def resumo(total, caidos, avisos, incerto, criticos):
    """(html do topo, titulo da aba)."""
    topo = []
    if caidos:
        topo.append(("", marca("fora", "Fora: " + "; ".join(caidos))))
    topo.extend(("", marca("fora", c)) for c in criticos)
    if not caidos and total and not incerto:
        topo.append(("", marca("ok", "Tudo no ar (%d de %d)" % (total, total))))
    elif not caidos and not total:
        topo.append(("", "Sem dados dos hosts"))
    if avisos:
        # Sem outra frase no topo, o aviso fica em destaque.
        topo.append(("aviso" if topo else "",
                     marca("alerta", "Atenção: " + "; ".join(avisos))))
    html_topo = "".join("<p%s>%s</p>" % ("" if c else ' class="resumo"', t) for c, t in topo)
    if caidos:
        titulo = "✕ %d fora" % len(caidos)
    elif criticos:
        titulo = "✕ crítico"
    elif avisos:
        titulo = "⚠ atenção"
    else:
        titulo = "✓ no ar" if total else "sem dados"
    return html_topo, titulo + " · ZenFone"


def linha_grafico(leituras, campo, menor, maior, buraco=900):
    """Ultimas 24 h pelo horario, em escala fixa; buraco nos dados corta a linha."""
    pontos, trechos, anterior = [], [], None
    for l in leituras:
        idade = segundos_desde(l.get("data"))
        try:
            valor = float(l[campo])
        except (KeyError, ValueError):
            continue
        if idade is None or idade > 86400:
            continue
        if anterior is None or anterior - idade > buraco:
            trechos.append([])
        anterior = idade
        x = max(0, 300 - idade * 300 / 86400)
        y = 46 - (min(maior, max(menor, valor)) - menor) * 42 / ((maior - menor) or 1)
        trechos[-1].append("%.1f,%.1f" % (x, y))
        pontos.append(valor)
    if len(pontos) < 2:
        return "<small>sem dados suficientes para o gráfico</small>"
    return ('<svg viewBox="0 0 300 50" preserveAspectRatio="none">%s</svg>'
            '<div class="l"><small>há 24 h</small><small>mín %s · máx %s</small>'
            '<small>agora</small></div>'
            % ("".join('<polyline points="%s"/>' % " ".join(t) for t in trechos),
               num(min(pontos)), num(max(pontos))))


def grafico(leituras, campo, titulo, atual, menor, maior, unidade, velho="", nota=""):
    """Item com titulo, valor atual e grafico. velho: hora da leitura atrasada.
    nota: segunda linha, a direita, abaixo do valor."""
    valor = "<b>%s</b>" % atual
    if velho:
        valor = '<span class="velho">%s (%s)</span>' % (valor, velho)
    if nota:
        nota = par("", "<small>%s</small>" % nota)
    return '<div class="item">%s%s%s</div>' % (
        par("%s <small>(%d a %d %s)</small>" % (titulo, menor, maior, unidade), valor), nota,
        linha_grafico(leituras, campo, menor, maior))


def escala_latencia(valores):
    """Teto pela maioria (95%) dos pontos: um pico nao achata o resto."""
    v = sorted(valores)
    p95 = v[int(.95 * (len(v) - 1))] if v else 0
    return next((t for t in (10, 20, 50, 100, 200, 500, 1000, 2000) if p95 * 1.3 <= t), 5000)


def latencias():
    """nome -> pontos das ultimas 24 h."""
    series = {}
    for data, nome, ms in ler_latencia():
        idade = segundos_desde(data)
        if ms.isdigit() and idade is not None and idade <= 86400:
            series.setdefault(nome, []).append({"data": data, "ms": ms})
    return series


def grafico_latencia(pontos, atual):
    teto = escala_latencia([int(x["ms"]) for x in pontos])
    return '<div class="lat">%s%s</div>' % (
        par("<small>latência 24 h (0 a %d ms)</small>" % teto, "<b>%s</b>" % atual),
        linha_grafico(pontos, "ms", 0, teto, buraco=360))


def bloco_saude(avisos, criticos):
    """HTML da saude do celular; acrescenta os problemas em avisos e criticos."""
    e = html.escape
    leituras = ler_saude()
    u = leituras[-1] if leituras else {}
    mem = memoria()
    disco = os.statvfs(PASTA)
    idade = segundos_desde(u.get("data"))
    atrasada = idade is not None and idade > SAUDE_ATRASADA
    velho = e(data_br(u["data"])) if atrasada else ""

    bateria = "sem leitura"
    if u.get("bateria"):
        bateria = "%s%% · %s" % (e(u["bateria"]),
                                 e(ESTADOS.get(u.get("estado"), u.get("estado") or "?")))
    temperatura = "sem leitura"
    try:
        graus = float(u["temperatura"])
        temperatura = "%s &deg;C" % num(graus)
        if graus >= TEMP_ALTA:
            if graus >= TEMP_CRITICA:
                criticos.append("Temperatura crítica: %s%s"
                                % (temperatura, " (lida %s)" % velho if velho else ""))
                temperatura = marca("fora", temperatura)
            else:
                temperatura = marca("alerta", temperatura)
                avisos.append("temperatura alta")
    except (KeyError, ValueError):
        pass
    # O painel mostra a memoria usada (total menos disponivel); o saude.csv e o
    # envio para a nuvem continuam com a disponivel.
    memoria_texto, usadas = "sem acesso", []
    if mem:
        disponivel, total_mb = mem
        usada = total_mb - disponivel
        memoria_texto = "%d%% · %s" % (round(100 * usada / total_mb), tamanho(usada))
        for l in leituras:
            if l.get("memoria_mb", "").isdigit():
                usadas.append({"data": l.get("data"),
                               "usada": total_mb - int(l["memoria_mb"])})
    if mem and mem[0] < MEMORIA_BAIXA:
        memoria_texto = marca("alerta", memoria_texto)
        avisos.append("memória quase cheia")

    lido = "lido %s" % e(data_br(u["data"])) if idade is not None else "sem leitura"
    p = [par("<h2>📱 Celular</h2>", "<small>%s</small>" % lido)]
    if idade is None or idade > SAUDE_ATRASADA:
        quanto = "Sem leitura há %s" % duracao(idade) if idade is not None else "Sem leitura do celular"
        p.append("<div>%s</div>" % marca("alerta", quanto))
        avisos.append("leitura do celular atrasada" if atrasada else "sem leitura do celular")
    p.append(grafico(leituras, "bateria", "🔋 Bateria", bateria, 0, 100, "%", velho))
    p.append(grafico(leituras, "temperatura", "🌡️ Temperatura", temperatura, 20, 50, "&deg;C", velho))
    p.append(grafico(usadas, "usada", "🧠 Memória usada", memoria_texto,
                     0, mem[1] if mem else 2048, "MB",
                     nota="disponível: %s" % tamanho(mem[0]) if mem else ""))
    uso_cpu, valor_cpu = cpu()
    for rotulo, valor in (("⚙️ " + uso_cpu, valor_cpu), ("💾 Espaço livre",
                                  tamanho(disco.f_bavail * disco.f_frsize // 1048576))):
        p.append('<div class="item">%s</div>' % par(rotulo, valor))
    return "".join(p)


def bloco_quedas():
    """Cada queda numa linha, com a duracao quando o host ja voltou."""
    abertas, quedas = {}, []
    for data, nome, situacao in ler_eventos():
        if situacao == "caiu":
            abertas[nome] = data
        elif nome in abertas:
            inicio = abertas.pop(nome)
            try:
                fmt = "%Y-%m-%d %H:%M:%S"
                texto = duracao((datetime.strptime(data, fmt)
                                 - datetime.strptime(inicio, fmt)).total_seconds())
            except ValueError:
                texto = "voltou"
            quedas.append((inicio, nome, texto))
        else:
            quedas.append((data, nome, "voltou"))
    quedas.extend((data, nome, marca("fora", "caiu")) for nome, data in abertas.items())
    p = ["<h2>📋 Quedas</h2>"]
    for data, nome, texto in sorted(quedas, reverse=True)[:5]:
        p.append('<div class="item">%s</div>' % par(
            "%s &nbsp; %s" % (html.escape(data_br(data, sempre=True)), html.escape(nome)), texto))
    if not quedas:
        p.append("<p>Nenhuma queda registrada.</p>")
    return "".join(p)


def pagina():
    hosts, total, caidos, avisos, incerto = bloco_hosts()
    criticos = []
    saude = bloco_saude(avisos, criticos)
    topo, titulo = resumo(total, caidos, avisos, incerto, criticos)
    return "".join([
        '<!doctype html><html lang="pt-BR"><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<meta http-equiv="refresh" content="%d"><title>%s</title>'
        '<style>%s</style>' % (INTERVALO, titulo, ESTILO),
        par("<h1>🏠 ZenFone 5</h1>", "<small>%s</small>" % agora()[11:16]), topo,
        '<main><section id="hosts"><h2>🖥️ Hosts</h2>', hosts,
        '</section><section id="comodos">', bloco_comodos(),
        '</section><section id="quedas">', bloco_quedas(),
        '</section><section id="saude">', saude,
        "</section></main></html>",
    ]).encode("utf-8")


class Pagina(BaseHTTPRequestHandler):
    timeout = 15

    def do_GET(self):
        if self.path != "/":
            self.send_error(404)
            return
        corpo = pagina()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def log_message(self, *args):
        pass  # nao grava um log a cada visita


def testar():
    print("memoria:", memoria())
    cpu()
    time.sleep(1)
    print("cpu:", cpu())
    print("ping 1.1.1.1:", verificar("ping", "1.1.1.1"))
    print("http example.com:", verificar("http", "https://example.com"))
    print("ultima leitura do monitor:", (ler_saude(1) or ["nenhuma"])[0])


def main():
    os.makedirs(PASTA, exist_ok=True)
    if sys.argv[1:] == ["testar"]:
        testar()
        return
    if sys.argv[1:] == ["enviar"]:
        rodada()
        print("envio:", enviar() or "falta nuvem-url ou chave-nuvem em ~/monitor")
        return
    # Se a porta ja estiver em uso, sai aqui: evita duas copias.
    servidor = ThreadingHTTPServer(("0.0.0.0", PORTA), Pagina)
    threading.Thread(target=vigiar, daemon=True).start()
    threading.Thread(target=enviar_sempre, daemon=True).start()
    if ar_lg:
        threading.Thread(target=vigiar_ares, daemon=True).start()
    print(agora(), "painel na porta", PORTA, flush=True)
    servidor.serve_forever()


if __name__ == "__main__":
    main()
