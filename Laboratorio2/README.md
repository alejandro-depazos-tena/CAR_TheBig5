# Laboratorio 2 · TermoHPC II — Proyecto final: de MPI a la GPU

La misma simulación térmica del Laboratorio 1 (Jacobi de 5 puntos sobre una malla
N × N, en `float`) con cuatro versiones: secuencial, OpenMP, MPI y CUDA, más la
híbrida MPI + OpenMP del reto. Todas comparten la cabecera `include/termo.h` y la
fila de cálculo de `src/comun/termo.c`, y todas se verifican contra la secuencial.

```text
Laboratorio2/
├── include/termo.h                # Tipo real (float / -DUSA_DOUBLE), firma, CSV y opciones comunes
├── src/
│   ├── comun/termo.c              # heat_fila (modos 0 y 1), firma, volcado y lectura de opciones
│   ├── ejercicio1/termo_seq.c     # Referencia secuencial (float y double)
│   ├── ejercicio1/verifica.c      # Comparador: Δ máximo, casillas distintas y firmas, con veredicto
│   ├── ejercicio2/termo_omp.c     # Versión OpenMP del Lab 1, revisada para float
│   ├── ejercicio3/termo_mpi.c     # MPI 1D con halos (Sendrecv o solape) e híbrida con -fopenmp
│   ├── ejercicio3/pingpong.c      # Latencia y ancho de banda entre dos procesos
│   ├── ejercicio4/termo_cuda.cu   # CUDA: kernel por casilla, tres fases con eventos, dos exp
│   ├── ejercicio5/techo_cpu.c     # Techos de la CPU: FMA AVX2, escalar, expf (encadenada e
│   │                              #   independiente), plantilla, STREAM
│   ├── ejercicio6/techos_gpu.cu   # Techos de la GPU: lanzamiento, copia, FMA, exp y bus PCIe
│   ├── analisis_lab2.py           # Magnitudes derivadas de los CSV (biblioteca estándar)
│   ├── graficas_lab2.py           # Todas las gráficas (matplotlib)
│   ├── tablas_lab2.py             # Tablas en Markdown -> docs/tablas_lab2.md
│   └── memoria/                   # Generador de la memoria en Word (python-docx)
├── scripts/
│   ├── compilar.sh                # Compila todo con las mismas opciones -> resultados/compilacion.txt
│   ├── entorno.sh                 # Ficha de reproducibilidad (antes y después de medir)
│   ├── comun.sh                   # Funciones comunes: ejecuta y registra cada orden
│   ├── ejecutar_ej1.sh … ejecutar_ej7.sh, ejecutar_reto.sh
│   ├── ejecutar_todo.sh           # La campaña completa en una sola sesión
│   ├── ejecutar_comprobaciones.sh # Comprobaciones posteriores (ritmo de expf, variabilidad con 12)
│   └── memoria_pdf.ps1            # Actualiza índice y campos en Word y exporta el PDF
├── bin/                           # Ejecutables
├── resultados/
│   ├── compilacion.txt, ficha_reproducibilidad.txt
│   ├── ejercicio1 … ejercicio7/   # CSV en bruto, salida de consola (salida_ejN.txt) y gráficas
│   └── reto/
├── docs/
│   ├── mapa_requisitos.md         # Cada requisito del enunciado -> dónde está la evidencia
│   └── tablas_lab2.md             # Tablas derivadas, generadas desde los CSV
└── entrega/                       # Memoria en Word y PDF
```

## Requisitos

Ubuntu 24.04 (WSL 2 sirve) con `gcc`, Open MPI (`sudo apt install openmpi-bin libopenmpi-dev`),
el CUDA Toolkit 12 (`nvcc` en `/usr/local/cuda/bin`; se puede cambiar con `NVCC=...`) y
Python 3 con matplotlib y numpy (`sudo apt install python3-matplotlib`). La GPU de
referencia es de cómputo 8.6 (`-arch=sm_86`); con otra hay que cambiar esa opción en
`scripts/compilar.sh`.

