# Etapa 3: Termux e SSH (28/12/2026)

**Resultado: SSH pelo Wi-Fi entrando só com chave. O `sshd` sobe sozinho quando o celular liga. Etapa concluída.**

## Termux e OpenSSH

O Termux veio do F-Droid, com OpenSSH 10.6p2 em `i686` (x86 de 32 bits).

## Chave e primeiro teste, pelo cabo

- A chave **pública** foi levada ao celular pelo cabo, com `adb reverse` e um servidor HTTP local do Python no PC.
- O primeiro teste foi feito com `adb forward`, com o `sshd` escutando só em `127.0.0.1`. Nada ficou exposto na rede.

## Só chave, sem senha

No início do `sshd_config` do Termux, com o original guardado em `sshd_config.antes`:

```text
PasswordAuthentication no
KbdInteractiveAuthentication no
PubkeyAuthentication yes
```

**Aprendizado:** nesta versão, `sshd -T` mostra os nomes das opções com maiúsculas, então a conferência com `grep` precisa de `-i`.

## Teste pelo Wi-Fi

Com a chave (deve entrar):

```bash
ssh -i ~/.ssh/zenfone5 -o IdentitiesOnly=yes -o HostKeyAlias='[127.0.0.1]:8022' -p 8022 <USUARIO>@<IP_DO_CELULAR> 'whoami; uptime'
```

Sem a chave (deve recusar):

```bash
ssh -o PubkeyAuthentication=no -o HostKeyAlias='[127.0.0.1]:8022' -p 8022 <USUARIO>@<IP_DO_CELULAR>
```

O primeiro entrou e respondeu o nome do usuário e o `uptime` (9h04 ligado). O segundo foi recusado com `Permission denied (publickey)`.

O `HostKeyAlias` faz o PC reconhecer o celular pela mesma identidade aceita no teste pelo cabo.

## Início automático

O Termux:Boot 0.8.1 (F-Droid) executa o script `~/.termux/boot/iniciar-ssh`, que roda `termux-wake-lock` e `sshd`.

**Problema:** na primeira tentativa, o SSH respondeu `Connection refused`. O Termux:Boot é um aplicativo separado do Termux e não estava instalado.

**Depois de instalar**, ainda foi preciso abrir o Termux:Boot uma vez. Para conferir:

```bash
adb shell dumpsys package com.termux.boot | grep stopped
```

Antes de abrir, mostrava `stopped=true`; depois, `stopped=false`.

**Confirmado em 28/12:** com 1 minuto ligado e sem abrir o Termux, o SSH pelo Wi-Fi já respondia.

```text
 18:29:43 up 1 min,  0 users,  load average: 4.85, 1.36, 0.46
```

## IP fixo e atalho no PC

O IP do celular foi reservado no roteador, **sem abrir portas**. Depois de mais um reinício, o SSH voltou sozinho.

No PC, um alias no `~/.zshrc` encurta o comando:

```bash
alias sshzenfone="ssh -i ~/.ssh/zenfone5 -o IdentitiesOnly=yes -o HostKeyAlias='[127.0.0.1]:8022' -p 8022 <USUARIO>@<IP_DO_CELULAR>"
```

```bash
sshzenfone 'whoami; uptime'
```

## Continuação

O primeiro serviço é o [monitor de saúde](etapa-4-monitor.md).

A regra continua: usar só na rede de casa, sem abrir portas no roteador.
