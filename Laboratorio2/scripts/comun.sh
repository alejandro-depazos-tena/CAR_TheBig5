#!/usr/bin/env bash
# Laboratorio 2 · Funciones comunes de los guiones de medida (se cargan con
# 'source'). Cada guion define LOG (su registro de consola) antes de usarlas.
#
#   ejecuta DESTINO ORDEN...
#       Escribe la orden en el registro, la ejecuta y copia en el registro su
#       salida literal (stdout y stderr). Si DESTINO no es '-', las filas de
#       datos del CSV (las que no empiezan por '#') se AÑADEN a DESTINO; la
#       cabecera solo se escribe si DESTINO aun no existe. Si la orden falla,
#       el guion se detiene.

L2=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
cd "$L2"
R=resultados
PY=${PYTHON:-python3}
REPS=${REPS:-5}
# MPI: una ranura por CPU logica (12 en esta maquina) y sin fijar procesos a
# CPU, igual que los hilos de OpenMP (bajo WSL2 las CPU son virtuales).
MPIRUN=${MPIRUN:-"mpirun --use-hwthread-cpus --bind-to none"}

log() { printf '%s\n' "$*" | tee -a "$LOG"; }
seccion() {
    log ""
    log "########################################################################"
    log "# $*"
    log "########################################################################"
}
apartado() { log ""; log "=== $* ==="; }

ejecuta() {
    local destino=$1 sal rc t0
    shift
    sal=$(mktemp)
    log "\$ $*"
    t0=$SECONDS
    set +e
    "$@" > "$sal" 2>&1
    rc=$?
    set -e
    tee -a "$LOG" < "$sal"
    log "[codigo de salida: $rc · $((SECONDS - t0)) s]"
    if [ "$rc" -ne 0 ]; then
        log "ERROR: la orden anterior ha fallado; se detiene la ejecucion."
        rm -f "$sal"
        exit 1
    fi
    if [ "$destino" != "-" ]; then
        if [ ! -s "$destino" ]; then
            grep -v '^#' "$sal" | grep -v '^\[' | head -1 > "$destino"
        fi
        grep -v '^#' "$sal" | grep -v '^\[' | tail -n +2 >> "$destino"
    fi
    rm -f "$sal"
}

# nuevo_csv F...: vacia los CSV que el guion va a regenerar.
nuevo_csv() { for f in "$@"; do : > "$f"; done; }

cabecera_log() {
    : > "$LOG"
    log "LABORATORIO 2 · TermoHPC II — $1"
    log "Generado por $2 el $(date '+%F %T %z') (repeticiones por punto: $REPS)."
    log "Convenciones: '\$ orden' es la orden ejecutada desde Laboratorio2/; debajo"
    log "va su salida literal. Criterio de agregacion de los tiempos: MINIMO de las"
    log "repeticiones (se publican tambien la mediana y el maximo); cada programa"
    log "hace antes una ejecucion de calentamiento que se descarta y cada"
    log "repeticion parte de la condicion inicial."
}
