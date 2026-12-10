#!/usr/bin/env bash
# Reto · Version hibrida MPI + OpenMP (sale del mismo fuente que la de MPI).
# Uso: bash Laboratorio2/scripts/ejecutar_reto.sh. Dura unos 3 minutos.
set -euo pipefail
source "$(dirname "$0")/comun.sh"
D=$R/reto
mkdir -p $D
LOG=$D/salida_reto.txt
cabecera_log "RETO (hibrido MPI + OpenMP)" "scripts/ejecutar_reto.sh"
nuevo_csv $D/hibrido.csv $D/verificacion.csv
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT

seccion "Reto · Verificacion del hibrido (N=1024, 512 iteraciones, 4 procesos x 3 hilos)"
for m in 0 1; do
    ejecuta - bin/termo_seq 1024 512 $m reps=1 calentamiento=0 volcado=$T/ref_$m.bin
    ejecuta - env OMP_NUM_THREADS=3 $MPIRUN -x OMP_NUM_THREADS -np 4 bin/termo_hibrido 1024 512 $m reps=1 calentamiento=0 volcado=$T/hib_$m.bin
    ejecuta $D/verificacion.csv bin/verifica $T/ref_$m.bin $T/hib_$m.bin
done

for m in 0 1; do
    IT=$([ $m -eq 0 ] && echo 300 || echo 50)
    seccion "Reto [MED] Todos los repartos de 12 y de 8 trabajadores, N=2048, modo $m, $IT iteraciones"
    for total in 12 8; do
        for p in 1 2 3 4 6 8 12; do
            [ $((total % p)) -eq 0 ] || continue
            t=$((total / p))
            ejecuta $D/hibrido.csv env OMP_NUM_THREADS=$t $MPIRUN -x OMP_NUM_THREADS -np $p bin/termo_hibrido 2048 $IT $m reps=$REPS
        done
    done
done

log ""
log "Fin del reto: $(date '+%F %T')"
