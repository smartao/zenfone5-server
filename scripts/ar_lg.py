#!/usr/bin/env python3
"""Teste de leitura da temperatura dos ar-condicionados LG (API ThinQ Connect).

So faz GET: lista os aparelhos e le o estado de cada ar. Nao liga, nao
desliga e nao muda nada.

A chave (PAT, criada em https://connect-pat.lgthinq.com) fica em
~/monitor/chave-lg e nunca deve ser publicada. Usa apenas a biblioteca
padrao do Python.

Enderecos, cabecalhos e x-api-key (publica) conferidos no SDK oficial da LG,
thinqconnect 1.0.16: https://pypi.org/project/thinqconnect/
"""
import base64
import json
import os
import sys
import urllib.error
import urllib.request
import uuid

CHAVE = os.path.expanduser("~/monitor/chave-lg")
BASE = "https://api-aic.lgthinq.com/"  # regiao das Americas (BR)
PAIS = "BR"
API_KEY = "v6GFvkweNo7DK7yD3ylIZ9w52aKBU0eJ7wLXkSR3"
CLIENTE = "thinq-open-%s" % uuid.uuid4()


def pedir(caminho, token):
    mensagem = base64.urlsafe_b64encode(uuid.uuid4().bytes)[:-2].decode()
    pedido = urllib.request.Request(BASE + caminho, headers={
        "Authorization": "Bearer " + token,
        "x-country": PAIS,
        "x-message-id": mensagem,
        "x-client-id": CLIENTE,
        "x-api-key": API_KEY,
        "x-service-phase": "OP",
    })
    with urllib.request.urlopen(pedido, timeout=20) as resposta:
        return json.load(resposta).get("response")


def motivo(erro):
    """Texto curto do erro, sem repetir a chave nem o identificador do aparelho."""
    if isinstance(erro, urllib.error.HTTPError):
        try:
            detalhe = json.load(erro)["error"]
            return "HTTP %d, codigo %s: %s" % (erro.code, detalhe.get("code"),
                                               detalhe.get("message"))
        except (ValueError, KeyError, TypeError, AttributeError):
            return "HTTP %d" % erro.code
    return "%s: %s" % (type(erro).__name__, getattr(erro, "reason", erro))


def graus_c(estado):
    """Temperatura do comodo em Celsius, ou None."""
    for campo in ("temperatureInUnits", "temperature"):
        itens = estado.get(campo) or []
        for item in itens if isinstance(itens, list) else [itens]:
            if item.get("unit", "C") == "C" and item.get("currentTemperature") is not None:
                return item["currentTemperature"]
    return None


def main():
    try:
        with open(CHAVE, encoding="utf-8") as arq:
            token = arq.read().strip()
    except OSError:
        sys.exit("Falta a chave em " + CHAVE)
    if not token:
        sys.exit("O arquivo da chave esta vazio: " + CHAVE)
    try:
        aparelhos = pedir("devices", token) or []
    except Exception as e:
        sys.exit("Nao consegui listar os aparelhos. " + motivo(e))
    ares = [a for a in aparelhos
            if a.get("deviceInfo", {}).get("deviceType") == "DEVICE_AIR_CONDITIONER"]
    print("Aparelhos: %d, ar-condicionados: %d" % (len(aparelhos), len(ares)))
    for ar in ares:
        info = ar["deviceInfo"]
        print("\n%s (modelo %s)" % (info.get("alias"), info.get("modelName")))
        try:
            estado = pedir("devices/%s/state" % ar["deviceId"], token) or {}
        except Exception as e:
            print("  erro:", motivo(e))
            continue
        # Alguns modelos devolvem uma lista, um item por unidade interna.
        for parte in estado if isinstance(estado, list) else [estado]:
            graus = graus_c(parte)
            print("  temperatura do comodo:",
                  "nao informada" if graus is None else "%s C" % graus)
            print("  aparelho:", (parte.get("operation") or {}).get(
                "airConOperationMode", "nao informado"))


if __name__ == "__main__":
    main()
