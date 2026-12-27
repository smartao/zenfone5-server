# Plano da Etapa 2: desbloqueio, TWRP e ROM

> [!CAUTION]
> **Em andamento.** Feitas a fase 1 e as três gravações da fase 2. O Android iniciou. O teste de um dia (fase 3) foi dispensado, porque o aparelho quase não é usado. Na fase 4, o TWRP foi gravado e abriu; o backup das partições pequenas foi feito e conferido (sem `system`, `cache` e `data`). A fase 5 não foi executada. Cada gravação depende de uma confirmação própria, depois de entender o risco e a volta.

| Fase | O que muda no celular | Risco | Como voltar | Só avança se |
|---|---|---|---|---|
| 1. Preparar no PC (feita) | Nada | Nenhum para o celular | Não precisa | Todos os MD5 conferirem |
| 2. Desbloquear | `fastboot`, `dnx` e `ifwi` | Alto | Regravar as peças da ASUS, se o fastboot abrir | O Android 4.4 ligar normalmente |
| 3. Observar por um dia | Nada | Podem surgir travamentos | Igual à fase 2 | Não houver travamento |
| 4. TWRP e backup | `recovery` | Médio | Regravar o recovery da ASUS | O backup estiver conferido no PC |
| 5. Instalar a ROM | Sistema, boot e dados | Médio; apaga tudo | Recovery da ASUS e zip 2.22.40.540 | Wi-Fi e estabilidade passarem |

## Fase 2: desbloquear

O `fastboot` modificado vem de um build mais antigo (2.21.40.30, de 2014) que o instalado, com outro kernel. O `ifwi` passa de 59.49 para 59.A1.

Condições: bateria acima de 80%, o cabo que funciona ligado direto ao PC, e o PC na tomada, sem suspender.

| Ordem | Gravação | O que faz | Risco | Como voltar |
|---|---|---|---|---|
| 1 | `fastboot` modificado | Aceita o `ifwi` desbloqueado | O modo fastboot pode não abrir | Regravar o da ASUS. Se o fastboot não abrir, tentar o zip pelo recovery (não testado) |
| 2 | `dnx` da ASUS | Regrava a mesma peça de inicialização | Interrupção pode impedir o celular de ligar | Regravar, se o fastboot abrir |
| 3 | `ifwi` desbloqueado | Troca o estado de bloqueio | **O maior risco**: pode inutilizar o aparelho | Regravar o da ASUS se o fastboot abrir. Se não abrir, não há volta confirmada |

Para desfazer o desbloqueio: gravar `fastboot`, `dnx` e `ifwi` da ASUS **sem reiniciar entre eles**, porque há relato de que o fastboot mais novo não grava o `ifwi` modificado (não testado).

Sequência de referência, da primeira metade do [método do sigo](https://github.com/sigo/asus-zenfone-5-root):

```bash
# Já executado em 27/12/2026. Registro, não repetir
sudo fastboot flash fastboot desbloqueio/fastboot.img
sudo fastboot reboot-bootloader
# parada: o fastboot abriu de novo?
sudo fastboot flash dnx volta/dnx_fwr_ctp_a500cg.bin
sudo fastboot flash ifwi desbloqueio/ifwi_ctp_a500cg.bin
sudo fastboot reboot-bootloader
```

O último reinício pode levar até 3 minutos, sem tirar o cabo. O script completo do sigo **não** deve ser rodado: ele faz root e desfaz o desbloqueio no fim.

## Fase 3: observar

Vários donos, inclusive de T00J, relatam travamentos depois do desbloqueio. Testar antes da ROM mostra se a causa é o desbloqueio. Se travar, voltar `fastboot`, `dnx` e `ifwi` da ASUS.

## Fase 4: TWRP e backup

Candidato: TWRP 3.0.M5. **Suposição** que funcione no T00J (o caso conhecido é um T00F). O backup inclui a partição `factory`, onde se espera que fiquem os dados do IMEI. Como esse TWRP pode [ler errado em blocos grandes](https://github.com/angristan/zenfone-t00f-recovery/blob/HEAD/docs/data-recovery.md), cada leitura será feita duas vezes, com `bs=512`, e comparada. O backup contém dados únicos do aparelho e não deve ser publicado.

## Fase 5: ROM

Apaga System, Data, Cache e Dalvik. Instalar sempre o zip completo pelo TWRP. A versão de 23/12/2026 mudou o `/system` para squashfs; a de 18/12/2026 é anterior e parece mais prudente para um TWRP antigo. Rever antes da fase.

## Confirmado e suposição

| Ponto | Situação |
|---|---|
| O zip 2.22.40.540 é da ASUS e é o build do celular | Confirmado |
| O recovery da ASUS atende às exigências do zip | Confirmado nos arquivos; instalação não testada |
| O método do sigo funciona no build 20151120_16 | Um relato; o modelo não foi informado |
| Parar na metade do script mantém o desbloqueio | Dedução pelo script e por um caso em T00F |
| Reinstalar o zip da ASUS bloqueia de novo | Um relato; não testado |
| TWRP 3.0.M5 serve no T00J e instala a LineageOS 18.1 | Suposição |
| A LineageOS 18.1 funciona com o bootloader do 4.4 | Suposição |
