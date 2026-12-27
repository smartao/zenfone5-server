#!/bin/bash
# Copia as partições pequenas com o celular no TWRP. Só lê o celular (/tmp do TWRP fica na RAM).
# Os arquivos gerados podem conter o IMEI: não publicar.
D="$HOME/zenfone-etapa2/backup-$(date +%Y%m%d-%H%M)"
mkdir -p "$D" && cd "$D" || exit 1
[ "$(adb get-state)" = "recovery" ] || { echo "Celular nao esta no TWRP"; exit 1; }
adb shell ls -l /dev/block/by-name/ | tr -d '\r' > mapa.txt
adb shell cat /proc/partitions | tr -d '\r' > partitions.txt
erros=0
for p in mmcblk0boot0 mmcblk0boot1 mmcblk0gp0 mmcblk0p{1,2,3,4,5,7,8}; do
  kb=$(awk -v n="$p" '$4==n{print $3}' partitions.txt)
  r1=$(adb shell "sync; echo 3 > /proc/sys/vm/drop_caches; dd if=/dev/block/$p of=/tmp/p.img bs=512 2>/dev/null; md5sum /tmp/p.img" | awk '{print $1}')
  r2=$(adb shell "echo 3 > /proc/sys/vm/drop_caches; dd if=/dev/block/$p bs=512 2>/dev/null | md5sum" | awk '{print $1}')
  adb pull /tmp/p.img "$p.img" >/dev/null 2>&1
  adb shell rm -f /tmp/p.img
  pc=$(md5sum "$p.img" | awk '{print $1}')
  tam=$(stat -c%s "$p.img")
  if [ -n "$r1" ] && [ "$r1" = "$r2" ] && [ "$r1" = "$pc" ] && [ "$tam" = "$(( ${kb:-0} * 1024 ))" ]; then
    echo "OK   $p ($tam bytes)"
  else
    echo "ERRO $p leitura1=$r1 leitura2=$r2 pc=$pc tamanho=$tam"; erros=1
  fi
done
adb pull /factory factory-arquivos >/dev/null 2>&1 && echo "OK   arquivos de /factory" || { echo "ERRO arquivos de /factory"; erros=1; }
md5sum *.img > MD5SUMS
cat mapa.txt
echo "Pasta: $D"
[ $erros = 0 ] && echo "BACKUP CONFERIDO" || echo "HA ERRO: NAO APAGAR NADA NO CELULAR"
