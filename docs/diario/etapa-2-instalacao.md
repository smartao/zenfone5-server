# Etapa 2: instalação da LineageOS 18.1 (27/12/2026)

**Resultado: LineageOS 18.1 instalada e iniciando. O teste de repouso foi feito no dia seguinte.**

## Antes de apagar

- O backup das partições pequenas também foi conferido na cópia do HD externo.
- A versão escolhida foi a de 18/12/2026, anterior à mudança do `/system` para squashfs. O SHA-256 do zip foi conferido no PC, e o MD5 no celular bateu com o do PC.
- `/data` ficou em ext4 (o `fstab` da ROM aceita f2fs ou ext4).

## Wipe e instalação

Com aprovação, pelo TWRP 3.0.M5: wipe de Dalvik, System, Data, Internal Storage e Cache. Em seguida, instalação do zip completo da [ROM](https://github.com/furkngld/lineage-18.1-asus-T00F/releases), que terminou com `script succeeded`. O instalador grava só `system` e `boot`, e aceitou o modelo que o TWRP informa (`ASUS_T00F`).

A LineageOS carregou e chegou à configuração inicial.

> [!IMPORTANT]
> Deixe **desligada** a opção "Atualizar o recovery Lineage junto com o SO". Ela foi desaconselhada para preservar o TWRP.

## Conferências

```bash
adb devices
adb shell getprop ro.build.version.release
adb shell getprop ro.lineage.version
adb shell 'ping -c 3 github.com'
adb shell 'df -h /data /system'
adb shell uptime
```

```text
<SERIAL>	device
11
18.1-20261218-UNOFFICIAL-T00F
3 packets transmitted, 3 received, 0% packet loss, time 2002ms
rtt min/avg/max/mdev = 17.881/38.153/75.620/26.523 ms
Filesystem            Size  Used Avail Use% Mounted on
/dev/block/mmcblk0p10 4.9G  645M  4.2G  13% /data/user/0
/dev/block/mmcblk0p9  1.2G  1.1G   84M  94% /apex/com.android.wifi
 15:13:15 up 10 min,  0 users,  load average: 2.82, 2.47, 1.49
```

## Continuação

O primeiro reinício entrou em loop: ver [loop depois do primeiro reinício](etapa-2-loop.md).

## Pendente

- Continuar observando travamentos no uso ([teste de repouso](etapa-2-loop.md#teste-de-repouso)).
- SSH no Termux: ver [Etapa 3](etapa-3-termux-ssh.md).
