# zenfone5-server

Registro da tentativa de transformar um ASUS ZenFone 5 de 2014 (ASUS_T00J / A501CG) em um servidor leve e laboratório de aprendizado, usando um PC com Linux Mint 22.3.

> [!WARNING]
> Este é um diário de um aparelho específico, não um tutorial testado. O desbloqueio do bootloader pode inutilizar o celular e **ainda não foi feito aqui**. Não copie comandos de gravação sem conferir o seu modelo e a sua firmware.

## Objetivo

Instalar uma ROM custom (candidata: LineageOS 18.1, não oficial) e o Termux. Usos pretendidos, ainda não decididos: SSH, scripts Python, cron e um bot do Telegram que avise quando um site cair.

## Situação em 31/12/2026

| Etapa | Situação |
|---|---|
| 1. Conferir o aparelho e a conexão USB | Concluída |
| Firmware de restauração | Encontrada e autenticada; restauração não testada |
| 2, fase 1: preparar e conferir arquivos no PC | Concluída |
| 2, comparação dos arquivos de desbloqueio e leitura da bateria | Concluídas |
| 2, primeira gravação: `fastboot` modificado | Feita; o fastboot voltou a abrir |
| 2, `dnx` (da ASUS) e `ifwi` (modificado) | Feitas; IFWI 59.A1. Android de fábrica iniciou; teste de um dia dispensado |
| 2, TWRP 3.0.M5 | Gravado e abriu; backup das partições pequenas conferido |
| 2, ROM | LineageOS 18.1 (18/12) instalada e iniciando |
| Loop depois do primeiro reinício | Corrigido; dois boots sem loop |
| Estabilidade em repouso | Passou em um teste de 6h49; não descarta travamentos raros |
| 3. Termux, SSH e serviços | Concluída: SSH por chave, com início automático |
| 4. Monitor de saúde do próprio celular | Concluída |
| `mmgr` (modem) abortando a cada 5 s | Corrigido; testado com um reinício |
| Painel de saúde e monitor de hosts | No ar na rede de casa; voltou após um reinício |
| Estado de casa no Claude Duet | Concluído; envia um resumo sem endereços para a Cloudflare |
| Limite de carga da bateria | Kernel recompilado; para por volta de 85% |
| Câmera | Consertada; uso como câmera de segurança descartado (sem visão noturna) |

**O celular agora roda Android 11 (LineageOS 18.1, não oficial), com o TWRP como recovery. Os dados antigos foram apagados. Não cadastre PIN, padrão nem senha nesta ROM.**

## Aparelho

Dados de antes da instalação, com o Android de fábrica:

| Item | Valor | Como sabemos |
|---|---|---|
| Modelo | ASUS_T00J (ZenFone 5, A501CG) | `adb` |
| Android / firmware | 4.4.2, WW 2.22.40.54, build 20151120_16 | `adb` |
| Droidboot (fastboot) | Original: 2.1 de 20/11/2015. Atual, após a gravação: 2.1 de 08/12/2014 | Foto da tela |
| IFWI | Original: 59.49. Atual: 59.A1 | `adb` e foto |
| CPU | Intel Atom Z2560, x86 de 32 bits, 2 núcleos / 4 threads | `adb` |
| RAM | 2 GB (2032032 kB) | `adb` |
| `/system` e `/data` | 1,2 GB e 4,9 GB | `adb` |
| Memória interna | 8 GB (7626752 KiB) | TWRP, `/proc/partitions` |

## Índice

- [Diário: Etapa 1](docs/diario/etapa-1.md): conexão, cabos e dados do aparelho
- [Diário: Etapa 2, preparação](docs/diario/etapa-2-preparacao.md): pesquisa, firmware e arquivos
- [Diário: Etapa 2, instalação](docs/diario/etapa-2-instalacao.md): wipe, ROM e conferências
- [Diário: Etapa 2, loop no reinício](docs/diario/etapa-2-loop.md): causa provável e correção
- [Diário: Etapa 3, Termux e SSH](docs/diario/etapa-3-termux-ssh.md): acesso por chave
- [Diário: Etapa 4, monitor](docs/diario/etapa-4-monitor.md): bateria, temperatura e memória
- [Diário: Etapa 4, mmgr](docs/diario/etapa-4-mmgr.md): correção e consumo de bateria
- [Diário: painel](docs/diario/painel.md): página de saúde, monitor de hosts e temperatura dos cômodos
- [Diário: atualização automática](docs/diario/atualizacao.md): o celular busca os scripts novos sozinho
- [Diário: limite de carga](docs/diario/limite-de-carga.md): kernel com teto de 4,11 V
- [Diário: câmera](docs/diario/camera.md): correção de 1 byte no driver e foto pelo Termux
- [Plano da Etapa 2](docs/plano-etapa-2.md): desbloqueio, TWRP e ROM
- [Restauração](docs/restauracao.md): firmware, checksums e limites
- [Mapa de partições](docs/particoes.md)
- [Riscos](docs/riscos.md)
- [Fontes](docs/fontes.md)
- [Scripts](scripts/README.md)

## O que não está no repositório

Firmware da ASUS, TWRP e arquivos de desbloqueio (são de terceiros): só links e checksums. Também ficam de fora número de série, senhas, chaves e tokens.

A licença MIT vale para os textos e scripts deste repositório, não para os arquivos de terceiros citados.
