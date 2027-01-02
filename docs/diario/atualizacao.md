# Atualização automática dos scripts (01/01/2027)

**Situação: funcionando no ZenFone desde 01/01/2027. A primeira mudança na `main` (dca4e04) chegou sozinha às 22:31, reiniciando só o monitor. O início junto com o celular ainda não foi testado com um reinício.**

O [atualizar.sh](../../scripts/atualizar.sh) roda no Termux e, a cada 15 minutos, pergunta ao GitHub qual é o último commit da `main`. Se `painel.py`, `ar_lg.py` ou `monitor.sh` mudaram, ele:

1. baixa os arquivos em `~/monitor/novo` e testa antes de trocar;
2. guarda os atuais em `~/monitor/anterior`, troca e reinicia só o que mudou;
3. se o painel não responder ou o monitor não gravar uma leitura, restaura os anteriores;
4. não tenta de novo um conteúdo que já falhou.

Commit só de documentação não reinicia nada. `hosts.txt`, chaves e registros não são tocados. Ele não atualiza a si mesmo.

> [!WARNING]
> Tudo o que entrar na `main` passa a rodar no celular sem conferência. Use verificação em duas etapas na conta do GitHub. Os testes não pegam um script que abre normalmente e faz a coisa errada.

## Instalação

No Termux (ou por SSH):

```bash
cd ~/monitor
curl -fLO https://raw.githubusercontent.com/smartao/zenfone5-server/main/scripts/atualizar.sh
chmod 700 atualizar.sh
./atualizar.sh agora
```

Para iniciar com o celular, criar `~/.termux/boot/iniciar-atualizador`:

```bash
#!/data/data/com.termux/files/usr/bin/bash
nohup bash "$HOME/monitor/atualizar.sh" > /dev/null 2>&1 &
```

## Uso

- Registro: `~/monitor/atualizar.log`.
- Verificar na hora: `~/monitor/atualizar.sh agora`.
- Pausar: `touch ~/monitor/pausar-atualizacao`; apagar o arquivo para voltar.

## Como voltar

Apagar `~/.termux/boot/iniciar-atualizador` e rodar `pkill -f "[a]tualizar.sh"`. A última versão anterior dos scripts fica em `~/monitor/anterior`.
