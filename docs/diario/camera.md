# Câmera consertada (31/12/2026)

**Resultado: o app Câmera tira foto depois de uma correção de 1 byte no driver. Testado com um reinício.**

A câmera de segurança (foto periódica) ainda está em andamento.

> [!CAUTION]
> Isto altera um arquivo do sistema. O deslocamento vale só para o arquivo com o SHA-256 original indicado abaixo. Confira antes de mudar qualquer byte. O binário é da ASUS e não está neste repositório.

## Problema

O app Câmera e o `termux-camera-photo` falhavam. O `mediaserver` abortava em `android::EXIFMaker::clear()`, dentro de `/system/lib/hw/camera.vendor.redhookbay.so`:

```text
FORTIFY: memcpy: prevented 16-byte write into 10-byte buffer
```

## Causa

A função lê `ro.product.model` e copia o nome, menos os 5 primeiros caracteres, para um espaço de 10 bytes. Foi feita para `ASUS_T00J`. A ROM informa `ASUS Zenfone 5 (T00J)`, com 21 caracteres, e sobram 16.

Encurtar o nome no `build.prop` não teria efeito: pelo código da ROM, o `init` o sobrescreve em todo boot.

## Correção

Um byte no deslocamento `0x9da2d`: `0x6b` para `0x6e`. Só o `clear()` passa a ler uma propriedade que não existe (`product.model`) e cai no caminho de reserva, que limita o tamanho da cópia.

| Arquivo | SHA-256 |
|---|---|
| Original (1120480 bytes) | `ff49858dc5359a165ea822be22aa2329e032c4d9eb901cc89796832491c86126` |
| Corrigido | `31e3998d80fc1362d0714cf004e0124c295146c25b102a33dfaa14ad4fcdc329` |

Gravado com aprovação: `adb root`, `/` remontado para escrita, `cp` sobre o arquivo (mantém permissões e contexto), `/` de volta a somente leitura e reinício.

## Como voltar

Copiar o arquivo original, guardado no PC, para o mesmo lugar, do mesmo modo, e reiniciar. Reinstalar a ROM também desfaz a correção.
