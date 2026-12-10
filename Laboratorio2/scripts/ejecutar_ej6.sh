#!/usr/bin/env bash
# Ejercicio 6 · Roofline: los cuatro techos medidos y los puntos de cada modo.
# Uso: bash Laboratorio2/scripts/ejecutar_ej6.sh. Dura unos 4 minutos.
set -euo pipefail
source "$(dirname "$0")/comun.sh"
D=$R/ejercicio6
mkdir -p $D
LOG=$D/salida_ej6.txt
cabecera_log "EJERCICIO 6" "scripts/ejecutar_ej6.sh"
nuevo_csv $D/techos_cpu.csv $D/stream_cpu.csv $D/techos_gpu.csv $D/puntos.csv

seccion "Ej6 [MED] Techo de calculo del procesador (FMA AVX2 sobre registros) y referencias escalares"
ejecuta $D/techos_cpu.csv bin/techo_cpu calculo hilos=1,2,4,6,8,10,12
ejecuta $D/techos_cpu.csv bin/techo_cpu escalar hilos=1,2,4,6,8,10,12
ejecuta $D/techos_cpu.csv bin/techo_cpu exp hilos=1,2,4,6,8,10,12
apartado "La plantilla de cada modo con los datos en cache (calculo sin memoria principal)"
ejecuta $D/techos_cpu.csv bin/techo_cpu plantilla modo=0 hilos=1,2,4,6,8,10,12
ejecuta $D/techos_cpu.csv bin/techo_cpu plantilla modo=1 hilos=1,2,4,6,8,10,12

seccion "Ej6 [MED] Techo de ancho de banda del procesador"
apartado "Con el propio programa y la malla mas grande (N=8192, modo 0, 200 iteraciones)"
ejecuta $D/puntos.csv bin/termo_seq 8192 200 0 reps=$REPS
for h in 2 4 6 8 10 12; do
    ejecuta $D/puntos.csv bin/termo_omp 8192 200 0 $h reps=$REPS
done
apartado "Contraste: STREAM en float (copia y triada, 256 MiB por vector)"
ejecuta $D/stream_cpu.csv bin/techo_cpu ancho hilos=1,2,4,6,8,10,12

seccion "Ej6 [MED] Techos de la GPU: ancho de banda (copia) y calculo (FMA sobre registros)"
ejecuta $D/techos_gpu.csv bin/techos_gpu ancho
ejecuta $D/techos_gpu.csv bin/techos_gpu calculo
ejecuta $D/techos_gpu.csv bin/techos_gpu exp
apartado "Con el propio programa y la malla mas grande (N=8192, modo 0, 200 iteraciones)"
ejecuta $D/puntos.csv bin/termo_cuda 8192 200 0 reps=$REPS

seccion "Ej6 [MED] Los puntos del diagrama: cada modo en cada plataforma, N=4096"
log "CPU: OpenMP con 8 y 12 hilos (se dibuja el mejor). GPU: bloque 32x8."
ejecuta $D/puntos.csv bin/termo_omp 4096 200 0 8 reps=$REPS
ejecuta $D/puntos.csv bin/termo_omp 4096 200 0 12 reps=$REPS
ejecuta $D/puntos.csv bin/termo_omp 4096 20 1 8 reps=$REPS
ejecuta $D/puntos.csv bin/termo_omp 4096 20 1 12 reps=$REPS
ejecuta $D/puntos.csv bin/termo_cuda 4096 200 0 reps=$REPS
ejecuta $D/puntos.csv bin/termo_cuda 4096 200 1 reps=$REPS exp=rapida
ejecuta $D/puntos.csv bin/termo_cuda 4096 200 1 reps=$REPS exp=precisa
apartado "Un solo nucleo, float y double (el cambio de precision visto en el diagrama)"
ejecuta $D/puntos.csv bin/termo_seq 4096 200 0 reps=$REPS
ejecuta $D/puntos.csv bin/termo_seq_double 4096 200 0 reps=$REPS
ejecuta $D/puntos.csv bin/termo_seq 1024 50 1 reps=$REPS
ejecuta $D/puntos.csv bin/termo_seq_double 1024 50 1 reps=$REPS

log ""
log "Fin del Ejercicio 6: $(date '+%F %T')"