## Cómo se ejecuta

Desde cualquier directorio:

```console
bash Laboratorio2/scripts/ejecutar_todo.sh            # campaña completa, unos 45 minutos
REPS=3 bash Laboratorio2/scripts/ejecutar_todo.sh     # menos repeticiones por punto
bash Laboratorio2/scripts/ejecutar_ej4.sh             # un solo ejercicio (tras compilar.sh)
bash Laboratorio2/scripts/ejecutar_comprobaciones.sh  # comprobaciones, justo después de la campaña
```

`ejecutar_todo.sh` compila, registra la ficha de reproducibilidad, ejecuta los siete
ejercicios y el reto en una sola sesión, vuelve a registrar el estado de la máquina al
terminar y genera las gráficas y `docs/tablas_lab2.md`. Cada guion deja en
`resultados/ejercicioN/salida_ejN.txt` **todas** las órdenes con su salida literal, y se
detiene si alguna falla o si alguna verificación no pasa.

`ejecutar_comprobaciones.sh` (menos de un minuto) se ejecutó cinco minutos después de la
campaña para dos dudas que salieron al analizar los datos: el ritmo de `expf` con llamadas
independientes (Ejercicio 6) y la variabilidad de las medidas con 12 trabajadores
(Ejercicio 5). Sus resultados están en `resultados/comprobaciones/` y no sustituyen a ninguna
medida de la campaña.

Conviene tener el portátil enchufado, el modo de energía en máximo rendimiento, las demás
aplicaciones cerradas y no usar el equipo mientras mide.

Criterio de medida: 5 repeticiones por punto (3 en el barrido del Ejercicio 7 y en las
secuenciales grandes de la escalabilidad débil) tras un calentamiento de 10 iteraciones; se
publica el **mínimo** y, junto a él, la mediana y el máximo. El tiempo de MPI es el del
proceso más lento; el de la GPU incluye las transferencias, que se publican aparte.

## Cada programa por separado

Los parámetros van por línea de órdenes (ver la cabecera de cada fuente). Por ejemplo:

```console
bin/termo_seq 2048 300 0                       # N, iteraciones, modo (0 media, 1 Arrhenius)
bin/termo_omp 2048 300 1 8 reps=5               # ... y número de hilos
mpirun --use-hwthread-cpus --bind-to none -np 4 bin/termo_mpi 2048 300 0 variante=solape
bin/termo_cuda 4096 200 1 exp=precisa bx=16 by=16
bin/termo_seq 1024 512 0 volcado=a.bin && bin/termo_omp 1024 512 0 6 volcado=b.bin && bin/verifica a.bin b.bin
```

Todos escriben una cabecera con `#` y una fila CSV con los tiempos (mínimo, mediana y
máximo) y la firma del campo final (suma, norma y máximo en `double`).

## La memoria

`src/memoria/generar.py` monta la memoria a partir de la plantilla del Laboratorio 1
(misma portada, estilos, encabezado e índice) y de los CSV de `resultados/`: todas las
cifras del texto salen de los datos, así que se regenera entera tras cada campaña.
Necesita `python-docx` y, para el índice y el PDF, Microsoft Word en Windows:

```console
python Laboratorio2/src/memoria/generar.py LAB1_CAR.docx LAB2_CAR.docx
powershell -ExecutionPolicy Bypass -File Laboratorio2/scripts/memoria_pdf.ps1 LAB2_CAR.docx LAB2_CAR.docx CAR_Lab2_TheBig5.pdf
```

La entrega está en `entrega/`.

## Máquina

Todo el laboratorio se ha medido en el mismo equipo y en una sola sesión: Intel Core
i7-1355U (2 núcleos P + 8 E, 12 procesadores lógicos) con una NVIDIA GeForce RTX 2050
de portátil (4 GiB, bus de 64 bits), Ubuntu 24.04 sobre WSL 2, gcc 13.3.0, Open MPI
4.1.6 y CUDA 12.6. La fecha y el estado de la máquina están en
`resultados/ficha_reproducibilidad.txt`.
