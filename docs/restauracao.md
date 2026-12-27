# Restauração

> [!IMPORTANT]
> A firmware foi autenticada, mas a restauração **nunca foi testada** neste aparelho.

## Arquivo

- `UL-ASUS_T00F-WW-2.22.40.540-user.zip`, 796130203 bytes
- SHA-256: `0a1110b4e2cb145f4b55eb989130b82f38f5298142ceb78bfda3d9c2aa0215b2`
- [Cópia **não oficial** no Google Drive](https://drive.google.com/file/d/0B0dZLXvYzW_7aTlPR2pobXpnMGs/view?usp=drivesdk). Confira sempre a assinatura antes de usar.

Conferência, com o certificado copiado do seu próprio celular:

```bash
adb pull /system/etc/security/otacerts.zip ~/otacerts.zip
python3 scripts/conferir-firmware.py ~/Downloads/UL-ASUS_T00F-WW-2.22.40.540-user.zip ~/otacerts.zip
```

## Peças do zip (MD5)

| Arquivo | MD5 |
|---|---|
| `boot.img` | `8ccc3801df24d473fdb31822c6590f28` |
| `fastboot.img` | `87688d4257fcc515604570ffb2212e53` |
| `recovery.img` | `ab22b80b6b7261bdc087a2f3c68e96e7` |
| `dnx_fwr_ctp_a500cg.bin` | `d149857177c9fa7b5db4b5ec5959824e` |
| `ifwi_ctp_a500cg.bin` (59.49) | `dc31eee8e35f646caf76ac23ed1e00d9` |

## Backup deste aparelho

Há um backup conferido das [partições pequenas](particoes.md) no PC, feito com `scripts/backup-twrp.sh`. Ele não inclui `system`, `cache` nem `data`. Os arquivos não entram no repositório, porque podem conter o IMEI. A restauração a partir dele não foi testada.

## Limites

- O zip exige região WW, Android 4.4.2 e `ASUS_T00F`, lidos do recovery em uso. Com TWRP instalado, voltar antes o `recovery.img` deste zip.
- Instalar o zip **também regrava o IFWI**: exige cabo firme e bateria carregada.
- Depende de o fastboot ou o recovery ainda abrirem. Se uma gravação de `dnx` ou `ifwi` falhar, o zip pode não bastar.
- Os `dnx` e `ifwi` "vanilla" do repositório do sigo são idênticos aos da ASUS; o `fastboot` e o `recovery` **não são**. Para restaurar, usar os deste zip.
- Guardar uma segunda cópia fora do PC.

## Firmware que não serve como referência principal

`UL-ASUS_T00F-WW-2.22.40.54-user.zip` (796091139 bytes, SHA-256 `6f810c335587ae339874be6a968c8488d5f172a849c14c2af3eeb1e58b7a5aea`) é autêntica, mas de 27/05/2015, mais antiga que a instalada.
