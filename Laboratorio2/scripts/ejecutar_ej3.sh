#!/usr/bin/env bash
# Ejercicio 3 · MPI: coste de la comunicacion con dos tamanos y solapamiento.
# Uso: bash Laboratorio2/scripts/ejecutar_ej3.sh. Dura unos 4 minutos.
set -euo pipefail
source "$(dirname "$0")/comun.sh"
D=$R/ejercicio3
mkdir -p $D
LOG=$D/salida_ej3.txt
cabecera_log "EJERCICIO 3" "scripts/ejecutar_ej3.sh"
nuevo_csv $D/pingpong.csv $D/comunicacion.csv

seccion "Ej3 · Coste de un mensaje aislado (ping-pong entre 2 procesos): alfa y beta del modelo"
ejecuta $D/pingpong.csv $MPIRUN -np 2 bin/pingpong

seccion "Ej3 [MED] El coste de hablar: fraccion de tiempo en el intercambio, N=2048, 300 iteraciones, modo 0"
for p in 1 2 4 8 12; do
    ejecuta $D/comunicacion.csv $MPIRUN -np $p bin/termo_mpi 2048 300 0 reps=$REPS
done
seccion "Ej3 [MED] El efecto del tamano: lo mismo con N=8192 (100 iteraciones), modo 0"
for p in 1 2 4 8 12; do
    ejecuta $D/comunicacion.csv $MPIRUN -np $p bin/termo_mpi 8192 100 0 reps=$REPS
done
seccion "Ej3 · Complemento: N=2048 en el modo 1 (50 iteraciones), con siete veces mas calculo por casilla"
for p in 1 2 4 8 12; do
    ejecuta $D/comunicacion.csv $MPIRUN -np $p bin/termo_mpi 2048 50 1 reps=$REPS
done

seccion "Ej3 · Reto: variante que solapa calculo y comunicacion (Irecv/Isend + filas interiores + Waitall)"
for p in 1 2 4 8 12; do
    ejecuta $D/comunicacion.csv $MPIRUN -np $p bin/termo_mpi 2048 300 0 reps=$REPS variante=solape
done
for p in 1 2 4 8 12; do
    ejecuta $D/comunicacion.csv $MPIRUN -np $p bin/termo_mpi 8192 100 0 reps=$REPS variante=solape
done
for p in 1 2 4 8 12; do
    ejecuta $D/comunicacion.csv $MPIRUN -np $p bin/termo_mpi 2048 50 1 reps=$REPS variante=solape
done

log ""
log "Fin del Ejercicio 3: $(date '+%F %T')"
