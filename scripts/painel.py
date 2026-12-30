#!/usr/bin/env python3
"""Painel do ZenFone: saude do celular e monitor de hosts (ping ou HTTP 200).

Uso: painel.py           serve a pagina e verifica os hosts
     painel.py testar    faz uma verificacao de cada coisa e sai

So para a rede de casa: a pagina nao tem senha. Nao abra a porta no roteador.
Usa apenas a biblioteca padrao do Python.
"""
import csv
import ctypes
import html
import os
import subprocess
import sys
import threading
import time
import urllib.request
from collections import deque
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PASTA = os.path.expanduser("~/monitor")
SAUDE = os.path.join(PASTA, "saude.csv")
HOSTS = os.path.join(PASTA, "hosts.txt")
EVENTOS = os.path.join(PASTA, "hosts-eventos.csv")

PORTA = 8080
INTERVALO = 10       # segundos entre verificacoes por ping
INTERVALO_HTTP = 60  # segundos entre verificacoes HTTP
FALHAS_PARA_CAIR = 3  # falhas seguidas para marcar como fora
ESPERA = 10          # tempo maximo de cada verificacao
AGENTE = "zenfone-painel/1.0"

trava = threading.Lock()
estado = {}          # (nome, tipo, alvo) -> dados do host
cpu_anterior = None
erro_hosts = []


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
        return False, type(getattr(e, "reason", e)).__name__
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
    h["historico"].append(ok)
    if ok:
        h["falhas"] = 0
        if h["fora"]:
            h["fora"], h["desde"] = False, quando
            gravar_evento(nome, "voltou", quando)
        return
    if h["falhas"] == 0:
        h["primeira_falha"] = quando
    h["falhas"] += 1
    if not h["fora"] and h["falhas"] >= FALHAS_PARA_CAIR:
        h["fora"], h["desde"] = True, h["primeira_falha"]
        gravar_evento(nome, "caiu", h["desde"])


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


def vigiar():
    while True:
        inicio = time.monotonic()
        try:
            rodada()
        except Exception as e:  # o monitor nao pode parar por um erro
            print(agora(), "erro na verificacao:", e, flush=True)
        time.sleep(max(5, INTERVALO - (time.monotonic() - inicio)))


def memoria():
    """(disponivel, total) em MB, ou None.

    Usa o "free", como o monitor.sh: o kernel 3.10 nao informa MemAvailable.
    """
    try:
        r = subprocess.run(["free", "-m"], capture_output=True, text=True, timeout=ESPERA)
        for l in r.stdout.splitlines():
            if l.startswith("Mem:"):
                v = l.split()
                return int(v[6]), int(v[1])
    except (OSError, subprocess.TimeoutExpired, IndexError, ValueError):
        pass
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
    return ("Carga da CPU, 1 e 5 min (%d = cheia)" % (os.cpu_count() or 1),
            "%.1f e %.1f" % c)


def ler_saude(linhas=288):
    """Ultimas leituras do monitor.sh (288 = 24 h)."""
    try:
        with open(SAUDE, encoding="utf-8") as arq:
            cabecalho = arq.readline().strip().split(",")
            ultimas = deque(arq, maxlen=linhas)
    except FileNotFoundError:
        return []
    return [dict(zip(cabecalho, l.strip().split(","))) for l in ultimas]


def grafico(leituras, campo, titulo, unidade):
    valores = []
    for l in leituras:
        try:
            valores.append(float(l[campo]))
        except (KeyError, ValueError):
            pass
    if len(valores) < 2:
        return ""
    menor, maior = min(valores), max(valores)
    faixa = (maior - menor) or 1
    pontos = " ".join("%.1f,%.1f" % (i * 300 / (len(valores) - 1), 45 - (v - menor) * 40 / faixa)
                      for i, v in enumerate(valores))
    return ('<figure><figcaption>%s: %g a %g %s</figcaption><svg viewBox="0 0 300 50" '
            'preserveAspectRatio="none"><polyline points="%s"/></svg></figure>'
            % (titulo, menor, maior, unidade, pontos))


