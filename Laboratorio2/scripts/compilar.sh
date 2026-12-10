#!/usr/bin/env bash
# Laboratorio 2 · Compila TODAS las versiones con las mismas opciones de
# optimizacion y deja las ordenes exactas en resultados/compilacion.txt.
# Uso (desde cualquier directorio): bash Laboratorio2/scripts/compilar.sh
set -euo pipefail
cd "$(dirname "$0")/.."

NVCC=${NVCC:-/usr/local/cuda/bin/nvcc}
# Las del enunciado (-O3 -march=native) mas: -std=c11 y -ffp-contract=off
# (ningun producto+suma se funde en FMA: el redondeo es el del codigo fuente,
# el mismo en las cuatro versiones) y los avisos -Wall -Wextra.
CFLAGS="-O3 -march=native -std=c11 -ffp-contract=off -Wall -Wextra -Iinclude"
NVFLAGS="-O3 -arch=sm_86 -Iinclude -Xcompiler -O3,-march=native"
COMUN=src/comun/termo.c
R=resultados
mkdir -p bin $R
: > $R/compilacion.txt

avisos=0
c() {   # c ORDEN...: la escribe, la ejecuta y guarda los avisos
    echo "\$ $*" | tee -a $R/compilacion.txt
    local salida
    if ! salida=$("$@" 2>&1); then
        echo "$salida" | tee -a $R/compilacion.txt
        echo "ERROR de compilacion" | tee -a $R/compilacion.txt
        exit 1
    fi
    if [ -n "$salida" ]; then echo "$salida" | tee -a $R/compilacion.txt; avisos=1; fi
}

c gcc $CFLAGS src/ejercicio1/termo_seq.c $COMUN -o bin/termo_seq -lm
c gcc $CFLAGS -DUSA_DOUBLE src/ejercicio1/termo_seq.c $COMUN -o bin/termo_seq_double -lm
c gcc $CFLAGS src/ejercicio1/verifica.c -o bin/verifica -lm
c gcc $CFLAGS -fopenmp src/ejercicio2/termo_omp.c $COMUN -o bin/termo_omp -lm
c mpicc $CFLAGS src/ejercicio3/termo_mpi.c $COMUN -o bin/termo_mpi -lm
c mpicc $CFLAGS -fopenmp src/ejercicio3/termo_mpi.c $COMUN -o bin/termo_hibrido -lm
c mpicc $CFLAGS src/ejercicio3/pingpong.c -o bin/pingpong
c gcc $CFLAGS -c $COMUN -o bin/termo_host.o
c "$NVCC" $NVFLAGS src/ejercicio4/termo_cuda.cu bin/termo_host.o -o bin/termo_cuda -lm
c gcc $CFLAGS -fopenmp src/ejercicio5/techo_cpu.c $COMUN -o bin/techo_cpu -lm
c "$NVCC" $NVFLAGS src/ejercicio6/techos_gpu.cu -o bin/techos_gpu

{
    echo
    echo "# Versiones de las herramientas"
    gcc --version | head -1
    mpicc --showme:version 2>/dev/null || mpirun --version | head -1
    echo "mpicc envuelve: $(mpicc --showme 2>/dev/null | cut -d' ' -f1)"
    "$NVCC" --version | tail -2
    if [ "$avisos" -eq 0 ]; then
        echo "RESULTADO: todo compila sin errores y sin avisos con -Wall -Wextra."
    else
        echo "RESULTADO: hay avisos de compilacion (ver arriba)."
    fi
} | tee -a $R/compilacion.txt
