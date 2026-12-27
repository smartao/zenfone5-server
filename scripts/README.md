# Scripts

Nenhum deles grava no celular. Precisam de Python 3, `openssl`, `unzip` e `wget`, no Linux Mint.

| Script | O que faz |
|---|---|
| `conferir-firmware.py FIRMWARE.zip otacerts.zip` | Confere se o zip foi assinado com o certificado do celular |
| `inspecionar-firmware.py FIRMWARE.zip` | Lista as peças da firmware e o modelo que o recovery informa |
| `preparar-arquivos.sh` | Baixa os arquivos de desbloqueio e o TWRP, extrai os originais e confere os MD5 |
| `backup-twrp.sh` | Com o celular no TWRP, copia as partições pequenas e confere os MD5 |
| `comparar-desbloqueio.py [PASTA]` | Compara os arquivos modificados com os da ASUS |

`preparar-arquivos.sh` espera o zip 2.22.40.540 em `~/Downloads` e grava em `~/zenfone-etapa2`. Para outros caminhos:

```bash
ZIP=/caminho/firmware.zip D=/caminho/pasta bash preparar-arquivos.sh
```

Se aparecer `HA ERRO`, não use os arquivos.