ESTILO = """body{font:16px system-ui,sans-serif;margin:0 auto;padding:12px;max-width:640px;
color:#1b1b1b;background:#fafafa}h1{font-size:1.2rem}h2{font-size:1rem;margin-top:24px}
table{width:100%;border-collapse:collapse}td{padding:6px 4px;border-bottom:1px solid #ddd;
vertical-align:top}.ok{color:#137333}.fora{color:#b3261e;font-weight:bold}
small{color:#666}figure{margin:12px 0}svg{width:100%;height:50px}
polyline{fill:none;stroke:#1a73e8;stroke-width:1.5;vector-effect:non-scaling-stroke}
i{display:inline-block;width:3px;height:12px;margin-right:1px;background:#34a853}
i.f{background:#d93025}
@media(prefers-color-scheme:dark){body{color:#eee;background:#161616}
td{border-color:#333}.ok{color:#81c995}.fora{color:#f28b82}small{color:#aaa}}"""

ESTADOS = {"CHARGING": "carregando", "FULL": "cheia", "DISCHARGING": "descarregando",
           "NOT_CHARGING": "sem carregar", "SEM_RESPOSTA": "sem resposta"}


def linha(*celulas):
    return "<tr>%s</tr>" % "".join("<td>%s</td>" % c for c in celulas)


def pagina():
    e = html.escape
    leituras = ler_saude()
    u = leituras[-1] if leituras else {}
    mem = memoria()
    disco = os.statvfs(PASTA)
    saude = [
        ("Bateria", "%s%% (%s)" % (e(u.get("bateria") or "?"),
                                   e(ESTADOS.get(u.get("estado"), u.get("estado") or "?")))),
        ("Temperatura da bateria", "%s &deg;C" % e(u.get("temperatura") or "?")),
        ("Memória disponível", "%d de %d MB" % mem if mem else "sem acesso"),
        cpu(),
        ("Espaço livre", "%d MB" % (disco.f_bavail * disco.f_frsize // 1048576)),
    ]
    p = ['<!doctype html><html lang="pt-BR"><meta charset="utf-8">'
         '<meta name="viewport" content="width=device-width,initial-scale=1">'
         '<meta http-equiv="refresh" content="%d"><title>ZenFone</title>'
         '<style>%s</style><h1>ZenFone 5</h1>' % (INTERVALO, ESTILO)]

    p.append("<h2>Hosts</h2>")
    with trava:
        if erro_hosts:
            p.append('<p class="fora">Linhas com erro em hosts.txt: %s</p>'
                     % ", ".join(map(str, erro_hosts)))
        if not estado:
            p.append("<p>Aguardando a primeira verificação, ou hosts.txt está vazio.</p>")
        p.append("<table>")
        for (nome, _, _), h in estado.items():
            if h["fora"]:
                sit = '<span class="fora">fora</span><br><small>desde %s</small>' % h["desde"]
            elif h["falhas"]:
                sit = "falhando (%d)" % h["falhas"]
            else:
                sit = '<span class="ok">no ar</span>'
            barras = "".join("<i></i>" if ok else '<i class="f"></i>' for ok in h["historico"])
            p.append(linha("%s<br>%s" % (e(nome), barras), sit,
                           "<small>%s<br>%s</small>" % (e(h["detalhe"]), h["quando"][11:])))
        p.append("</table>")

    p.append("<h2>Saúde do celular</h2><table>")
    p.extend(linha(*s) for s in saude)
    p.append("</table><small>Bateria e temperatura: leitura de %s</small>"
             % e(u.get("data") or "nenhuma"))
    p.append(grafico(leituras, "bateria", "Bateria, 24 h", "%"))
    p.append(grafico(leituras, "temperatura", "Temperatura, 24 h", "°C"))
    p.append(grafico(leituras, "memoria_mb", "Memória livre, 24 h", "MB"))

    p.append("<h2>Quedas e voltas</h2><table>")
    for data, nome, situacao in reversed(ler_eventos()[-20:]):
        p.append(linha(e(data), e(nome), e(situacao)))
    p.append("</table></html>")
    return "".join(p).encode("utf-8")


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
    # Se a porta ja estiver em uso, sai aqui: evita duas copias.
    servidor = ThreadingHTTPServer(("0.0.0.0", PORTA), Pagina)
    threading.Thread(target=vigiar, daemon=True).start()
    print(agora(), "painel na porta", PORTA, flush=True)
    servidor.serve_forever()


if __name__ == "__main__":
    main()
