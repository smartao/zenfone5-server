#!/usr/bin/env python3
"""Mostra a identidade do recovery e as peças de uma firmware do ZenFone 5.

Uso: python3 inspecionar-firmware.py FIRMWARE.zip
Só lê o zip; não acessa o celular nem a internet e não grava nada.
"""
import bz2, hashlib, io, lzma, sys, zipfile, zlib

CHAVES = ("ro.product.", "ro.build.product", "ro.build.asus.sku", "ro.build.date.utc",
          "ro.build.version.release", "ro.build.fingerprint", "ro.build.version.incremental",
          "ro.build.display.id", "ro.secure")


def ramdisks(dados):
    """Devolve cada cpio compactado encontrado dentro da imagem."""
    formatos = ((b"\x1f\x8b\x08", lambda: zlib.decompressobj(31)),
                (b"\xfd7zXZ\x00", lambda: lzma.LZMADecompressor(lzma.FORMAT_XZ)),
                (b"\x5d\x00\x00", lambda: lzma.LZMADecompressor(lzma.FORMAT_ALONE)),
                (b"BZh", bz2.BZ2Decompressor))
    for magia, novo in formatos:
        pos = dados.find(magia)
        while pos >= 0:
            try:
                inicio = novo().decompress(dados[pos:pos + 65536])
                if inicio[:6] in (b"070701", b"070702"):
                    yield novo().decompress(dados[pos:])
            except (zlib.error, lzma.LZMAError, OSError, EOFError, ValueError):
                pass
            pos = dados.find(magia, pos + 1)


def arquivos_cpio(c):
    p = 0
    while c[p:p + 6] in (b"070701", b"070702"):
        campos = [int(c[p + 6 + i * 8:p + 14 + i * 8], 16) for i in range(13)]
        tam, tnome = campos[6], campos[11]
        nome = c[p + 110:p + 110 + tnome - 1].decode(errors="replace")
        ini = (p + 110 + tnome + 3) & ~3
        if nome == "TRAILER!!!":
            return
        yield nome, c[ini:ini + tam]
        p = (ini + tam + 3) & ~3


def main(caminho):
    with zipfile.ZipFile(caminho) as z:
        print("=== peças (MD5) ===")
        for nome in ("boot.img", "fastboot.img", "droidboot.img", "recovery.img", "splash.bin"):
            if nome in z.namelist():
                d = z.read(nome)
                print(hashlib.md5(d).hexdigest(), len(d), nome)
        if "ifwi.zip" in z.namelist():
            with zipfile.ZipFile(io.BytesIO(z.read("ifwi.zip"))) as f:
                for nome in f.namelist():
                    d = f.read(nome)
                    extra = ""
                    if nome.split("/")[-1].startswith("ifwi") and d[0x3F5E0:0x3F5E4] == b"$FIP":
                        extra = " versao %02X.%02X" % (d[0x3F5E0 + 0x29], d[0x3F5E0 + 0x28])
                    print(hashlib.md5(d).hexdigest(), len(d), "ifwi.zip/" + nome + extra)
        for img in ("recovery.img", "boot.img"):
            if img not in z.namelist():
                continue
            print("=== propriedades em", img, "===")
            achou = False
            for c in ramdisks(z.read(img)):
                for nome, d in arquivos_cpio(c):
                    if nome.endswith(".prop"):
                        achou = True
                        print("[" + nome + "]")
                        for linha in d.decode(errors="replace").splitlines():
                            if linha.startswith(CHAVES):
                                print("  " + linha)
                    elif nome.endswith((".rc", ".sh")) and (b"T00J" in d or b"T00F" in d):
                        print("[" + nome + "] linhas que citam o modelo:")
                        for linha in d.decode(errors="replace").splitlines():
                            if "T00J" in linha or "T00F" in linha:
                                print("  " + linha.strip()[:200])
            if not achou:
                print("nenhum arquivo .prop encontrado (formato nao reconhecido)")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
