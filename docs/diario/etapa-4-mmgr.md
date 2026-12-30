# Etapa 4: o `mmgr` abortando a cada 5 segundos (29 e 30/12/2026)

**Resultado: corrigido com um arquivo novo em `/system`. Testado com um reinício.**

## Problema

O `/system/bin/mmgr`, gerenciador do modem, abortava (`SIGABRT`) a cada 5 segundos, e o Android o reiniciava sempre. A causa do aborto é desconhecida. Este aparelho não vai usar chip.

## Teste temporário (29/12)

Com `adb root` e `adb shell stop mmgr`, os travamentos zeraram em 40 segundos. Isso não grava nada e se perde ao reiniciar.

## Por que não desativar desde a partida

Segundo as [notas da ROM](https://github.com/furkngld/lineage-18.1-asus-T00F), o áudio precisa do `mmgr` na inicialização, e sem ele o boot pode ficar na animação. Por isso, ele só é parado **depois** que o Android termina de ligar.

## Correção (30/12)

Aprovada antes de executar. É um arquivo novo, `/system/etc/init/parar-mmgr.rc`, com dono `root` e permissão `0644`:

```text
on property:sys.boot_completed=1
    stop mmgr
```

Para gravar: `adb root`, remontar o sistema para escrita, copiar o arquivo, remontar como somente leitura e reiniciar.

## Conferência depois do reinício

| Item | Resultado |
|---|---|
| `mmgr` | `stopped` |
| Travamentos novos em 40 s | 0 |
| Áudio | Testado e funcionando |
| SSH e monitor | Voltaram sozinhos |
| Sistema | Montado de novo como somente leitura (`ro`) |

Só **um** reinício foi testado.

## Bateria

| Noite | `mmgr` | Carga | Consumo |
|---|---|---|---|
| 29/12, 0:34 a 6:34 | Abortando | 81% para 62% | cerca de 3,2% por hora |
| 30/12, 0:10 a 6:10 | Parado | 87% para 73% | cerca de 2,3% por hora |

É uma noite de cada lado. Que toda a economia venha do `mmgr` é **suposição**.

## Como voltar

Apagar `/system/etc/init/parar-mmgr.rc` por `adb` ou pelo TWRP e reiniciar. Reinstalar a ROM também apaga o arquivo, e a correção precisa ser refeita.
