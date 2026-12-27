# Etapa 1: conferir o aparelho (27/12/2026)

**Resultado: concluída. Só leitura, nada foi gravado.**

Nas saídas, o número de série e o nome do usuário e do PC foram retirados.

## 1. `adb` não encontrava o celular

A primeira tentativa foi com `sudo su`, colando todos os comandos de uma vez:

```text
List of devices attached

adb: no devices/emulators found
```

O `adb` não precisa de root aqui. Encerramos o servidor aberto como root (`adb kill-server`, `exit`) e rodamos como usuário normal:

```bash
lsusb
adb devices
```

Mesmo com a Depuração USB ligada, o celular não aparecia no `lsusb`. Ou seja, o problema estava antes do `adb`: cabo, porta ou conector. `sudo dmesg -w` também não mostrava nada ao conectar, e o celular carregava normalmente.

## 2. Solução: o cabo

Vários cabos falharam. Com um cabo bom, o aparelho apareceu:

```text
Bus 003 Device 005: ID 0b05:5481 ASUSTek Computer, Inc. Android
```

**Lição:** carregar não prova que o cabo transfere dados. Para gravações, usar só o cabo que funcionou.

## 3. Autorizar o PC

`adb devices` mostrou `unauthorized`. Bastou aceitar no celular o aviso "Permitir depuração USB?" (marcando "Sempre permitir"):

```text
List of devices attached
<SERIAL>	device
```

## 4. Dados do aparelho

```bash
adb shell getprop ro.product.model
adb shell getprop ro.build.display.id
adb shell getprop ro.bootloader
adb shell getprop sys.ifwi.version
adb shell cat /proc/cpuinfo
adb shell cat /proc/meminfo
adb shell df
```

Trechos da saída:

```text
ASUS_T00J
ASUS_T00J_WW_user_2.22.40.54_20151120_16 release-keys
unknown
59.49
model name      : Intel(R) Atom(TM) CPU Z2560  @ 1.60GHz
MemTotal:        2032032 kB
Filesystem               Size     Used     Free
/system                  1.2G     1.2G    55.1M
/cache                 495.9M   440.0K   495.5M
/data                    4.9G     3.5G     1.4G
```

## 5. Teste do fastboot

```bash
adb reboot bootloader
sudo fastboot devices
sudo fastboot getvar product
sudo fastboot getvar version-bootloader
sudo fastboot reboot
```

```text
<SERIAL>	 FASTBOOT Interface
product: clovertrail
version-bootloader: 
```

O `version-bootloader` vem vazio. A versão foi lida na tela do aparelho: **Droidboot 2.1, build 20/11/2015 18:03:55**, IFWI 59.49. O `fastboot` precisa de `sudo`; o `adb` não.

No menu do droidboot, não usar **FACTORY RESET**.
