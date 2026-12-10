#!/usr/bin/env bash
# Ejercicio 2 · Verificacion numerica de las tres versiones contra la referencia.
# Uso: bash Laboratorio2/scripts/ejecutar_ej2.sh. Dura unos 3 minutos.
# Los volcados del campo (4 MB cada uno) van a un directorio temporal que se
# borra al terminar; en resultados/ quedan las firmas y los veredictos.
set -euo pipefail
source "$(dirname "$0")/comun.sh"
D=$R/ejercicio2
mkdir -p $D
LOG=$D/salida_ej2.txt
cabecera_log "EJERCICIO 2" "scripts/ejecutar_ej2.sh"
nuevo_csv $D/firmas.csv $D/verificacion.csv $D/mala_comparacion.csv \
          $D/reparto_no_divide.csv $D/repetibilidad.csv
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT

N=1024; IT=512
log "Tolerancias declaradas ANTES de medir (derivacion en la memoria, apartado V.C):"
log "  campo: Delta = max|u - u_ref| <= 1e-3 grados;  firma: error relativo <= 1e-5"

for m in 0 1; do
    seccion "Ej2 [MED] Tabla de firmas, N=$N, $IT iteraciones, modo $m"
    ejecuta $D/firmas.csv bin/termo_seq $N $IT $m reps=1 calentamiento=0 volcado=$T/ref_$m.bin
    for h in 1 4 8; do
        ejecuta $D/firmas.csv bin/termo_omp $N $IT $m $h reps=1 calentamiento=0 volcado=$T/omp${h}_$m.bin
        ejecuta $D/verificacion.csv bin/verifica $T/ref_$m.bin $T/omp${h}_$m.bin
    done
    for p in 1 4 8; do
        ejecuta $D/firmas.csv $MPIRUN -np $p bin/termo_mpi $N $IT $m reps=1 calentamiento=0 volcado=$T/mpi${p}_$m.bin
        ejecuta $D/verificacion.csv bin/verifica $T/ref_$m.bin $T/mpi${p}_$m.bin
    done
    ejecuta $D/firmas.csv $MPIRUN -np 8 bin/termo_mpi $N $IT $m reps=1 calentamiento=0 variante=solape volcado=$T/mpis8_$m.bin
    ejecuta $D/verificacion.csv bin/verifica $T/ref_$m.bin $T/mpis8_$m.bin
    ejecuta $D/firmas.csv bin/termo_cuda $N $IT $m reps=1 volcado=$T/cuda_$m.bin
    ejecuta $D/verificacion.csv bin/verifica $T/ref_$m.bin $T/cuda_$m.bin
    if [ $m -eq 1 ]; then
        ejecuta $D/firmas.csv bin/termo_cuda $N $IT $m reps=1 exp=precisa volcado=$T/cudap_$m.bin
        ejecuta $D/verificacion.csv bin/verifica $T/ref_$m.bin $T/cudap_$m.bin
    fi

    seccion "Ej2 [MED] La comparacion mal hecha, a proposito (modo $m): float contra una referencia en double"
    ejecuta $D/firmas.csv bin/termo_seq_double $N $IT $m reps=1 calentamiento=0 volcado=$T/dbl_$m.bin
    log "Con la tolerancia del Laboratorio 1 (1e-9 sobre el campo y sobre la firma):"
    ejecuta $D/mala_comparacion.csv bin/verifica $T/dbl_$m.bin $T/ref_$m.bin tol_campo=1e-9 tol_rel=1e-9
    log "Con la tolerancia de este laboratorio (1e-3 y 1e-5):"
    ejecuta $D/mala_comparacion.csv bin/verifica $T/dbl_$m.bin $T/ref_$m.bin
done

apartado "Figura del campo final y de las diferencias de la GPU en el modo 1"
ejecuta - "$PY" src/graficas_lab2.py campo $T/ref_0.bin $T/ref_1.bin $T/cuda_1.bin $T/cudap_1.bin

seccion "Ej2 [MED] El reparto que no divide: N=1000 con 7 procesos y N=1001 con 6"
for caso in "1000 7" "1001 6"; do
    set -- $caso
    for m in 0 1; do
        ejecuta $D/reparto_no_divide.csv bin/termo_seq $1 $IT $m reps=1 calentamiento=0 volcado=$T/r_$1_$m.bin
        for var in bloqueante solape; do
            ejecuta $D/reparto_no_divide.csv $MPIRUN -np $2 bin/termo_mpi $1 $IT $m reps=1 calentamiento=0 variante=$var volcado=$T/rm_$1_$m.bin
            ejecuta $D/verificacion.csv bin/verifica $T/r_$1_$m.bin $T/rm_$1_$m.bin
        done
        ejecuta $D/reparto_no_divide.csv bin/termo_omp $1 $IT $m $2 reps=1 calentamiento=0 volcado=$T/ro_$1_$m.bin
        ejecuta $D/verificacion.csv bin/verifica $T/r_$1_$m.bin $T/ro_$1_$m.bin
    done
done

seccion "Ej2 [MED] La misma ejecucion cinco veces (N=$N, $IT iteraciones, modo 1)"
for k in 1 2 3 4 5; do
    ejecuta $D/repetibilidad.csv bin/termo_seq $N $IT 1 reps=1 calentamiento=0
    ejecuta $D/repetibilidad.csv bin/termo_omp $N $IT 1 8 reps=1 calentamiento=0
    ejecuta $D/repetibilidad.csv $MPIRUN -np 8 bin/termo_mpi $N $IT 1 reps=1 calentamiento=0
    ejecuta $D/repetibilidad.csv bin/termo_cuda $N $IT 1 reps=1
done

log ""
log "Fin del Ejercicio 2: $(date '+%F %T')"
