# Painel de saúde e monitor de hosts (30 e 31/12/2026)

**Resultado: o [painel.py](../../scripts/painel.py) abre pela rede de casa e voltou sozinho depois de um reinício (só um testado).**

![Exemplo do painel com dados fictícios](../img/painel-exemplo.png)

*Exemplo com **dados fictícios** (inclusive os nomes dos cômodos), gerado pelo `painel.py` atual e visto na tela larga. No celular, os blocos ficam em uma coluna.*

## Como funciona

```mermaid
flowchart TD
    subgraph casa["Rede de casa"]
        hosts["Hosts<br>(ping ou HTTP)"]
        subgraph zen["ZenFone 5"]
            monitor["monitor.sh"] -->|"saude.csv"| painel["painel.py"]
        end
        ares["Ar-condicionados LG"]
        painel -->|"verifica"| hosts
        navegador["Navegador"] -->|"porta 8080"| painel
    end
    subgraph cf["Cloudflare"]
        worker["Worker"] -->|"grava"| d1[("Banco D1")]
    end
    ares -->|"temperatura"| lg["API LG ThinQ"]
    painel -->|"consulta a cada 5 min,<br>somente leitura"| lg
    painel -->|"resumo por HTTPS a cada 60 s"| worker
    voce["Você"] -->|"pergunta"| duet["Claude Duet"]
    duet -->|"consulta pelo conector,<br>somente leitura"| d1
```

## O que ele faz

Uma página na porta 8080 do celular com:

