# Etapa 2: loop depois do primeiro reinício (28/12/2026)

**Resultado: corrigido. Dois boots seguidos sem loop, apps mantidos e rede funcionando. O teste de repouso continua pendente.**

## Sintoma

Animação de inicialização, tela de desbloqueio e volta à animação, sem o aparelho reiniciar por completo.

## O que já tinha acontecido

Na configuração inicial da LineageOS, um padrão de bloqueio foi cadastrado. A tela não o reconheceu e pediu um novo, e a etapa foi pulada. Nada falhou na hora.

## Causa

- **Confirmado no log:** o `LockSettingsService` falha com `UserNotAuthenticatedException` e derruba o `system_server`.
- **Muito provável, não provado:** a origem é o padrão recusado na configuração inicial, que deixou um registro pela metade no `locksettings.db`.
- **Suposição:** o `gatekeeper` por software da ROM não é compatível com o `keymaster` antigo da ASUS que ela usa. A versão de 23/12/2026 não muda essa parte.

Fontes: [código do LockSettingsService](https://github.com/LineageOS/android_frameworks_base/tree/lineage-18.1/services/core/java/com/android/server/locksettings) e [device tree da ROM](https://github.com/furkngld/lineage-18.1-asus-T00F).

> [!WARNING]
> **Não cadastre PIN, padrão nem senha nesta ROM.** Deixe o bloqueio de tela em "Deslizar". Remover o PIN depois não desfaz o problema.

## Correção

Confirmada antes de executar. Ela apaga só as configurações de tela de bloqueio; apps e arquivos não são tocados. Vale porque `/data` não é criptografada:

```bash
adb shell 'getprop ro.crypto.state; getprop ro.build.type'   # unencrypted, userdebug
```

`adb reboot recovery` não abriu o TWRP: apareceu só a tela de carregamento. Ele abriu depois, ligando pelo botão.

No TWRP, primeiro a cópia para o PC, conferida com `md5sum` nos dois lados:

```bash
for f in locksettings.db locksettings.db-wal locksettings.db-shm locksettings.db-journal; do adb pull "/data/system/$f" .; done
adb shell 'md5sum /data/system/locksettings.db*'
md5sum locksettings.db*
```

O `-journal` não existia. Depois, a troca de nome:

```bash
adb shell 'cd /data/system && mv locksettings.db locksettings.db.antes && mv locksettings.db-wal locksettings.db-wal.antes && mv locksettings.db-shm locksettings.db-shm.antes && sync && echo RENOMEADO'
```

Esses arquivos são dados do aparelho: não publicar.

**Para desfazer** (não testado): no TWRP, apagar o `locksettings.db` novo e os seus `-wal`, `-shm` e `-journal`, e tirar o `.antes` dos nomes. O loop volta.

## Conferência

```bash
adb shell 'uptime; pidof system_server; sleep 60; pidof system_server'
adb shell 'pm list packages -3'
adb shell 'ping -c 3 github.com'
```

O número do processo do `system_server` ficou o mesmo depois de 60 segundos nos dois boots (409 e 408), ou seja, ele não reiniciou. O F-Droid e o Termux continuam instalados, e o `ping` não perdeu pacotes.
