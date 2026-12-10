#!/usr/bin/env bash
# Ejercicio 7 · Barrido comun: las cuatro versiones en los mismos tamanos.
# Uso: bash Laboratorio2/scripts/ejecutar_ej7.sh. Dura unos 12 minutos.
# La GPU de este barrido (con sus transferencias) se mide en el Ejercicio 4
# (resultados/ejercicio4/fases.csv), con los mismos N e iteraciones.
set -euo pipefail
source "$(dirname "$0")/comun.sh"
D=$R/ejercicio7
mkdir -p $D
LOG=$D/salida_ej7.txt
REPS=${REPS_EJ7:-3}
cabecera_log "EJERCICIO 7" "scripts/ejecutar_ej7.sh"
nuevo_csv $D/barrido.csv

log "Modo 0: 200 iteraciones; modo 1: 50 iteraciones. OpenMP y MPI con 8 y con 12"
log "trabajadores (en la grafica se usa la configuracion que el Ejercicio 5 da como mejor)."
for m in 0 1; do
    IT=$([ $m -eq 0 ] && echo 200 || echo 50)
    for N in 32 64 128 256 512 1024 2048 4096 8192; do
        seccion "Ej7 [MED] Modo $m, N=$N, $IT iteraciones"
        ejecuta $D/barrido.csv bin/termo_seq $N $IT $m reps=$REPS
        for h in 8 12; do
            ejecuta $D/barrido.csv bin/termo_omp $N $IT $m $h reps=$REPS
        done
        for p in 8 12; do
            ejecuta $D/barrido.csv $MPIRUN -np $p bin/termo_mpi $N $IT $m reps=$REPS
        done
    done
done

log ""
log "Fin del Ejercicio 7: $(date '+%F %T')"
