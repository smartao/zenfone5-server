# Scripts

Nenhum deles grava em partições do celular. Os de preparação rodam no Linux Mint e precisam de Python 3, `openssl`, `unzip` e `wget`.

| Script | O que faz |
|---|---|
| `conferir-firmware.py FIRMWARE.zip otacerts.zip` | Confere se o zip foi assinado com o certificado do celular |
| `inspecionar-firmware.py FIRMWARE.zip` | Lista as peças da firmware e o modelo que o recovery informa |
| `preparar-arquivos.sh` | Baixa os arquivos de desbloqueio e o TWRP, extrai os originais e confere os MD5 |
| `backup-twrp.sh` | Com o celular no TWRP, copia as partições pequenas e confere os MD5 |
| `comparar-desbloqueio.py [PASTA]` | Compara os arquivos modificados com os da ASUS |
| `monitor.sh [uma-vez]` | Roda no Termux e grava bateria, temperatura, memória e espaço em `~/monitor` |
| `painel.py [testar\|enviar]` | Roda no Termux: página na rede de casa (porta 8080) com a saúde do celular e um monitor de hosts por ping (a cada 10 s) ou HTTP 200 (a cada 60 s), com gráfico de latência do ping; exemplo de lista em `hosts.exemplo.txt`. Opcional: com `~/monitor/nuvem-url` e `~/monitor/chave-nuvem`, envia um resumo por HTTPS a cada 60 s. Opcional: com `ar_lg.py` ao lado e a chave em `~/monitor/chave-lg`, mostra a temperatura dos cômodos com ar LG (consulta a cada 5 min; com o envio para a nuvem ligado, vão o nome, a temperatura, a hora e se o ar está ligado) |
| `ar_lg.py` | Roda no Termux: teste de leitura da temperatura dos ar-condicionados LG (API ThinQ Connect), com a chave em `~/monitor/chave-lg`; não muda nada nos aparelhos |
| `atualizar.sh [agora]` | Roda no Termux: a cada 15 minutos olha a `main` deste repositório; se `painel.py`, `ar_lg.py` ou `monitor.sh` mudaram, testa, troca e reinicia, e restaura o anterior se não voltarem. Como instalar e voltar atrás: [diário](../docs/diario/atualizacao.md) |

`preparar-arquivos.sh` espera o zip 2.22.40.540 em `~/Downloads` e grava em `~/zenfone-etapa2`. Para outros caminhos:

```bash
ZIP=/caminho/firmware.zip D=/caminho/pasta bash preparar-arquivos.sh
```

Se aparecer `HA ERRO`, não use os arquivos.
