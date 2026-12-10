#!/usr/bin/env bash
# Ejercicio 4 · CUDA: fases por tamano, geometria del bloque, coste de lanzar.
# Uso: bash Laboratorio2/scripts/ejecutar_ej4.sh. Dura unos 2 minutos.
set -euo pipefail
source "$(dirname "$0")/comun.sh"
D=$R/ejercicio4
mkdir -p $D
LOG=$D/salida_ej4.txt
cabecera_log "EJERCICIO 4" "scripts/ejecutar_ej4.sh"
nuevo_csv $D/fases.csv $D/bloques.csv $D/gpu_lanzamiento_bus.csv

seccion "Ej4 · Dispositivo"
ejecuta - nvidia-smi --query-gpu=name,driver_version,compute_cap,memory.total,clocks.max.sm,clocks.max.mem,power.limit --format=csv

seccion "Ej4 [MED] El coste de lanzar un kernel y el del bus (kernel vacio y copias de 256 MiB)"
ejecuta $D/gpu_lanzamiento_bus.csv bin/techos_gpu lanzamiento
ejecuta $D/gpu_lanzamiento_bus.csv bin/techos_gpu pcie

seccion "Ej4 [MED] Las tres fases por separado: N de 32 a 8192, bloque 32x8, memoria paginable"
log "Modo 0 con 200 iteraciones y modo 1 con 50 (los mismos de los tiempos de partida del Ej. 1)."
log "En el modo 1, las dos exponenciales: la rapida (__expf) y la precisa (expf, sin FMA)."
for N in 32 64 128 256 512 1024 2048 4096 8192; do
    ejecuta $D/fases.csv bin/termo_cuda $N 200 0 reps=$REPS
    ejecuta $D/fases.csv bin/termo_cuda $N 50 1 reps=$REPS exp=rapida
    ejecuta $D/fases.csv bin/termo_cuda $N 50 1 reps=$REPS exp=precisa
done
apartado "Complemento: la misma medida con memoria del anfitrion fijada (cudaMallocHost), modo 0"
for N in 1024 4096 8192; do
    ejecuta $D/fases.csv bin/termo_cuda $N 200 0 reps=$REPS mem=fijada
done

seccion "Ej4 [MED] La geometria del bloque: N=4096, 200 iteraciones, modo 0"
log "Primero 256 hebras por bloque repartidas de todas las formas (solo cambia el ancho);"
log "despues ancho 32 con alturas distintas, y dos bloques mas pequenos."
for g in 256x1 128x2 64x4 32x8 16x16 8x32 4x64 2x128 1x256 32x4 32x16 32x32 16x8 8x8; do
    ejecuta $D/bloques.csv bin/termo_cuda 4096 200 0 reps=$REPS bx=${g%x*} by=${g#*x}
done
apartado "Las mismas geometrias de 256 hebras en el modo 1 (exponencial rapida, 50 iteraciones)"
for g in 256x1 64x4 32x8 16x16 8x32 1x256; do
    ejecuta $D/bloques.csv bin/termo_cuda 4096 50 1 reps=$REPS bx=${g%x*} by=${g#*x}
done

log ""
log "Fin del Ejercicio 4: $(date '+%F %T')"
