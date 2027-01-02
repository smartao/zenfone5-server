#!/data/data/com.termux/files/usr/bin/bash
# Atualizador do ZenFone: a cada 15 minutos olha a main do GitHub e, se um dos
# scripts mudou, testa, troca e reinicia. Se nao voltar, restaura o anterior.
#
# Uso: atualizar.sh         fica rodando
#      atualizar.sh agora   verifica uma vez e sai
#
# Pausar: criar ~/monitor/pausar-atualizacao (apagar para voltar).
# So atualiza painel.py, ar_lg.py e monitor.sh que ja estejam instalados.
# Ele nao atualiza a si mesmo, de proposito.

PASTA="$HOME/monitor"
BOOT="$HOME/.termux/boot"
REPO="smartao/zenfone5-server"
API="${ATUALIZAR_API:-https://api.github.com/repos/$REPO/commits/main}"
RAW="${ATUALIZAR_RAW:-https://raw.githubusercontent.com/$REPO}"
PAINEL="${ATUALIZAR_PAINEL:-http://127.0.0.1:8080/}"
INTERVALO=900
ARQUIVOS="painel.py ar_lg.py monitor.sh"
NOVO="$PASTA/novo"
ANTERIOR="$PASTA/anterior"
ultimo_erro=""

log() { echo "$(date '+%F %T') $*" | tee -a "$PASTA/atualizar.log"; }

# Registra uma falha de rede so quando ela muda, para o log nao crescer.
falha_rede() {
  [ "$1" = "$ultimo_erro" ] || log "$1; tento de novo depois"
  ultimo_erro="$1"
}

baixar() { curl -fsSL --max-time 60 "$@"; }

# Os programas reiniciados nao podem herdar as travas (descritores 7 e 8).
iniciar() {
  nohup bash "$BOOT/$1" >> "$PASTA/$2" 2>&1 7>&- 8>&- &
}

parar() {
  pkill -f "$1"
  for _ in $(seq 20); do
    pgrep -f "$1" > /dev/null || return 0
    sleep 1
  done
  pkill -9 -f "$1"
  sleep 1
}

painel_ok() {
  sleep 10
  for _ in $(seq 8); do
    pgrep -f monitor/painel.py > /dev/null &&
      curl -fs --max-time 20 -o /dev/null "$PAINEL" && return 0
    sleep 10
  done
  return 1
}

# O monitor faz uma leitura assim que inicia: espera a linha nova e completa.
monitor_ok() {
  local antes="$1" linha
  for _ in $(seq 12); do
    sleep 5
    linha=$(tail -n 1 "$PASTA/saude.csv" 2>/dev/null)
    [ "$linha" != "$antes" ] && break
  done
  sleep 5
  [ "$linha" != "$antes" ] &&
    [ "$(awk -F, '{print NF}' <<< "$linha")" = 6 ] &&
    pgrep -f monitor/monitor.sh > /dev/null
}

# Reinicia o que usa os arquivos da lista e confere se voltou.
reiniciar() {
  local ok=0 antes
  case " $1 " in
    *" painel.py "* | *" ar_lg.py "*)
      parar monitor/painel.py
      iniciar iniciar-painel painel.log
      painel_ok || { log "o painel nao voltou"; ok=1; } ;;
  esac
  case " $1 " in
    *" monitor.sh "*)
      parar monitor/monitor.sh
      antes=$(tail -n 1 "$PASTA/saude.csv" 2>/dev/null)
      iniciar iniciar-monitor eventos.log
      monitor_ok "$antes" || { log "o monitor nao voltou"; ok=1; } ;;
  esac
  return $ok
}

# Confere os arquivos baixados antes de trocar qualquer coisa.
testar() {
  local f
  for f in $1; do
    [ -s "$NOVO/$f" ] || return 1
    case "$f" in
      *.sh) bash -n "$NOVO/$f" || return 1 ;;
      *.py) python -c 'import sys; compile(open(sys.argv[1], "rb").read(), sys.argv[1], "exec")' \
              "$NOVO/$f" || return 1 ;;
    esac
  done
  case " $1 " in
    *" painel.py "* | *" ar_lg.py "*)
      [ ! -f "$NOVO/painel.py" ] ||
        (cd "$NOVO" && PYTHONDONTWRITEBYTECODE=1 timeout 120 python painel.py testar \
          > "$PASTA/atualizar-teste.log" 2>&1) || return 1 ;;
  esac
}

