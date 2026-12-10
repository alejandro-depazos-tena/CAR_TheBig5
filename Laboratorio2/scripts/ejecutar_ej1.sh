#!/usr/bin/env bash
# Ejercicio 1 · Referencia secuencial, cambio de precision y tiempos de partida.
# Uso: bash Laboratorio2/scripts/ejecutar_ej1.sh   (REPS=5 por defecto)
# Necesita los binarios de scripts/compilar.sh. Dura unos 7 minutos.
set -euo pipefail
source "$(dirname "$0")/comun.sh"
D=$R/ejercicio1
mkdir -p $D
LOG=$D/salida_ej1.txt
cabecera_log "EJERCICIO 1" "scripts/ejecutar_ej1.sh"
nuevo_csv $D/precision.csv $D/partida.csv $D/omp_un_hilo.csv

seccion "Ej1 [MED] El caso trivial: malla 8x8, una iteracion (y dos, para ver el intercambio de mallas)"
ejecuta - bin/termo_seq 8 1 0 reps=1 calentamiento=0 imprime
ejecuta - bin/termo_seq 8 1 1 reps=1 calentamiento=0 imprime
ejecuta - bin/termo_seq 8 2 0 reps=1 calentamiento=0 imprime

seccion "Ej1 [MED] Lo que se gana con el cambio de precision: float frente a double, 300 pasos, modo 0"
log "(N=1024 no lo pide el enunciado: es el caso en que las dos mallas en float caben en la L3 y en double no)"
for N in 1024 2048 4096 8192; do
    ejecuta $D/precision.csv bin/termo_seq $N 300 0 reps=$REPS
    ejecuta $D/precision.csv bin/termo_seq_double $N 300 0 reps=$REPS
done
apartado "Complemento: el mismo cambio en el modo 1 (N=1024, 50 iteraciones), donde manda la exponencial"
ejecuta $D/precision.csv bin/termo_seq 1024 50 1 reps=$REPS
ejecuta $D/precision.csv bin/termo_seq_double 1024 50 1 reps=$REPS

seccion "Ej1 [MED] Los tiempos de partida (float): modo 0 con 200 iteraciones y modo 1 con N=1024 y 50"
for N in 1024 2048 4096 8192; do
    ejecuta $D/partida.csv bin/termo_seq $N 200 0 reps=$REPS
done
ejecuta $D/partida.csv bin/termo_seq 1024 50 1 reps=$REPS

seccion "Ej1 [RAZ] Referencia secuencial frente a OpenMP con un hilo (mismas condiciones)"
ejecuta $D/omp_un_hilo.csv bin/termo_seq 2048 300 0 reps=$REPS
ejecuta $D/omp_un_hilo.csv bin/termo_omp 2048 300 0 1 reps=$REPS
ejecuta $D/omp_un_hilo.csv bin/termo_seq 1024 50 1 reps=$REPS
ejecuta $D/omp_un_hilo.csv bin/termo_omp 1024 50 1 1 reps=$REPS

log ""
log "Fin del Ejercicio 1: $(date '+%F %T')"
