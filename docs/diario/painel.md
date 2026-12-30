# Painel de saúde e monitor de hosts (30/12/2026)

**Resultado: o [painel.py](../../scripts/painel.py) abre pela rede de casa e voltou sozinho depois de um reinício (só um testado).**

## O que ele faz

Uma página na porta 8080 do celular com:

- a saúde do aparelho (bateria, temperatura, memória, carga da CPU e espaço), com gráficos de 24 h a partir do [monitor](etapa-4-monitor.md);
- o estado de cada host de `~/monitor/hosts.txt`, por ping ou HTTP 200 ([exemplo](../../scripts/hosts.exemplo.txt));
- as quedas e voltas, gravadas em `~/monitor/hosts-eventos.csv`.

O ping roda a cada 10 s, o HTTP a cada 60 s, e a página se atualiza a cada 10 s.

Não há avisos: ele só registra.

> [!WARNING]
> A página **não tem senha**. Usar só na rede de casa e não abrir a porta no roteador.

## Visual

Refeito e aprovado no celular em 30/12:

- resumo no topo e amarelo para o que pede atenção;
- mensagens de falha em português;
- gráficos das últimas 24 h em escala fixa;
- quedas com a duração;
- duas colunas no computador.

## Instalação

1. Instalar o Python no Termux (3.14.11 aqui: 43 pacotes, 667 MB, sem atualizar os que já existiam).
2. Copiar o `painel.py` para `~/monitor/` e testar com `python ~/monitor/painel.py testar`.
3. Criar o `~/monitor/hosts.txt`.
4. Para iniciar com o celular, o Termux:Boot executa `~/.termux/boot/iniciar-painel`. O log fica em `~/monitor/painel.log`.

## O que aprendemos

- O `/proc/stat` é bloqueado neste Android, então o painel mostra a carga média da CPU.
- A memória é lida pelo `free`, como no monitor.

## Como voltar

Apagar `~/.termux/boot/iniciar-painel` e rodar `pkill -f painel.py`.
