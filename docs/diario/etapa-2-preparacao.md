# Etapa 2: preparação e desbloqueio (27/12/2026)

**Resultado até aqui: firmware autenticada, arquivos conferidos e `fastboot`, `dnx` e `ifwi` gravados. TWRP 3.0.M5 gravado e abrindo. A instalação da ROM está em [outra página](etapa-2-instalacao.md).** As seções 1 a 8 foram feitas sem gravar nada.

## 1. A ROM aceita o bootloader do 4.4?

O autor da [LineageOS 18.1](https://github.com/furkngld/lineage-18.1-asus-T00F) pede bootloader desbloqueado e "um TWRP compatível", sem citar versões. Lista o T00J como verificado e o Wi-Fi como funcionando (só 2,4 GHz).

- **Confirmado:** nos arquivos lidos do código (`BoardConfig.mk` e `releasetools.py`), só há checagem de modelo. O script final dentro do zip não foi aberto.
- **Suposição:** o bootloader do 4.4 deve servir. Não há relato de usuário com esta ROM.

Escolhemos partir do 4.4, sem atualizar para o 5.0:

| | Partir do 4.4 | Passar pelo 5.0 |
|---|---|---|
| Relato no XDA | Um T00J com a mesma versão instalou uma ROM Android 7 | Guia com 13 de 29 votos relatando problemas |
| Gravações de risco | Só o desbloqueio | A atualização também regrava bootloader e IFWI |
| Volta | Firmware atual | Não se rebaixa pela atualização normal |

## 2. Certificado de atualização do celular

Para saber se uma cópia não oficial de firmware é mesmo da ASUS, copiamos do aparelho o certificado que ele aceita (só leitura):

```bash
adb pull /system/etc/security/otacerts.zip ~/otacerts.zip
unzip -l ~/otacerts.zip
sha256sum ~/otacerts.zip
```

Há um único certificado, `releasekey.x509.pem`, com data de 20/11/2015. SHA-256 do `otacerts.zip`: `d449092af0e955da1f639d477c23592071b2efcf2b4cd40b83f6d273e0450513`.

## 3. Primeira firmware: autêntica, mas de outro build

Os links oficiais testados deram erro 404, e uma cópia em um site de downloads não baixou em dois navegadores. Uma cópia no Google Drive funcionou:

```bash
python3 conferir-firmware.py UL-ASUS_T00F-WW-2.22.40.54-user.zip ~/otacerts.zip
```

```text
Tamanho: 796091139 bytes
SHA-256: 6f810c335587ae339874be6a968c8488d5f172a849c14c2af3eeb1e58b7a5aea
post-build=asus/WW_a500cg/ASUS_T00F:4.4.2/KVT49L/WW_user_2.22.40.54_20150527_44:user/release-keys
APROVADO: assinado com o certificado do celular.
```

A assinatura é da ASUS, mas o build é de 27/05/2015 e o celular roda o de 20/11/2015.

**Problemas no caminho:** o anexo com o script não chegou a ser salvo no PC. Resolvemos criando o arquivo pelo próprio terminal, com um heredoc (`cat > arquivo <<'FIM'`).

## 4. A firmware certa: 2.22.40.540

O mesmo número de versão foi distribuído como `2.22.40.540` para o build de novembro:

```text
Tamanho: 796130203 bytes
SHA-256: 0a1110b4e2cb145f4b55eb989130b82f38f5298142ceb78bfda3d9c2aa0215b2
post-build=asus/WW_a500cg/ASUS_T00F:4.4.2/KVT49L/WW_user_2.22.40.54_20151120_16:user/release-keys
APROVADO: assinado com o certificado do celular.
```

## 5. T00J ou T00F?

O script do zip só instala se o modelo for `ASUS_T00F`, e o Android ligado responde `ASUS_T00J`. Quem faz a checagem é o recovery, então lemos o que está dentro do zip:

```bash
python3 inspecionar-firmware.py UL-ASUS_T00F-WW-2.22.40.540-user.zip
adb shell cat /system/build.prop | grep -nE 'T00F|T00J|a500cg|a501cg|asus.sku'
```

O recovery oficial e o `build.prop` gravado informam `ASUS_T00F`, região WW e Android 4.4.2. As checagens do zip passam. A instalação em si não foi testada.

## 6. Arquivos de desbloqueio e TWRP

```bash
bash preparar-arquivos.sh
```

O zip e os sete arquivos passaram na conferência (`TUDO CERTO`). Isso prova que são os arquivos esperados, não que o desbloqueio vai funcionar.

## 7. O que os arquivos modificados mudam

```bash
python3 comparar-desbloqueio.py
```

```text
== IFWI
volta/ifwi_ctp_a500cg.bin 2031600 bytes, versao 00.00 posicao 0x20370
desbloqueio/ifwi_ctp_a500cg.bin 2031600 bytes, versao 00.00 posicao 0x20370
== FASTBOOT
volta (ASUS):  13800448 bytes, 225 arquivos no ramdisk, build 2.22.40.54_20151120_16
desbloqueio:   13804544 bytes, 232 arquivos no ramdisk, build 2.21.40.30_20141208_43
parte antes do ramdisk (kernel) igual: False
```

(Trecho resumido do bloco `FASTBOOT`.)

**Erro do script:** o "versao 00.00" vinha do primeiro bloco `$FIP` do arquivo. O bloco em `0x3f5e0` dá **59.49** no original e **59.A1** no modificado (conferido nos arquivos do repositório do sigo, com os mesmos MD5). O script foi corrigido.

**O que isso mostra:**

- O `fastboot` modificado não é o da firmware atual com uma alteração pequena. Ele vem de um build **mais antigo** (2.21.40.30, de 08/12/2014), com outro kernel.
- Entre os arquivos diferentes estão o `droidboot`, o `adbd`, a `sepolicy` e os módulos do kernel (Wi-Fi, câmera, vídeo).
- A comparação não mostra se esse `fastboot` funciona neste aparelho.

## 8. Bateria

```bash
adb shell dumpsys battery
```

```text
level: 100
status: 5        (cheia)
health: 2        (boa)
voltage: 4334    (mV)
temperature: 327 (32,7 °C)
```

A "saúde boa" é o que o Android informa. Não mede a capacidade que resta.

## 9. Primeira gravação: `fastboot` modificado

Decisão confirmada antes de executar, só para esta peça. Primeiro os arquivos foram conferidos de novo (todos com `SUCESSO`) e o celular foi para o fastboot:

```bash
cd ~/zenfone-etapa2 && md5sum -c MD5SUMS && adb reboot bootloader
sudo fastboot devices
sudo fastboot flash fastboot desbloqueio/fastboot.img && sudo fastboot reboot-bootloader
```

```text
Warning: skip copying fastboot image avb footer (fastboot partition size: 0, fastboot image size: 13804544).
Sending 'fastboot' (13481 KB)                      OKAY [  1.690s]
Writing 'fastboot'                                 (bootloader) secure device
(bootloader) signed image
OKAY [  2.292s]
Finished. Total time: 5.879s
Rebooting into bootloader                          OKAY [  0.331s]
```

Como "OKAY" não prova que gravou, a conferência foi a tela depois do reinício:

| Campo | Antes | Depois |
|---|---|---|
| IFWI | 59.49 | 59.49 |
| Droidboot | 2.1, Nov 20 2015 18:03:55 | 2.1, **Dec 8 2014 16:02:41** |

O fastboot continua respondendo. A data nova confirma que o `fastboot` modificado está em uso.

**Volta, se for preciso** (não testada): `sudo fastboot flash fastboot volta/fastboot.img`.

## 10. Segunda e terceira gravações: `dnx` e `ifwi`

Decisão confirmada antes de executar. O `dnx` é o original da ASUS; o `ifwi` é o modificado.

```bash
sudo fastboot flash dnx volta/dnx_fwr_ctp_a500cg.bin && sudo fastboot flash ifwi desbloqueio/ifwi_ctp_a500cg.bin && sudo fastboot reboot-bootloader
sudo fastboot devices
```

```text
Sending 'dnx' (96 KB)                              OKAY [  0.501s]
Writing 'dnx'                                      OKAY [  0.655s]
Sending 'ifwi' (1983 KB)                           OKAY [  0.671s]
Writing 'ifwi'                                     OKAY [  0.862s]
Rebooting into bootloader                          OKAY [  0.333s]
<SERIAL>	 FASTBOOT Interface
```

Os avisos `skip copying ... avb footer` apareceram nas duas gravações, como na do `fastboot`.

Conferência na tela depois do reinício:

| Campo | Antes | Depois |
|---|---|---|
| IFWI | 59.49 | **59.A1** |
| Droidboot | 2.1, Dec 8 2014 16:02:41 | igual |

O fastboot continua respondendo.

## 11. Primeiro boot após o desbloqueio

```bash
sudo fastboot devices
sudo fastboot reboot
adb devices
adb shell getprop ro.build.version.incremental
adb shell uptime
```

```text
<SERIAL>	 FASTBOOT Interface
Rebooting                                          OKAY [  0.320s]
List of devices attached
<SERIAL>	device
WW_a501cg-WW_user_2.22.40.54_20151120_16-user-20151120
up time: 00:00:18, idle time: 00:00:38, sleep time: 00:00:00
```

O celular carregou normalmente, com o Android de fábrica e o `adb` respondendo.

**Teste de estabilidade:** começou às 14:10 (São Paulo) e foi dispensado em seguida, porque o aparelho quase não é usado. Portanto, **não sabemos se há travamentos** depois do desbloqueio.

## 12. Gravação do TWRP 3.0.M5

Decisão confirmada antes de executar.

```bash
cd ~/zenfone-etapa2 && md5sum -c MD5SUMS && adb reboot bootloader
sudo fastboot flash recovery twrp/twrp-3.0.M5.img
```

```text
Sending 'recovery' (12246 KB)                      OKAY [  1.784s]
Writing 'recovery'                                 OKAY [  1.124s]
Finished. Total time: 4.820s
```

Depois, selecionamos **RECOVERY** no menu do droidboot.

**Problema:** na primeira tentativa apareceu um ícone de USB e, em seguida, uma tela de bateria zerada, com a bateria em 100%. A causa não foi identificada. Depois de reiniciar, o TWRP abriu, na tela "Keep System Read only?".

Isso confirma que o aparelho aceita um recovery não oficial e que o TWRP 3.0.M5 abre neste T00J.

## 13. Backup pelo TWRP

Decidimos copiar as partições pequenas, e não a memória inteira: há relato de leituras corrompidas com este TWRP em blocos grandes. O `system` volta pelo zip da ASUS, e `data` e `cache` ficaram de fora.

Reconhecimento, só leitura:

```bash
adb devices                      # <SERIAL>  recovery
adb shell cat /proc/partitions
adb shell ls -l /dev/block/by-name/
adb shell cat /etc/recovery.fstab
adb shell df
```

`ls -l /dev/block/platform/*/by-*` não existe neste aparelho; o caminho é `/dev/block/by-name`. Os avisos `__bionic_open_tzdata` apareceram e não impediram os comandos. Ver o [mapa de partições](../particoes.md).

```bash
bash backup-twrp.sh
```

```text
OK   mmcblk0boot0 (4194304 bytes)
OK   mmcblk0boot1 (4194304 bytes)
OK   mmcblk0gp0 (8388608 bytes)
OK   mmcblk0p1 (134217728 bytes)
OK   mmcblk0p2 (8388608 bytes)
OK   mmcblk0p3 (33554432 bytes)
OK   mmcblk0p4 (8388608 bytes)
OK   mmcblk0p5 (33554432 bytes)
OK   mmcblk0p7 (201326592 bytes)
OK   mmcblk0p8 (33554432 bytes)
OK   arquivos de /factory
BACKUP CONFERIDO
```

Cada partição foi lida duas vezes e comparada com a cópia no PC. Falta guardar uma segunda cópia fora do PC.

## 14. Continuação

O wipe e a instalação da ROM estão em [Etapa 2, instalação](etapa-2-instalacao.md).

**Volta, se for preciso** (não testada):

- O zip da ASUS exige o recovery oficial: antes, `sudo fastboot flash recovery volta/recovery.img`.
- Para desfazer o desbloqueio: gravar `fastboot`, `dnx` e `ifwi` da pasta `volta/`, sem reiniciar entre eles.
