#!/usr/bin/env bash
# Laboratorio 2 · Comprobaciones posteriores a la campaña. Dura menos de un minuto.
# Uso: bash Laboratorio2/scripts/ejecutar_comprobaciones.sh (tras compilar.sh)
#
#  1. El ritmo de expf. La prueba 'exp' de techo_cpu encadena cada llamada con
#     el resultado de la anterior y mide, sobre todo, su latencia; el modo 1
#     hace cuatro llamadas independientes por casilla. 'exp_indep' mide el
#     ritmo con llamadas independientes. Se mide seguido de la plantilla del
#     modo 1 en cache y de los puntos de la CPU en el modo 1, para que todo
#     comparta el mismo estado de la maquina.
#  2. OpenMP con 12 hilos frente al hibrido 1 x 12 en el modo 1, alternados:
#     el mismo bucle en los dos programas, para separar el efecto del programa
#     del estado de la maquina (frecuencia, limite de potencia, nucleos P y E).
set -euo pipefail
source "$(dirname "$0")/comun.sh"
D=$R/comprobaciones
mkdir -p $D
LOG=$D/salida_comprobaciones.txt
cabecera_log "COMPROBACIONES POSTERIORES A LA CAMPAÑA" "scripts/ejecutar_comprobaciones.sh"
nuevo_csv $D/expf.csv $D/puntos_modo1.csv $D/omp_hibrido.csv

seccion "1 · Ritmo de expf: encadenada (exp) frente a independiente (exp_indep), y la plantilla del modo 1 en cache"
ejecuta $D/expf.csv bin/techo_cpu exp hilos=1,12
ejecuta $D/expf.csv bin/techo_cpu exp_indep hilos=1,12
ejecuta $D/expf.csv bin/techo_cpu plantilla modo=1 hilos=1,12
apartado "Los puntos de la CPU en el modo 1 del roofline, justo despues"
ejecuta $D/puntos_modo1.csv bin/termo_seq 1024 50 1 reps=$REPS
ejecuta $D/puntos_modo1.csv bin/termo_omp 4096 20 1 12 reps=$REPS

seccion "2 · OpenMP 12 hilos frente a hibrido 1 x 12 (modo 1, N=2048, 50 iteraciones), alternados"
for k in 1 2 3; do
    ejecuta $D/omp_hibrido.csv bin/termo_omp 2048 50 1 12 reps=$REPS
    ejecuta $D/omp_hibrido.csv env OMP_NUM_THREADS=12 $MPIRUN -x OMP_NUM_THREADS -np 1 bin/termo_hibrido 2048 50 1 reps=$REPS
done

log ""
log "Fin de las comprobaciones: $(date '+%F %T')"
