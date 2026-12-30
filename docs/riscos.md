# Riscos

## Aparelho

- Gravar `dnx` ou `ifwi` errados, ou perder a conexão USB nessa hora, pode inutilizar o celular.
- Travamentos depois do desbloqueio são relatados por vários donos, inclusive de T00J. A correção conhecida (`intel_idle.max_cstate`) não está na linha de comando do kernel da ROM.
- O processo apaga todos os dados.

## Nunca fazer

- `fastboot oem partition` e `fastboot oem retrieve_partitions`: segundo uma análise técnica, podem estragar a área de inicialização.
- Apagar ou gravar `factory`, `reserved`, `APD` e `ADF`.
- Gravar o `boot.img` da ROM solto, fora do zip completo.
- Usar **FACTORY RESET** no menu do droidboot.
- Rodar o script do sigo inteiro.
- Repetir uma gravação que falhou sem entender a causa.

"OKAY" no fastboot não prova que gravou: conferir depois de reiniciar.

## Depois de instalado

- O [painel](diario/painel.md) não tem senha: quem estiver na rede de casa consegue abrir. Não abrir a porta no roteador.
- O envio opcional para a nuvem leva os nomes e a situação dos hosts para fora de casa. A chave em `~/monitor/chave-nuvem` não deve ser publicada.
- **Não cadastrar PIN, padrão nem senha nesta ROM:** um padrão recusado na configuração inicial muito provavelmente causou um [loop no reinício](diario/etapa-2-loop.md). Sem bloqueio de tela, quem pegar o aparelho tem acesso a ele.
- A ROM é de um desenvolvedor independente e usa kernel antigo (3.10). Usar só na rede de casa, sem contas principais e sem abrir portas no roteador.
- A bateria tem cerca de 12 anos: local ventilado, e verificar se estufou. O [teto de carga](diario/limite-de-carga.md) reduz a tensão máxima, mas não elimina o risco de uma bateria antiga na tomada, e se perde ao reinstalar a ROM.
