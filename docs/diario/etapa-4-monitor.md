# Etapa 4: monitor de saúde do celular (28 e 29/12/2026)

**Resultado: concluída. O [monitor.sh](../../scripts/monitor.sh) registrou 249 leituras sem falhas. A queda de memória vista no teste provavelmente era efeito da medida (ver abaixo).**

## O que ele faz

A cada 5 minutos grava uma linha em `~/monitor/saude.csv`, no próprio celular: data, bateria (%), temperatura (°C), estado da bateria, memória disponível (MB) e espaço livre (MB).

```bash
~/monitor/monitor.sh uma-vez   # uma leitura
~/monitor/monitor.sh           # fica rodando
```

## Instalação

- Instalar o **aplicativo** Termux:API (F-Droid) **e** o pacote `termux-api` (`pkg install termux-api`).
- Copiar o `monitor.sh` para `~/monitor/` e dar permissão com `chmod 700`.
- Para iniciar com o celular, o Termux:Boot executa `~/.termux/boot/iniciar-monitor`, com:

```bash
exec "$HOME/monitor/monitor.sh"
```

## Problemas encontrados

- **Bateria sem resposta:** sem o aplicativo Termux:API, o `termux-battery-status` não responde e o `timeout` encerra com código 124.
- **Espaço em disco:** o `df` do Termux não aceita `-m`. O script usa `df -Pk` e divide por 1024.

## Teste

O início automático funcionou no reinício de 28/12 às 19:38. Depois, o celular ficou 20h41 ligado sem reiniciar.

| Medida | Resultado |
|---|---|
| Leituras / falhas / buracos | 249 / 0 / 0 |
| Temperatura máxima | 35,7 °C (28/12, 19:38) |
| Bateria | De 100% a 32%, até voltar à carga |
| Memória disponível mínima | 68 MB |

Amostra, uma linha por hora ou mais (data, bateria, temperatura, estado, memória, espaço):

```text
2026-12-28 19:36:23,100,33.8,FULL,349,3751
2026-12-28 20:33:44,95,31.7,NOT_CHARGING,800,3755
2026-12-28 23:33:55,84,31.6,NOT_CHARGING,550,3724
2026-12-29 04:34:14,69,31.4,NOT_CHARGING,496,3728
2026-12-29 08:34:29,54,31.4,NOT_CHARGING,71,3728
2026-12-29 09:34:33,50,29.5,NOT_CHARGING,101,3728
2026-12-29 13:34:49,35,29.0,NOT_CHARGING,339,3702
2026-12-29 15:34:56,59,33.3,CHARGING,321,3700
```

> [!NOTE]
> Neste aparelho, o estado aparece como `NOT_CHARGING` mesmo enquanto a bateria descarrega.

## Em aberto

A memória disponível caiu de cerca de 800 MB para 320 MB ao longo do teste, chegou a 68 MB na manhã de 29/12 e depois se recuperou em parte. Na época a causa ficou sem explicação.

**Atualização de 01/01/2027:** o monitor gravava só a memória totalmente livre, sem o cache de arquivos que o Android libera quando precisa. Numa queda parecida (391 para 96 MB), o diagnóstico mostrou cerca de 900 MB em cache e swap sem uso, ou seja, não faltava memória. O [monitor.sh](../../scripts/monitor.sh) passou a contar o cache como disponível, então os números novos não se comparam com os desta etapa. Instalado no celular em 01/01/2027 às 21:42: a memória disponível passou a aparecer em cerca de 1,1 GB, no painel e na nuvem. A medida é um pouco otimista (o Android informava cerca de 940 MB).

Durante a etapa também foi corrigido um serviço que abortava sem parar: ver [o `mmgr`](etapa-4-mmgr.md). Não está demonstrado que ele cause a queda de memória.
