#!/data/data/com.termux/files/usr/bin/bash
# Monitor de saude do ZenFone: uma leitura a cada 5 minutos.
# Uso: monitor.sh            fica rodando
#      monitor.sh uma-vez    faz uma leitura e sai
# No celular, o atualizar.sh traz as mudancas da main sozinho.

PASTA="$HOME/monitor"
CSV="$PASTA/saude.csv"
INTERVALO=300
mkdir -p "$PASTA"

ler() {
  local json carga temp estado mem disco
  json=$(timeout 30 termux-battery-status 2>/dev/null 9>&-)
  carga=$(sed -n 's/.*"percentage": *\([0-9]*\).*/\1/p' <<< "$json")
  temp=$(sed -n 's/.*"temperature": *\([0-9.-]*\).*/\1/p' <<< "$json")
  estado=$(sed -n 's/.*"status": *"\([A-Z_]*\)".*/\1/p' <<< "$json")
  # Memoria disponivel: livre + cache de arquivos + slab recuperavel (o
  # Android libera o cache quando precisa; o kernel 3.10 nao tem MemAvailable).
  mem=$(awk '/^(MemFree|Active\(file\)|Inactive\(file\)|SReclaimable):/ {kb += $2}
             END {print int(kb / 1024)}' /proc/meminfo)
  disco=$(df -Pk "$HOME" | awk 'NR==2 {print int($4/1024)}')
  # Sem resposta do Termux:API, a falha fica registrada na linha.
  [ -n "$estado" ] || estado="SEM_RESPOSTA"
  [ -s "$CSV" ] || echo "data,bateria,temperatura,estado,memoria_mb,espaco_mb" > "$CSV"
  echo "$(date '+%F %T'),$carga,$temp,$estado,$mem,$disco" >> "$CSV"
}

if [ "$1" = "uma-vez" ]; then
  ler
  tail -n 1 "$CSV"
  exit
fi

# Impede duas copias ao mesmo tempo.
exec 9> "$PASTA/trava"
flock -n 9 || { echo "O monitor ja esta rodando."; exit 1; }

echo "$(date '+%F %T') monitor iniciado" >> "$PASTA/eventos.log"
while true; do
  ler
  sleep "$INTERVALO" 9>&-
done
