#!/usr/bin/env bash
# Ejercicio 5 de la Practica 4: difusion de calor repartida con MPI.
#   1. Compila calor_sec.c y p4_ej5.c con -O2 -Wall -Wextra.
#   2. Prueba de halos: barra corta (241 puntos, 2000 pasos) para que el calor
#      cruce todos los cortes entre rangos. Con N = 4000000 y 200 pasos el calor
#      no pasa del punto 200 y los halos solo transportan ceros, asi que esa
#      configuracion por si sola no demuestra que el intercambio este bien.
#   3. Mide REPS rondas. En cada ronda: calor_sec SOLO (programa aparte) y
#      despues p4_ej5 con 1, 2, 4, 8 y 12 procesos. Cada ejecucion de p4_ej5
#      verifica ademas su resultado contra el secuencial (posiciones distintas).
#   4. Resume (minimo de cada configuracion, speedup frente a calor_sec) y
#      dibuja la grafica, si hay un Python con matplotlib.
#
# En PracticaT4/resultados/ejercicio5/ deja:
#   compilacion.txt       ordenes de compilacion y avisos (ninguno)
#   prueba_halos.txt      la salida de la prueba del paso 2
#   tiempos.csv           todas las ejecuciones, una por fila
#   resumen.csv           procesos, tiempo minimo, repeticiones y speedup
#   correccion.csv        posiciones distintas y suma con cada numero de procesos
#   grafica_speedup.png   speedup frente a calor_sec, con la diagonal ideal
#
# Uso, desde cualquier directorio y dentro de WSL:
#     bash PracticaT4/src/ejercicio5/ejecutar_ej5.sh        # 10 rondas
#     bash PracticaT4/src/ejercicio5/ejecutar_ej5.sh 20     # 20 rondas
# Si el Python de WSL no tiene matplotlib, la grafica se hace luego con:
#     python src/ejercicio5/grafica_ej5.py                  # desde PracticaT4
set -euo pipefail
cd "$(dirname "$0")/../.."                # carpeta PracticaT4

REPS=${1:-10}
PROCESOS="1 2 4 8 12"
CFLAGS="-O2 -Wall -Wextra"
R=resultados/ejercicio5
# WSL 2 no ensena a Open MPI los nucleos reales; sin esta opcion se limita a un
# hueco por "nucleo" y rechaza -np 12.
MPIRUN="mpirun --use-hwthread-cpus"

mkdir -p bin "$R"

echo "== 1. Compilacion"
: > "$R/compilacion.txt"
for orden in "gcc $CFLAGS -Iinclude -o bin/calor_sec src/ejercicio5/calor_sec.c" \
             "mpicc $CFLAGS -o bin/p4_ej5 src/ejercicio5/p4_ej5.c"; do
    echo "\$ $orden" | tee -a "$R/compilacion.txt"
    if ! AVISOS=$($orden 2>&1); then
        echo "$AVISOS"
        echo "ERROR: no compila" >&2
        exit 1
    fi
    if [ -n "$AVISOS" ]; then
        echo "$AVISOS" | tee -a "$R/compilacion.txt"
    else
        echo "(sin ningun aviso con -Wall -Wextra)" | tee -a "$R/compilacion.txt"
    fi
done
{
    echo
    gcc --version | head -1
    mpicc --showme:version 2>&1
    mpirun --version 2>&1 | head -1
} >> "$R/compilacion.txt"

echo "== 2. Prueba de halos: 241 puntos, 2000 pasos (el calor cruza todos los cortes)"
{
    echo "# barra de 241 puntos y 2000 pasos: el calor llega a todos los cortes"
    echo "# entre rangos, asi que un halo mal intercambiado se veria aqui."
    for p in 1 2 3 4 7 8 12; do
        $MPIRUN -np "$p" bin/p4_ej5 2000 241
    done
} | tee "$R/prueba_halos.txt"

echo "== 3. Tiempos: $REPS rondas; en cada una calor_sec solo y luego 1, 2, 4, 8 y 12 procesos"
CSV="$R/tiempos.csv"
echo "programa,procesos,repeticion,tiempo_s,posiciones_distintas,suma,suma_secuencial" > "$CSV"
for rep in $(seq 1 "$REPS"); do
    # calor_sec: "4000000 puntos, 200 pasos: 0.4431 s   suma = 7.65e+02   u[1] = ..."
    LINEA=$(bin/calor_sec)
    T=$(echo "$LINEA" | awk '{print $5}')
    SUMA=$(echo "$LINEA" | awk '{print $9}')
    echo "calor_sec,1,$rep,$T,,$SUMA,$SUMA" >> "$CSV"
    printf '  ronda %2d  calor_sec        %s s\n' "$rep" "$T"
    for p in $PROCESOS; do
        # " 4 procesos   paralelo  0.29 s   posiciones distintas 0   suma X   suma secuencial Y"
        LINEA=$($MPIRUN -np "$p" bin/p4_ej5 | tail -1)
        T=$(echo "$LINEA" | awk '{print $4}')
        DISTINTAS=$(echo "$LINEA" | awk '{print $8}')
        SUMA=$(echo "$LINEA" | awk '{print $10}')
        SUMA_SEC=$(echo "$LINEA" | awk '{print $13}')
        echo "p4_ej5,$p,$rep,$T,$DISTINTAS,$SUMA,$SUMA_SEC" >> "$CSV"
        printf '  ronda %2d  p4_ej5  P = %2d  %s s  distintas %s\n' "$rep" "$p" "$T" "$DISTINTAS"
    done
done

echo "== 4. Resumen y grafica"
PY=${PYTHON:-python3}
if "$PY" -c "import matplotlib" 2>/dev/null; then
    "$PY" src/ejercicio5/grafica_ej5.py --resultados "$R"
else
    echo "Este Python no tiene matplotlib: ejecuta grafica_ej5.py desde Windows."
fi
