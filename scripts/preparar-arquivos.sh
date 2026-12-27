#!/bin/bash
# Fase 1 da Etapa 2: prepara os arquivos no PC. Não usa adb nem fastboot.
ZIP="${ZIP:-$HOME/Downloads/UL-ASUS_T00F-WW-2.22.40.540-user.zip}"
D="${D:-$HOME/zenfone-etapa2}"
GH=https://raw.githubusercontent.com
mkdir -p "$D"/{desbloqueio,volta,twrp} && cd "$D" || exit 1
echo "0a1110b4e2cb145f4b55eb989130b82f38f5298142ceb78bfda3d9c2aa0215b2  $ZIP" | sha256sum -c
unzip -ojq "$ZIP" fastboot.img recovery.img ifwi.zip -d volta
unzip -ojq volta/ifwi.zip '*dnx_fwr_ctp_a500cg.bin' '*ifwi_ctp_a500cg.bin' -d volta
wget -nv -O desbloqueio/fastboot.img $GH/sigo/asus-zenfone-5-root/HEAD/files/root/fastboot.img
wget -nv -O desbloqueio/ifwi_ctp_a500cg.bin $GH/sigo/asus-zenfone-5-root/HEAD/files/root/ifwi_ctp_a500cg.bin
wget -nv -O twrp/twrp-3.0.M5.img $GH/angristan/zenfone-t00f-recovery/HEAD/files/twrp/recovery.img
cat > MD5SUMS <<'MD5'
0292b1021091fe09826d59fe142d47ad  desbloqueio/fastboot.img
e2f67a8c00ab3863f6663fe5ab943d18  desbloqueio/ifwi_ctp_a500cg.bin
87688d4257fcc515604570ffb2212e53  volta/fastboot.img
ab22b80b6b7261bdc087a2f3c68e96e7  volta/recovery.img
d149857177c9fa7b5db4b5ec5959824e  volta/dnx_fwr_ctp_a500cg.bin
dc31eee8e35f646caf76ac23ed1e00d9  volta/ifwi_ctp_a500cg.bin
2961f43ca90076fec6267e7591f2d359  twrp/twrp-3.0.M5.img
MD5
md5sum -c MD5SUMS && echo "TUDO CERTO" || echo "HA ERRO: NAO USAR"
