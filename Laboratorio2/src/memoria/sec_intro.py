"""Memoria · Introducción y metodología de medida (con la ficha de reproducibilidad)."""

import re

from comun import L2, RES, A, num, lee, linea_ficha, gpu_info, fecha_medida, reps_campaña


def introduccion(m):
    m.h1("Introducción", salto=False)
    m.p("En este laboratorio volvemos al problema del Laboratorio 1, la difusión de calor en una placa "
        "metálica cuadrada, pero con una pregunta distinta: no basta con paralelizarlo, hay que decidir con "
        "datos propios qué camino conviene —OpenMP, MPI o la GPU— y con qué tamaño de malla cambia la "
        "respuesta. Para contestarla hemos escrito cuatro versiones del mismo cálculo (secuencial, OpenMP, "
        "MPI y CUDA), hemos comprobado que dan el mismo resultado y las hemos medido en una única sesión y "
        "en una única máquina.")
    m.h2("El problema y el método")
    m.p("La placa se discretiza en una malla de N × N casillas. El borde superior se mantiene a 100 grados "
        "y los otros tres a 20; el interior arranca a 20. La temperatura evoluciona con el método explícito "
        "de Jacobi: en cada iteración, la temperatura nueva de una casilla interior se calcula con las "
        "cuatro temperaturas *viejas* de sus vecinas (arriba, abajo, izquierda y derecha). Por eso usamos dos "
        "mallas, una con el estado anterior y otra que recibe el nuevo, y al final de cada iteración "
        "intercambiamos sus punteros sin copiar nada. Las casillas del borde no se actualizan nunca: son la "
        "condición de contorno.")
    m.p("El cálculo tiene dos modos, que hacen exactamente los mismos accesos a memoria y solo se "
        "diferencian en la aritmética:")
    m.lista([
        "**Modo 0 (liso):** u' = 0,25 · (arriba + abajo + izquierda + derecha). Tres sumas y un producto "
        "por casilla.",
        "**Modo 1 (conductividad variable):** media ponderada por la conductividad de cada vecina, que sigue "
        "una ley de tipo Arrhenius k(T) = exp(−β (T − T₀)) con β = 0,004 y T₀ = 20: "
        "u' = Σ k(u_v) · u_v / Σ k(u_v). Cada una de las cuatro exponenciales se calcula una sola vez y se "
        "reutiliza en el numerador y en el denominador.",
    ])
    m.p("Comparar los dos modos aísla el efecto de la intensidad aritmética: el modo 0 mueve muchos bytes "
        "por cada operación y el modo 1 hace unas 35 operaciones por casilla con los mismos bytes. Esa "
        "diferencia es la que explica casi todos los resultados de la memoria.")
    m.h2("El cambio de double a float")
    m.p("A diferencia del Laboratorio 1, aquí el campo es de precisión simple. El tipo se declara una sola "
        "vez en `include/termo.h` (`typedef float real`) y la opción `-DUSA_DOUBLE` lo devuelve a `double` "
        "recompilando, sin tocar ninguna otra línea. Las reducciones (la firma numérica) se acumulan siempre "
        "en `double`. El Ejercicio 1 mide lo que se gana con el cambio y el Ejercicio 2 deriva la tolerancia "
        "que exige, porque la del Laboratorio 1 (10⁻⁹) ya no sirve.")
    m.h2("Objetivos")
    m.lista([
        "Escribir una referencia secuencial en `float`, con un arnés de verificación (firma de tres "
        "componentes y comparador con tolerancia) contra el que se comprueba todo lo demás.",
        "Descomponer el dominio por bandas de filas con MPI, con intercambio de halos sin interbloqueos y "
        "reparto equilibrado cuando N no es múltiplo de P.",
        "Escribir un kernel de CUDA de una hebra por casilla, con las iteraciones enteras en la GPU, y "
        "cronometrar por separado subida, cálculo y bajada.",
        "Medir con método (repeticiones, calentamiento, criterio de agregación y ficha de reproducibilidad) "
        "la escalabilidad fuerte y débil, y los techos de la máquina.",
        "Diagnosticar con un diagrama roofline construido con medidas propias si cada versión está limitada "
        "por memoria o por cálculo, y llegar a una recomendación razonada por tamaño y modo.",
    ])
    m.h2("Organización del código")
    m.p("Todo el trabajo está en la carpeta `Laboratorio2` del repositorio del grupo. Las cuatro versiones "
        "comparten la definición del problema y la firma: el secuencial, OpenMP y MPI llaman literalmente a "
        "la misma función `heat_fila`, de modo que cualquier diferencia entre ellas solo puede venir del "
        "reparto. La versión de CUDA reimplementa la plantilla en el kernel (no puede llamar a código del "
        "anfitrión), pero usa la misma inicialización, la misma firma y el mismo volcado.")
    m.tabla(["Fichero", "Contenido", "Ejercicio"], [
        ["include/termo.h", "Tipo real, constantes del problema, prototipos comunes", "Todos"],
        ["src/comun/termo.c", "Inicialización, plantilla (heat_fila), firma, reloj y CSV", "Todos"],
        ["src/ejercicio1/termo_seq.c", "Referencia secuencial (float o double)", "1"],
        ["src/ejercicio1/verifica.c", "Comparador de dos volcados del campo", "1 y 2"],
        ["src/ejercicio2/termo_omp.c", "Versión OpenMP (la del Lab 1, revisada)", "2, 5, 7"],
        ["src/ejercicio3/termo_mpi.c", "Versión MPI (y la híbrida con -fopenmp)", "3, 5, 7, reto"],
        ["src/ejercicio3/pingpong.c", "Latencia y ancho de banda de MPI", "3"],
        ["src/ejercicio4/termo_cuda.cu", "Versión CUDA", "4, 6, 7"],
        ["src/ejercicio5/techo_cpu.c", "Techos de la CPU: FMA, escalar, expf, STREAM", "5 y 6"],
        ["src/ejercicio6/techos_gpu.cu", "Techos de la GPU: lanzamiento, ancho, cálculo, PCIe", "4 y 6"],
        ["scripts/*.sh", "Compilación, ficha y campaña de medida", "Todos"],
        ["src/*.py", "Análisis, tablas y gráficas a partir de los CSV", "Todos"],
    ], pie="Ficheros del proyecto y ejercicio en el que se usa cada uno", clave="ficheros",
        anchos=[3.2, 5.2, 1.4], alin="llc")
    m.p("Cada programa imprime, además de su salida comentada (líneas que empiezan por `#`), una línea CSV "
        "con un formato común a las cuatro versiones: versión, variante, precisión, N, iteraciones, modo, "
        "procesos, hilos, bloque, repeticiones, tiempos mínimo, mediano y máximo, tiempo de comunicación, "
        "las tres fases de la GPU y la firma. Los scripts juntan esas líneas en los CSV de "
        "`resultados/ejercicioN`, y de ahí salen, sin pasos a mano, todas las tablas y gráficas de esta "
        "memoria (el código de análisis está en el Anexo).")