# Troca com mv, que e atomico: nunca fica um arquivo pela metade.
instalar() {
  local origem="$1" f
  for f in $2; do
    cp -p "$PASTA/$f" "$PASTA/$f.tmp" &&
      cat "$origem/$f" > "$PASTA/$f.tmp" &&
      mv "$PASTA/$f.tmp" "$PASTA/$f" || return 1
  done
}

verificar() {
  local sha f presentes="" mudou="" marca
  [ -e "$PASTA/pausar-atualizacao" ] && return 0

  sha=$(baixar -H "Accept: application/vnd.github.sha" "$API" 2>/dev/null)
  [[ "$sha" =~ ^[0-9a-f]{40}$ ]] || { falha_rede "nao consegui consultar o GitHub"; return 1; }
  [ "$sha" = "$(cat "$PASTA/versao" 2>/dev/null)" ] && { ultimo_erro=""; return 0; }

  rm -rf "$NOVO"
  mkdir -p "$NOVO"
  for f in $ARQUIVOS; do
    [ -f "$PASTA/$f" ] || continue
    baixar -o "$NOVO/$f" "$RAW/$sha/scripts/$f" 2>/dev/null ||
      { falha_rede "nao consegui baixar $f"; return 1; }
    presentes="$presentes $f"
    cmp -s "$NOVO/$f" "$PASTA/$f" || mudou="$mudou $f"
  done
  ultimo_erro=""
  mudou="${mudou# }"
  # Commit so de documentacao, por exemplo: nada a reiniciar.
  [ -n "$mudou" ] || { echo "$sha" > "$PASTA/versao"; return 0; }

  # Conteudo que ja falhou nao e tentado de novo.
  marca=$(cd "$NOVO" && sha256sum $presentes | sha256sum | cut -d' ' -f1)
  [ "$marca" = "$(cat "$PASTA/rejeitado" 2>/dev/null)" ] &&
    { echo "$sha" > "$PASTA/versao"; return 0; }

  case " $mudou " in
    *" painel.py "* | *" ar_lg.py "*)
      [ -f "$BOOT/iniciar-painel" ] || { falha_rede "falta $BOOT/iniciar-painel"; return 1; } ;;
  esac
  case " $mudou " in
    *" monitor.sh "*)
      [ -f "$BOOT/iniciar-monitor" ] || { falha_rede "falta $BOOT/iniciar-monitor"; return 1; } ;;
  esac

  log "versao ${sha:0:7}: mudou $mudou"
  if ! testar "$mudou"; then
    log "ERRO: a versao ${sha:0:7} nao passou no teste; nada foi trocado"
    echo "$marca" > "$PASTA/rejeitado"
    echo "$sha" > "$PASTA/versao"
    return 1
  fi

  rm -rf "$ANTERIOR"
  mkdir -p "$ANTERIOR"
  for f in $mudou; do
    cp -p "$PASTA/$f" "$ANTERIOR/$f" || { log "ERRO: sem copia de $f; nada foi trocado"; return 1; }
  done

  if instalar "$NOVO" "$mudou" && reiniciar "$mudou"; then
    log "atualizado para ${sha:0:7}"
    echo "$sha" > "$PASTA/versao"
    return 0
  fi

  log "ERRO: voltando para os arquivos anteriores"
  if instalar "$ANTERIOR" "$mudou" && reiniciar "$mudou"; then
    log "anteriores restaurados"
  else
    log "ERRO: a restauracao tambem falhou; conferir o celular"
  fi
  echo "$marca" > "$PASTA/rejeitado"
  echo "$sha" > "$PASTA/versao"
  return 1
}

# Uma verificacao por vez, mesmo com "agora" durante o laco.
uma_vez() {
  (
    flock -n 8 || { echo "Ja ha uma verificacao em andamento."; exit 1; }
    verificar
  ) 8> "$PASTA/atualizar.trava"
}

main() {
  mkdir -p "$PASTA"
  if [ "$1" = "agora" ]; then
    uma_vez
    local r=$?
    echo "versao instalada: $(cut -c1-7 "$PASTA/versao" 2>/dev/null)"
    return $r
  fi

  # Impede dois atualizadores ao mesmo tempo.
  exec 7> "$PASTA/atualizador.trava"
  flock -n 7 || { echo "O atualizador ja esta rodando."; return 1; }
  log "atualizador iniciado"
  while true; do
    # Sem subshell aqui, para lembrar o ultimo erro de rede.
    exec 8> "$PASTA/atualizar.trava"
    flock -n 8 && verificar
    exec 8>&-
    sleep "$INTERVALO" 7>&-
  done
}

main "$@"
