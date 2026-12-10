#!/usr/bin/env bash
# Ejercicio 5 · Escalabilidad fuerte y debil, y techo real de la maquina.
# Uso: bash Laboratorio2/scripts/ejecutar_ej5.sh. Dura unos 10 minutos.
set -euo pipefail
source "$(dirname "$0")/comun.sh"
D=$R/ejercicio5
mkdir -p $D
LOG=$D/salida_ej5.txt
cabecera_log "EJERCICIO 5" "scripts/ejecutar_ej5.sh"
nuevo_csv $D/techo_calculo.csv $D/fuerte.csv $D/debil.csv

HILOS="1 2 3 4 6 8 10 12 16 20 24"
PROCS="1 2 3 4 6 8 10 12"

seccion "Ej5 [MED] El techo real: FMA sobre registros, sin memoria ni sincronizacion, de 1 a 24 hilos"
ejecuta $D/techo_calculo.csv bin/techo_cpu calculo hilos=1,2,3,4,6,8,10,12,16,20,24

seccion "Ej5 [MED] Escalabilidad fuerte, N=2048. Modo 0: 300 iteraciones; modo 1: 50 iteraciones"
log "Base del speedup: la referencia secuencial, medida en esta misma sesion."
for m in 0 1; do
    IT=$([ $m -eq 0 ] && echo 300 || echo 50)
    apartado "Modo $m: referencia secuencial"
    ejecuta $D/fuerte.csv bin/termo_seq 2048 $IT $m reps=$REPS
    apartado "Modo $m: OpenMP de 1 a 24 hilos"
    for h in $HILOS; do
        ejecuta $D/fuerte.csv bin/termo_omp 2048 $IT $m $h reps=$REPS
    done
    apartado "Modo $m: MPI de 1 a 12 procesos"
    for p in $PROCS; do
        ejecuta $D/fuerte.csv $MPIRUN -np $p bin/termo_mpi 2048 $IT $m reps=$REPS
    done
done

seccion "Ej5 [MED] Escalabilidad debil: N(p) = round(N1 * sqrt(p)), asi N(p)^2/p = N1^2 casillas por trabajador"
log "Dos series en el modo 0 (200 iteraciones): N1=1024 (dos mallas float de 8 MB: caben en la L3"
log "de 12 MB con un trabajador) y N1=2048 (32 MB: fuera de la cache desde el principio)."
log "Modo 1: N1=1024 y 20 iteraciones. En cada N se mide tambien el secuencial (3 repeticiones)"
log "para separar el efecto del cambio de regimen de memoria del efecto del reparto."
for serie in "0 1024 200" "0 2048 200" "1 1024 20"; do
    set -- $serie
    m=$1; N1=$2; IT=$3
    for p in 1 2 4 8 12; do
        N=$("$PY" -c "import math; print(round($N1 * math.sqrt($p)))")
        apartado "Modo $m, N1=$N1, p=$p -> N=$N"
        ejecuta $D/debil.csv bin/termo_seq $N $IT $m reps=3
        ejecuta $D/debil.csv bin/termo_omp $N $IT $m $p reps=$REPS
        ejecuta $D/debil.csv $MPIRUN -np $p bin/termo_mpi $N $IT $m reps=$REPS
    done
done

log ""
log "Fin del Ejercicio 5: $(date '+%F %T')"