- a saúde do aparelho (bateria, temperatura, memória, carga da CPU e espaço), com gráficos de 24 h a partir do [monitor](etapa-4-monitor.md);
- o estado de cada host de `~/monitor/hosts.txt`, por ping ou HTTP 200 ([exemplo](../../scripts/hosts.exemplo.txt));
- as quedas e voltas, gravadas em `~/monitor/hosts-eventos.csv`;
- a [temperatura dos cômodos](#temperatura-dos-cômodos-opcional) que têm ar-condicionado LG (opcional).

O ping roda a cada 10 s, o HTTP a cada 60 s, e a página se atualiza a cada 10 s. Um host é marcado como fora depois de 5 falhas seguidas no ping ou 3 no HTTP.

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

Depois, no mesmo dia, entrou um gráfico de latência do ping das últimas 24 h. Os pontos eram médias de 5 min; na versão atual, são de 1 min. O valor em ms passou a ser o tempo medido pelo próprio `ping`.

Em 31/12 entraram ícones nos títulos e uma segunda revisão, com 10 ajustes:

- latência dentro do bloco de cada host, com escala própria;
- temperatura crítica em vermelho no topo;
- leitura atrasada com aparência de dado velho e a hora ao lado;
- "sem resposta" marcado como falha também na latência;
- Quedas logo depois de Hosts (no celular);
- durações sem "0 min";
- hora da leitura do host só quando atrasa;
- ícone das quedas sem vermelho;
- aviso "sem leitura do celular" quando nunca houve leitura.

## Estado de casa no Claude Duet (opcional)

Concluído em 30/12. A cada 60 s, o painel envia por HTTPS um resumo para um Worker da Cloudflare, que guarda em um banco D1. O Claude Duet consulta o D1 pelo conector da Cloudflare, que voltou a ficar **somente leitura**.

- **Vai no resumo:** nomes e situação dos hosts, bateria, temperatura, memória, quedas recentes e, desde 31/12, a temperatura dos cômodos (confirmado no banco no mesmo dia). **Não vão endereços.**
- **Configuração no celular:** `~/monitor/nuvem-url` e `~/monitor/chave-nuvem`. A chave é secreta e nenhum dos dois vai para o repositório.
- **Sem sinal:** mais de 3 minutos sem envio conta como "sem sinal". Pode ser internet, luz ou o celular travado.
- **Como voltar:** apagar `nuvem-url` e reiniciar o painel.

O código do Worker não está neste repositório.

## Painel fora de casa (31/12)

Uma página privada no Claude (artefato) lê o último resumo do banco D1 pelo conector da Cloudflare de quem abre, só com consulta de leitura. Mostra hosts, bateria, temperatura, memória livre, cômodos, quedas e os períodos sem sinal. Não mostra CPU nem espaço livre, porque o celular não envia isso. O código da página não está neste repositório. Aberta e conferida na conta em 31/12.

No mesmo dia entraram os gráficos de 24 h: o Worker passou a gravar um ponto a cada 5 min em uma tabela `historico` do D1, guardada por 7 dias. A latência por host só aparece depois de atualizar o `painel.py` no celular. Para voltar atrás, reenviar o Worker anterior e apagar a tabela.

## Temperatura dos cômodos (opcional)

Adicionado e confirmado no celular em 31/12. O ZenFone não tem sensor de temperatura ambiente, mas os ar-condicionados LG com o app ThinQ informam a temperatura do cômodo, inclusive desligados.

O [ar_lg.py](../../scripts/ar_lg.py) lê pela API oficial ThinQ Connect, só com pedidos de leitura. O painel consulta a cada 5 min e mostra um gráfico de 24 h por cômodo. Um ar que nunca deu leitura (desativado, por exemplo) não aparece; um que parar de responder fica com a última leitura e a hora dela. Com o envio para a nuvem ligado, o nome do cômodo, a última temperatura, a hora da leitura e se o ar está ligado vão para o banco privado, para a consulta pelo Claude Duet. A chave da LG não sai do celular.

### Criar a chave só de leitura

1. No PC, abrir `https://connect-pat.lgthinq.com` e **escolher o país certo** na lista do topo (aqui abriu em "Korea", e o login falhou).
2. Entrar com a conta do app. Se o e-mail e a senha não servirem, usar o login por QR code ou PIN, lido pelo app LG ThinQ.
3. Criar um token marcando **só** *Device List Retrieval* e *Device Status Inquiry*.

A chave é um segredo: não colar em chat nem publicar.

### Instalar

No Termux do celular, baixar os dois arquivos, gravar a chave (ela é pedida sem aparecer na tela nem no histórico) e testar:

```bash
cd ~/monitor
curl -fLO https://raw.githubusercontent.com/smartao/zenfone5-server/main/scripts/ar_lg.py
curl -fLO https://raw.githubusercontent.com/smartao/zenfone5-server/main/scripts/painel.py
read -rsp 'Cole a chave e aperte Enter: ' K && echo && (umask 077; printf '%s\n' "$K" > chave-lg); unset K
python ar_lg.py
pkill -f monitor/painel.py
~/.termux/boot/iniciar-painel
```

> [!NOTE]
> Colar o bloco inteiro de uma vez faz o `read` engolir a linha seguinte. Rodar até a linha do `read`, colar a chave e só então o resto.

### Voltar atrás

Apagar `~/monitor/chave-lg`, reiniciar o painel e apagar o token no site da LG. O histórico fica em `~/monitor/comodos.csv` e pode ser apagado também.

## Instalação

1. Instalar o Python no Termux (3.14.11 aqui: 43 pacotes, 667 MB, sem atualizar os que já existiam).
2. Copiar o `painel.py` para `~/monitor/` e testar com `python ~/monitor/painel.py testar`.
3. Criar o `~/monitor/hosts.txt`.
4. Para iniciar com o celular, o Termux:Boot executa `~/.termux/boot/iniciar-painel`. O log fica em `~/monitor/painel.log`.

## O que aprendemos

- O `/proc/stat` é bloqueado neste Android, então o painel mostra a carga média da CPU.
- A memória disponível é lida do `/proc/meminfo` (livre + cache de arquivos + slab recuperável), como no monitor. Até 01/01/2027 contava só a memória livre.

## Como voltar

Apagar `~/.termux/boot/iniciar-painel` e rodar `pkill -f painel.py`.
