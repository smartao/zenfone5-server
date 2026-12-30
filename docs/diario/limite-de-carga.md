# Limite de carga da bateria (30/12/2026)

**Resultado: com um kernel recompilado, a carga para por volta de 85% (cerca de 4,11 V).**

> [!CAUTION]
> Isto grava a partição `boot`. O patch é específico para o kernel desta ROM e deste aparelho.

## Por que mexer no kernel

Lendo o [código da ROM](https://github.com/furkngld/lineage-18.1-asus-T00F) (tag `v18.1-20261218-2247`):

- Não há limite de carga pronto para o usuário.
- O normal é carregar até 4,32 V. A função `smb347_set_voltage` já sabe usar 4,11 V, mas só com a bateria quente.
- O kernel regrava a tensão a cada 60 s, então um script que mexesse no carregador seria desfeito.

> [!WARNING]
> **Nunca escreva em `/proc/thermal_charging_limit`.** Escrever `0` desliga a proteção térmica.

## A mudança

Uma linha, `on = true;`, no início de `smb347_set_voltage`: [teto-411.patch](../../kernel/teto-411.patch). O limite é por **tensão**, não por porcentagem, por isso não fica exatamente em 80%.

## Compilação

- Mesmo compilador do original (AOSP GCC 4.9, branch `lineage-18.1`), com `lineage_T00F_defconfig` e `TARGET_BUILD_VARIANT=userdebug`. Sem essa variável, o Wi-Fi entra com código de teste.
- Conferência antes de mudar: sem alterações, os textos do kernel saíram iguais aos do original, exceto as datas. Reempacotar o kernel original com `pack_intel` gerou um `boot.img` idêntico byte a byte.
- Foram montados dois zips que gravam só o `boot`: um com o teto e outro com o original, para voltar. Os binários não entram no repositório.

## Instalação e medições

Com confirmação, o zip com o teto foi instalado pelo TWRP. O Android ligou normalmente.

| Hora (30/12, na tomada) | Carga | Tensão | Temperatura |
|---|---|---|---|
| 11:11 | 75% | 3944 mV | não anotada |
| 11:57 | 84% | 4118 mV | 31,6 °C |
| 13:45 | 86% | 4081 mV | 35,3 °C |

São medições de um só dia.

## Como voltar

Instalar o `boot-original.zip` pelo TWRP. Reinstalar ou atualizar a ROM também desfaz o teto, e a bateria volta a carregar até 100%.
