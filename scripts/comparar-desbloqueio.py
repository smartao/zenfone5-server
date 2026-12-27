#!/usr/bin/env python3
# Compara os arquivos de desbloqueio com os originais da ASUS. Só lê arquivos no PC.
import hashlib, os, sys, zlib
D = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/zenfone-etapa2")

def ler(p):
    with open(os.path.join(D, p), "rb") as f:
        return f.read()

def ramdisk(d):
    p = d.find(b"\x1f\x8b\x08")
    while p >= 0:
        try:
            c = zlib.decompressobj(31).decompress(d[p:])
            if c[:6] == b"070701":
                return p, c
        except zlib.error:
            pass
        p = d.find(b"\x1f\x8b\x08", p + 1)
    return None, b""

def arquivos(c):
    r, p = {}, 0
    while c[p:p + 6] == b"070701":
        h = [int(c[p + 6 + i * 8:p + 14 + i * 8], 16) for i in range(13)]
        nome = c[p + 110:p + 109 + h[11]].decode(errors="replace")
        i = (p + 110 + h[11] + 3) & ~3
        if nome == "TRAILER!!!":
            break
        r[nome] = c[i:i + h[6]]
        p = (i + h[6] + 3) & ~3
    return r

print("== IFWI")
for p in ("volta/ifwi_ctp_a500cg.bin", "desbloqueio/ifwi_ctp_a500cg.bin"):
    d = ler(p)
    i = 0x3F5E0  # o primeiro bloco $FIP do arquivo dá 00.00; a versão fica neste
    v = "%02X.%02X" % (d[i + 0x29], d[i + 0x28]) if d[i:i + 4] == b"$FIP" else "nao achada"
    print(p, len(d), "bytes, versao", v)

print("== FASTBOOT")
res = []
for p in ("volta/fastboot.img", "desbloqueio/fastboot.img"):
    d = ler(p)
    pos, c = ramdisk(d)
    a = arquivos(c)
    res.append((d, pos, a))
    print(p, len(d), "bytes, ramdisk em", pos, "com", len(a), "arquivos")
    for linha in a.get("default.prop", b"").decode(errors="replace").splitlines():
        if linha.startswith(("ro.build.version.incremental", "ro.build.date=", "ro.build.product",
                             "ro.product.device", "ro.build.version.release", "ro.secure", "ro.debuggable")):
            print("   ", linha)
(d1, p1, a1), (d2, p2, a2) = res
if a1 and a2:
    print("parte antes do ramdisk (kernel) igual:", d1[4096:p1] == d2[4096:p2])
    for n in sorted(set(a1) | set(a2)):
        if a1.get(n) != a2.get(n):
            print("diferente:", n, "| ASUS", len(a1[n]) if n in a1 else "ausente",
                  "| modificado", len(a2[n]) if n in a2 else "ausente")
