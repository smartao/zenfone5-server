# Mapa de partições

Lido pelo TWRP 3.0.M5 neste T00J em 27/12/2026. Memória interna: `mmcblk0`, 7626752 KiB (aparelho de 8 GB).

| Dispositivo | Nome | Tamanho (KiB) | No backup |
|---|---|---|---|
| `mmcblk0boot0` | (área de boot) | 4096 | Sim |
| `mmcblk0boot1` | (área de boot) | 4096 | Sim |
| `mmcblk0gp0` | (sem nome) | 8192 | Sim |
| `mmcblk0p1` | `reserved` | 131072 | Sim |
| `mmcblk0p2` | `panic` | 8192 | Sim |
| `mmcblk0p3` | `factory` | 32768 | Sim, imagem e arquivos |
| `mmcblk0p4` | `misc` | 8192 | Sim |
| `mmcblk0p5` | `config` | 32768 | Sim |
| `mmcblk0p6` | `cache` | 524288 | Não |
| `mmcblk0p7` | `APD` | 196608 | Sim |
| `mmcblk0p8` | `ADF` | 32768 | Sim |
| `mmcblk0p9` | `system` | 1331200 | Não (volta pelo zip da ASUS) |
| `mmcblk0p10` | `data` | 5320684 | Não |

A partição `mmcblk0rpmb` também não foi copiada. `boot` e `recovery` não aparecem em `by-name`.