def metodologia(m):
    reps = reps_campaña()
    g = gpu_info()
    m.h1("Metodología de medida y entorno de ejecución")
    m.p(f"Todas las medidas publicadas se tomaron en el mismo portátil y en una sola sesión, el "
        f"{fecha_medida()}, con el script `scripts/ejecutar_todo.sh`, que compila, registra la ficha de "
        "reproducibilidad, ejecuta los siete ejercicios y el reto, vuelve a registrar el estado de la "
        "máquina y genera las gráficas y las tablas. Mezclar máquinas o sesiones invalidaría las "
        "comparaciones.")
    m.h2("Máquina y herramientas")
    m.tabla(["Elemento", "Valor"], [
        ["Equipo", "HP Pavilion Plus Laptop 14-eh1xxx, enchufado a la corriente"],
        ["Procesador", "Intel Core i7-1355U: 2 núcleos P (con 2 hilos cada uno) y 8 núcleos E; "
                       "10 núcleos y 12 procesadores lógicos"],
        ["Cachés (vistas desde WSL)", f"L1d {linea_ficha('L1d cache')}, L2 {linea_ficha('L2 cache')}, "
                                     f"L3 {linea_ficha('L3 cache')}"],
        ["Memoria", "16 GB en el anfitrión; 7,6 GiB asignados a WSL 2"],
        ["GPU", f"{g['nombre']} (Ampere, cc {g['cc']}), {g['sm']} SM, 4 GiB, bus de {g['bus']} bits; "
                f"pico teórico {num(g['pico'], 1)} GB/s"],
        ["Sistema operativo", "Ubuntu 24.04 LTS sobre WSL 2 en Windows 11 (núcleo 6.6 de Microsoft)"],
        ["Compilador de C", "gcc 13.3.0"],
        ["MPI", "Open MPI 4.1.6 (mpicc envuelve a gcc 13.3.0)"],
        ["CUDA", "nvcc 12.6; controlador 610.91"],
        ["Análisis", "Python 3.12, matplotlib 3.6 y numpy 1.26"],
    ], pie="Máquina y herramientas de la campaña de medida", clave="maquina", anchos=[2.2, 7.6], alin="ll")
    m.h2("Opciones de compilación")
    m.p("Todas las versiones de CPU se compilan con las mismas opciones: `-O3 -march=native -std=c11 "
        "-ffp-contract=off -Wall -Wextra`. La única diferencia es `-fopenmp` en las que lo necesitan, y "
        "`mpicc`, que es gcc con las rutas de MPI. `-ffp-contract=off` impide que el compilador funda un "
        "producto y una suma en una instrucción FMA: así el redondeo de cada operación es el que dicta el "
        "código fuente y es el mismo en el secuencial, en OpenMP y en MPI, lo que permite exigir que el campo "
        "salga idéntico bit a bit. La GPU se compila con `nvcc -O3 -arch=sm_86`. Todo compila sin avisos.")
    m.codigo(L2 / "scripts" / "compilar.sh")
    m.salida(lee(RES / "compilacion.txt"),
             pie="Salida de scripts/compilar.sh: órdenes exactas de compilación y versiones de las herramientas",
             clave="compilacion")
    m.h2("Criterio de medida")
    m.lista([
        f"**Repeticiones:** {reps} por punto (3 en el barrido del Ejercicio 7, que tiene muchos puntos, y en "
        "las secuenciales grandes de la escalabilidad débil). Cada programa repite internamente la medida, "
        "y cada repetición parte de la condición inicial: la inicialización queda fuera del cronómetro, "
        "pero la malla se vuelve a rellenar (en la GPU, se vuelve a subir) antes de cada repetición.",
        "**Calentamiento:** antes de las repeticiones, cada programa ejecuta min(10, T) iteraciones que se "
        "descartan. Sirven para que las páginas de la malla estén ya asignadas, las cachés y la frecuencia "
        "estén en régimen y, en la GPU, el contexto y los módulos estén cargados.",
        "**Agregación:** publicamos el **mínimo** de las repeticiones. En una máquina compartida el ruido "
        "(otros procesos, Windows por debajo de WSL) solo puede alargar una ejecución, nunca acortarla, así "
        "que el mínimo es el estimador más cercano al coste real del programa. Para no esconder la "
        "variabilidad se guardan también la mediana y el máximo, y las tablas dan la dispersión "
        "(máximo − mínimo) / mínimo.",
        "**Relojes:** `clock_gettime(CLOCK_MONOTONIC)` en el secuencial, `omp_get_wtime()` fuera de la región "
        "paralela en OpenMP, `MPI_Wtime()` tras una barrera y con el máximo entre procesos en MPI, y eventos "
        "de CUDA (`cudaEventRecord` y `cudaEventElapsedTime`) en la GPU, uno por fase.",
        "**Una cosa variando cada vez:** cada experimento fija todo (N, iteraciones, modo, binario, opciones) "
        "menos la magnitud que se estudia.",
        "**Lanzador de MPI:** `mpirun --use-hwthread-cpus --bind-to none`. WSL expone 12 procesadores "
        "lógicos; sin la primera opción Open MPI solo admite 6 procesos (uno por núcleo que ve). Con la "
        "segunda no fijamos cada proceso a un núcleo y dejamos la colocación a Linux, igual que en OpenMP, "
        "donde tampoco fijamos afinidad: así las dos versiones se comparan en las mismas condiciones.",
    ])
    m.h2("El arnés de medida")
    m.p("Los scripts de cada ejercicio usan las funciones de `scripts/comun.sh`. La más importante es "
        "`ejecuta`, que registra la orden exacta y su salida literal en `resultados/ejercicioN/salida_ejN.txt` "
        "y añade la línea CSV del programa al fichero de resultados; si un programa falla, la campaña se "
        "detiene en lugar de seguir con datos incompletos. `scripts/entorno.sh` escribe la ficha de "
        "reproducibilidad antes y después de medir.")
    m.codigo(L2 / "scripts" / "comun.sh")
    m.codigo(L2 / "scripts" / "entorno.sh")
    m.codigo(L2 / "scripts" / "ejecutar_todo.sh")
    m.h2("Ficha de reproducibilidad")
    m.p("La ficha recoge la máquina, el sistema, los compiladores y sus versiones, la GPU, el criterio de "
        "medida y el estado de la máquina al empezar y al terminar: carga, temperatura y reloj de la GPU, "
        "alimentación, modo de energía, aplicaciones con ventana abiertas y procesos que más CPU consumen en "
        "Windows.")
    ficha = lee(RES / "ficha_reproducibilidad.txt")
    m.salida(ficha, pie="Ficha de reproducibilidad de la campaña (resultados/ficha_reproducibilidad.txt)",
             clave="ficha")
    modo_e = re.search(r"overlay AC\): (\w+)", ficha)
    m.p("**Condiciones de la campaña.** El portátil estuvo conectado a la corriente y sin usar, con las "
        "aplicaciones cerradas (también OneDrive, que sincronizaba en segundo plano y ocupaba casi un "
        "procesador lógico), y con el modo de energía de Windows en "
        + (f"«{modo_e.group(1)}»" if modo_e else "el predeterminado")
        + ". No lo cambiamos a «Máximo rendimiento»: ese modo podría mejorar algo las cifras absolutas con "
          "muchos trabajadores, pero las comparaciones entre versiones no cambian, porque todas se midieron "
          "igual y en la misma sesión.")
    m.p("**Comprobaciones posteriores.** Al analizar los datos surgieron dos dudas que la campaña no "
        "contestaba: el ritmo de `expf` con llamadas independientes (Ejercicio 6) y cuánto varían las medidas "
        "con 12 trabajadores (Ejercicio 5). Cinco minutos después de terminar la campaña ejecutamos un bloque "
        "corto con `scripts/ejecutar_comprobaciones.sh`, con el mismo registro que el resto "
        "(`resultados/comprobaciones/`). Esas medidas no sustituyen a ninguna de la campaña: sirven para "
        "contrastarlas.")
    m.codigo(L2 / "scripts" / "ejecutar_comprobaciones.sh")
