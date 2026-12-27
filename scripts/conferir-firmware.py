#!/usr/bin/env python3
"""Confere se um zip de atualização Android foi assinado com o certificado do celular.

Uso: python3 conferir-firmware.py FIRMWARE.zip otacerts.zip
Só lê os dois arquivos; não acessa o celular nem a internet.
Precisa do openssl (já vem no Linux Mint).
"""
import hashlib, os, struct, subprocess, sys, tempfile, zipfile


def main(firmware, otacerts):
    size = os.path.getsize(firmware)
    with open(firmware, "rb") as f:
        f.seek(max(0, size - 6))
        rodape = f.read(6)
        sig_start, marca, comment = struct.unpack("<HHH", rodape)
        if marca != 0xFFFF or not 6 < sig_start <= comment or comment + 22 > size:
            print("REPROVADO: o zip nao tem assinatura de atualizacao Android.")
            return 1
        f.seek(size - sig_start)
        assinatura = f.read(sig_start - 6)
        restante = size - comment - 2
        f.seek(0)
        sha = hashlib.sha256()
        with tempfile.TemporaryDirectory(dir=os.path.dirname(os.path.abspath(firmware))) as d:
            conteudo, sig, cert = (os.path.join(d, n) for n in ("conteudo", "sig.der", "cert.pem"))
            with open(conteudo, "wb") as out:
                while restante:
                    bloco = f.read(min(1 << 20, restante))
                    if not bloco:
                        break
                    out.write(bloco)
                    sha.update(bloco)
                    restante -= len(bloco)
            sha.update(f.read())
            with open(sig, "wb") as out:
                out.write(assinatura)
            aprovado = False
            with zipfile.ZipFile(otacerts) as z:
                for nome in z.namelist():
                    with open(cert, "wb") as out:
                        out.write(z.read(nome))
                    print("Certificado do celular:", nome)
                    print(subprocess.run(["openssl", "x509", "-in", cert, "-noout", "-subject", "-fingerprint", "-sha256"],
                                         capture_output=True, text=True).stdout.strip())
                    r = subprocess.run(["openssl", "cms", "-verify", "-binary", "-inform", "DER", "-in", sig,
                                        "-content", conteudo, "-certfile", cert, "-nointern", "-noverify",
                                        "-out", os.devnull], capture_output=True, text=True)
                    if r.returncode == 0:
                        aprovado = True
                    else:
                        print("openssl:", r.stderr.strip())
    print("Tamanho:", size, "bytes")
    print("SHA-256:", sha.hexdigest())
    if not aprovado:
        print("REPROVADO: a assinatura nao confere com o certificado do celular. Nao use este arquivo.")
        return 1
    with zipfile.ZipFile(firmware) as z:
        nomes = z.namelist()
        if "META-INF/com/android/metadata" in nomes:
            print("--- metadata ---")
            print(z.read("META-INF/com/android/metadata").decode(errors="replace").strip())
        print("--- arquivos na raiz do zip ---")
        for i in z.infolist():
            if "/" not in i.filename:
                print(i.file_size, i.filename)
    print("APROVADO: assinado com o certificado do celular.")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1], sys.argv[2]))
