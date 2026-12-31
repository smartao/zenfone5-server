# Painel de saúde e monitor de hosts (30/12/2026)

**Resultado: o [painel.py](../../scripts/painel.py) abre pela rede de casa e voltou sozinho depois de um reinício (só um testado).**

![Exemplo do painel com dados fictícios](../img/painel-exemplo.png)

*Exemplo com **dados fictícios**, gerado pelo `painel.py` atual e visto na tela larga. No celular, os blocos ficam em uma coluna.*

## Como funciona

```mermaid
flowchart TD
    subgraph casa["Rede de casa"]
        hosts["Hosts<br>(ping ou HTTP)"]
        subgraph zen["ZenFone 5"]
            monitor["monitor.sh"] -->|"saude.csv"| painel["painel.py"]
        end
        painel -->|"verifica"| hosts
        navegador["Navegador"] -->|"porta 8080"| painel
    end
    subgraph cf["Cloudflare"]
        worker["Worker"] -->|"grava"| d1[("Banco D1")]
    end
    painel -->|"resumo por HTTPS a cada 60 s"| worker
    voce["Você"] -->|"pergunta"| duet["Claude Duet"]
    duet -->|"consulta pelo conector,<br>somente leitura"| d1
```

## O que ele faz

Uma página na porta 8080 do celular com:

- a saúde do aparelho (bateria, temperatura, memória, carga da CPU e espaço), com gráficos de 24 h a partir do [monitor](etapa-4-monitor.md);
- o estado de cada host de `~/monitor/hosts.txt`, por ping ou HTTP 200 ([exemplo](../../scripts/hosts.exemplo.txt));
- as quedas e voltas, gravadas em `~/monitor/hosts-eventos.csv`.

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

Depois, no mesmo dia, entrou um gráfico de latência do ping das últimas 24 h (um por host, na mesma escala). Os pontos eram médias de 5 min; na versão atual do código, são de 1 min. O valor em ms passou a ser o tempo medido pelo próprio `ping`.

## Estado de casa no Claude Duet (opcional)

Concluído em 30/12. A cada 60 s, o painel envia por HTTPS um resumo para um Worker da Cloudflare, que guarda em um banco D1. O Claude Duet consulta o D1 pelo conector da Cloudflare, que voltou a ficar **somente leitura**.

- **Vai no resumo:** nomes e situação dos hosts, bateria, temperatura, memória e quedas recentes. **Não vão endereços.**
- **Configuração no celular:** `~/monitor/nuvem-url` e `~/monitor/chave-nuvem`. A chave é secreta e nenhum dos dois vai para o repositório.
- **Sem sinal:** mais de 3 minutos sem envio conta como "sem sinal". Pode ser internet, luz ou o celular travado.
- **Como voltar:** apagar `nuvem-url` e reiniciar o painel.

O código do Worker não está neste repositório.

## Temperatura dos cômodos (opcional)

Adicionado em 31/12. O ZenFone não tem sensor de temperatura ambiente, mas os ar-condicionados LG com o app ThinQ informam a do cômodo, inclusive desligados.

- O [ar_lg.py](../../scripts/ar_lg.py) lê pela API oficial ThinQ Connect, só com pedidos de leitura.
- A chave é criada em `connect-pat.lgthinq.com`, só com *Device List Retrieval* e *Device Status Inquiry*. No site, escolher o país certo (abriu em "Korea" aqui, e o login falhou).
- A chave fica em `~/monitor/chave-lg` e o histórico em `~/monitor/comodos.csv`. Nenhum dos dois vai para o repositório nem para a nuvem.
- O painel consulta a cada 5 min e mostra um gráfico de 24 h por cômodo. Um ar que nunca deu leitura (desativado, por exemplo) não aparece; um que parar de responder fica com a última leitura e a hora dela.
- **Como voltar:** apagar `chave-lg`, reiniciar o painel e apagar o token no site da LG.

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
