"""Memoria · Ejercicios 1 y 2: la referencia secuencial y la verificación numérica."""

import math
import re

from comun import L2, RES, A, num, pct, sci, lee, bloque_orden

EPS_F = 2.0 ** -23          # 1,19·10⁻⁷
EPS_D = 2.0 ** -52          # 2,22·10⁻¹⁶


def _signo(v):
    """Porcentaje con signo: '+2,1 %', '−5,3 %' o '0,0 %' (sin el feo '-0,0 %')."""
    if abs(v) < 0.05:
        return "0,0 %"
    return ("+" if v > 0 else "−") + pct(abs(v))


def _campo_impreso(texto):
    """Lee las filas '# i=k: v0 v1 ...' de la salida con 'imprime'."""
    filas = {}
    for l in texto.split("\n"):
        mm = re.match(r"# i=(\d+):\s+(.*)", l)
        if mm:
            filas[int(mm.group(1))] = [float(v) for v in mm.group(2).split()]
    return filas


def ejercicio1(m):
    m.h1("1. Ejercicio 1")
    m.h2("1.1 Objetivo del ejercicio")
    m.p("El ejercicio construye la base sobre la que se apoya todo el laboratorio: la versión secuencial "
        "del Jacobi en precisión simple con los dos modos, y el arnés de verificación (firma numérica y "
        "comparador) contra el que se comprueban las demás versiones. Es deliberadamente sencilla: sin "
        "trucos de velocidad, tiene que ser obviamente correcta.")
    m.p("Los objetivos del ejercicio son los siguientes:")
    m.lista([
        "Pasar la referencia a `float` con un `typedef` y un `#define`, de forma que `-DUSA_DOUBLE` la "
        "devuelva a `double` sin tocar el código.",
        "Medir el tiempo en las dos precisiones para N = 2048, 4096 y 8192 (y 1024) con 300 pasos, predecir "
        "el cociente a partir de los bytes y contrastarlo.",
        "Escribir la firma numérica (suma, norma euclídea y máximo absoluto, acumuladas en `double`) y un "
        "comparador por error relativo con la tolerancia como parámetro.",
        "Comprobar a mano tres casillas de una malla de 8 × 8 tras una iteración.",
        "Dar los tiempos de partida y justificar por qué la base es la secuencial y no OpenMP con un hilo.",
    ])

    m.h2("1.2 Código")
    m.p("La definición del problema y el arnés están en `include/termo.h` y `src/comun/termo.c`, que "
        "comparten todas las versiones. Tres decisiones merecen explicación:")
    m.lista([
        "**`heat_fila` actualiza una fila completa.** Recibe las filas de arriba, centro y abajo y escribe "
        "la fila nueva. El secuencial, OpenMP y MPI la llaman igual, y por eso el campo de las tres tiene "
        "que salir idéntico bit a bit. En el modo 1, cada conductividad `k` se calcula una vez y se usa en el "
        "numerador y en el denominador: cuatro exponenciales por casilla y no ocho.",
        "**La firma tiene tres componentes en `double`.** `firma_acumula` suma los valores, sus cuadrados y "
        "el máximo absoluto. Una sola cifra no basta: la suma no ve errores que se compensan (un valor de "
        "más en una casilla y de menos en otra) ni detecta dónde está el error; la norma pondera los errores "
        "grandes y no se compensa por signo, y el máximo detecta un pico aislado o un borde mal tratado, que "
        "apenas mueve la suma de un millón de casillas.",
        "**`firma_ok` compara por error relativo**, componente a componente, con la tolerancia como "
        "parámetro. El error relativo hace que el criterio no dependa del tamaño de la malla: la suma de una "
        "malla de 8192 es 64 veces la de una de 1024.",
    ])
    m.h3("Cabecera común: include/termo.h")
    m.codigo(L2 / "include" / "termo.h")
    m.h3("Implementación común: src/comun/termo.c")
    m.codigo(L2 / "src" / "comun" / "termo.c")
    m.h3("Programa termo_seq.c")
    m.p("La referencia secuencial reserva las dos mallas, las inicializa fila a fila con `heat_init_fila`, "
        "ejecuta el calentamiento y después las repeticiones, cada una desde la condición inicial. La firma "
        "abarca las filas interiores 1 … N − 2 con su ancho completo; es el mismo convenio en las cuatro "
        "versiones, y es el que permite que en MPI cada proceso firme exactamente sus filas.")
    m.codigo(L2 / "src" / "ejercicio1" / "termo_seq.c")
    m.h3("Programa verifica.c")
    m.p("El comparador lee dos volcados binarios del campo (del mismo o de distinto tipo), calcula la mayor "
        "diferencia casilla a casilla Δ = max |u − u_ref|, cuenta las casillas distintas, calcula el error "
        "relativo de las tres componentes de la firma y da el veredicto con las dos tolerancias, que se "
        "pasan como argumentos.")
    m.codigo(L2 / "src" / "ejercicio1" / "verifica.c")
    m.h3("Script de medida: scripts/ejecutar_ej1.sh")
    m.codigo(L2 / "scripts" / "ejecutar_ej1.sh")

    m.h2("1.3 Resultados")
    m.h3("El caso trivial: malla de 8 × 8 y una iteración")
    t0 = bloque_orden("ejercicio1/salida_ej1.txt", r"termo_seq 8 1 0 ")
    t1 = bloque_orden("ejercicio1/salida_ej1.txt", r"termo_seq 8 1 1 ")
    t2 = bloque_orden("ejercicio1/salida_ej1.txt", r"termo_seq 8 2 0 ")
    c0, c1, c2 = _campo_impreso(t0), _campo_impreso(t1), _campo_impreso(t2)
    k100 = math.exp(-0.004 * 80)
    u1 = (k100 * 100 + 3 * 20) / (k100 + 3)
    g = lambda c, i, j: num(c[i][j], 6) if c.get(i) else "—"  # noqa: E731
    m.p("Con N = 8 la casilla (1, j) tiene encima el borde caliente y las otras tres vecinas a 20 grados; "
        "la (2, j) tiene las cuatro vecinas a 20. Las cuentas a mano son:")
    m.tabla(["Caso y casilla", "Cuenta a mano", "A mano", "Programa"], [
        ["Modo 0, 1 iter., (1, 1)", "0,25 · (100 + 20 + 20 + 20)", "40", g(c0, 1, 1)],
        ["Modo 0, 1 iter., (1, 3)", "0,25 · (100 + 20 + 20 + 20)", "40", g(c0, 1, 3)],
        ["Modo 0, 1 iter., (2, 1)", "0,25 · (20 + 20 + 20 + 20)", "20", g(c0, 2, 1)],
        ["Modo 0, 2 iter., (1, 1)", "0,25 · (100 + 20 + 20 + 40)", "45", g(c2, 1, 1)],
        ["Modo 0, 2 iter., (1, 2)", "0,25 · (100 + 20 + 40 + 40)", "50", g(c2, 1, 2)],
        ["Modo 0, 2 iter., (2, 1)", "0,25 · (40 + 20 + 20 + 20)", "25", g(c2, 2, 1)],
        ["Modo 1, 1 iter., (1, 1)", f"k(100) = e^(−0,004·80) = {num(k100, 6)}; "
                                     f"(k·100 + 3·20) / (k + 3)", num(u1, 6), g(c1, 1, 1)],
    ], pie="Caso trivial: tres casillas tras una iteración en cada modo (y tres tras dos iteraciones en el "
           "modo 0), calculadas a mano y por el programa", clave="trivial", anchos=[2.6, 4.4, 1.3, 1.5],
        alin="llrr")
    m.p("Las siete coinciden. La de dos iteraciones comprueba además que el intercambio de mallas es "
        "correcto: la casilla (1, 1) usa ya el 40 de su vecina derecha calculado en la primera iteración, y "
        "la (2, 1) el 40 de la de arriba. En el modo 1 la diferencia entre la cuenta en `double` "
        f"({num(u1, 7)}) y la del programa en `float` es de {sci(abs(u1 - c1[1][1]) if c1.get(1) else 0)} "
        "grados, por debajo del escalón del tipo en ese rango (2⁻¹⁸ ≈ 3,8·10⁻⁶).")
    m.salida(t0 + "\n" + t1 + "\n" + t2,
             pie="Salida del caso trivial: malla de 8 × 8 con una iteración en los dos modos y con dos "
                 "iteraciones en el modo 0", clave="trivial")

    prec = A.ej1_precision()
    p0 = [x for x in prec if x["modo"] == 0]
    p1 = [x for x in prec if x["modo"] == 1]
    m.h3("Lo que se gana con el cambio de precisión")
    m.p("Antes de medir hicimos la predicción a partir de los bytes. Con las filas vecinas en caché, cada "
        "casilla lee un valor nuevo y escribe otro; al escribir, el procesador trae antes a la caché la "
        "línea que va a sobrescribir (lectura previa a la escritura), así que el tráfico es de 3 valores "
        "por casilla: 12 B en `float` y 24 B en `double`. Si el programa está limitado por el ancho de banda, "
        "el tiempo es proporcional a los bytes y el cociente t(double) / t(float) debe ser **2**. Sin la "
        "lectura previa serían 8 y 16 B, y el cociente sería el mismo.")
    filas = [[x["N"], x["iters"], x["modo"], num(x["t_float"], 3), num(x["t_double"], 3),
              f"**{num(x['cociente'], 2)}**", num(x["ns_float"], 3), num(x["ns_double"], 3),
              f"{num(x['mb_float'], 0)} / {num(x['mb_double'], 0)}"] for x in prec]
    m.tabla(["N", "Pasos", "Modo", "t float (s)", "t double (s)", "Cociente", "ns/casilla float",
             "ns/casilla double", "Dos mallas (MB)"], filas,
            pie="Tiempo de la referencia en las dos precisiones (mínimo de las repeticiones), cociente y "
                "tiempo por casilla y paso", clave="precision", anchos=[1, 1, 0.8, 1.3, 1.3, 1.2, 1.4, 1.4, 1.6])
    m.figura(RES / "ejercicio1" / "precision.png",
             "Tiempo por casilla y paso en float y double (izquierda) y cociente de tiempos frente a la "
             "predicción por bytes (derecha). Lo que hay que mirar: el cociente se acerca a 2 cuando las "
             "mallas no caben en la caché", clave="precision")

    m.h3("Los tiempos de partida")
    part = A.ej1_partida()
    m.tabla(["N", "Iteraciones", "Modo", "Mínimo (s)", "Mediana (s)", "Máximo (s)", "Dispersión",
             "ns/casilla"],
            [[x["N"], x["iters"], x["modo"], num(x["t_min_s"], 4), num(x["t_med_s"], 4), num(x["t_max_s"], 4),
              pct(x["disp"]), num(x["ns"], 3)] for x in part],
            pie="Tiempos de partida de la referencia secuencial en float", clave="partida")
    m.figura(RES / "ejercicio1" / "tiempos_partida.png",
             "Tiempo por casilla y paso de la referencia (modo 0, 200 iteraciones). Lo que hay que mirar: "
             "el salto entre N = 1024, cuyas mallas caben en la L3, y los tamaños mayores", clave="partida")

    omp1 = A.ej1_omp_un_hilo()
    m.h3("Referencia secuencial frente a OpenMP con un hilo")
    m.tabla(["N", "Iteraciones", "Modo", "Secuencial (s)", "OpenMP, 1 hilo (s)", "Diferencia"],
            [[x["N"], x["iters"], x["modo"], num(x["t_seq"], 4), num(x["t_omp1"], 4),
              _signo(x["sobrecarga"])] for x in omp1],
            pie="La misma cuenta en la referencia y en la versión OpenMP ejecutada con un hilo", clave="omp1")

    m.h2("1.4 Análisis y justificación")
    m.h3("El cociente de tiempos: predicho frente a medido")
    grandes = [x for x in p0 if x["N"] >= 2048]
    if grandes:
        cmin = min(x["cociente"] for x in grandes)
        cmax = max(x["cociente"] for x in grandes)
        m.p(f"Para las mallas que no caben en la caché (N ≥ 2048) el cociente medido está entre "
            f"{num(cmin, 2)} y {num(cmax, 2)}, cerca del 2 predicho: con las mallas en memoria principal el "
            "programa está limitado por el ancho de banda y pasar a `float` reduce los bytes a la mitad. "
            + ("Con la malla de 8192 el cociente queda incluso algo por debajo de 2: en `double` el programa ya "
               "no gana nada con la caché y en `float` tampoco, y lo que queda de diferencia es la parte del "
               "tiempo que no es tráfico (bucle, lectura previa parcial)."
               if any(x["cociente"] < 2 and x["N"] == 8192 for x in grandes) else
               "Que quede algo por encima de 2 indica que, además del tráfico, en `float` la caché aprovecha "
               "mejor las tres filas que usa la plantilla."))
    peq = next((x for x in p0 if x["N"] == 1024), None)
    if peq:
        m.p(f"Con N = 1024 el cociente es {num(peq['cociente'], 2)}, bastante más de lo predicho. Es el segundo "
            f"efecto del que avisa el enunciado: las dos mallas en `float` ocupan {num(peq['mb_float'], 0)} MB y "
            f"caben en los 12 MB de la L3, mientras que en `double` ocupan {num(peq['mb_double'], 0)} MB y no "
            "caben. En `float` el programa trabaja desde la caché, con mucho más ancho de banda que la memoria, "
            "y en `double` desde la memoria principal. Además, con los datos en caché el bucle pasa a estar "
            "limitado por las instrucciones, y una instrucción AVX2 procesa 8 `float` pero solo 4 `double`. "
            "El cambio de precisión no es solo «la mitad de bytes»: también puede cambiar el nivel de la "
            "jerarquía de memoria en el que vive el problema.")
    if p1:
        x1 = p1[0]
        m.p(f"En el modo 1 (N = {x1['N']}, {x1['iters']} iteraciones) el cociente es {num(x1['cociente'], 2)}. "
            "Ahí manda la exponencial: `exp` en `double` es más cara que `expf`, pero no el doble, porque "
            "ninguna de las dos se vectoriza (son llamadas a la biblioteca) y su coste es sobre todo de "
            "latencia de instrucciones, no de bytes.")
    m.h3("Lo que se pierde en precisión")
    mala = A.ej2_mala()
    dmax = max((f["delta_max"] for f in mala), default=None)
    m.p(f"El épsilon de la precisión simple es ε = 2⁻²³ ≈ {sci(EPS_F, 2)}, frente a {sci(EPS_D, 2)} en doble: "
        "nueve órdenes de magnitud. Sobre temperaturas del orden de 100 grados, el escalón más pequeño "
        f"representable en `float` es 100 · ε ≈ {sci(100 * EPS_F)} grados (exactamente 2⁻¹⁷ ≈ 7,6·10⁻⁶ entre 64 y "
        f"128 grados). Medido con N = 1024 y 512 iteraciones, la mayor diferencia entre el campo en `float` y el "
        f"mismo campo en `double` es de {sci(dmax)} grados (Ejercicio 2): unos pocos escalones del tipo, que es "
        "lo que cabe esperar de un esquema que promedia y por tanto no amplifica el error. Para una simulación "
        "térmica es irrelevante; para la verificación, en cambio, obliga a cambiar la tolerancia.")
    m.h3("Por qué la base es la secuencial y no OpenMP con un hilo")
    if omp1:
        textos = [f"{_signo(x['sobrecarga'])} en el modo {x['modo']} (N = {x['N']})" for x in omp1]
        m.p("La versión OpenMP ejecutada con un hilo hace la misma cuenta, pero no es la mejor versión "
            "secuencial: crea el equipo de hilos, reparte el bucle y sincroniza en cada iteración, y el "
            "compilador genera el bucle dentro de una función aparte con las variables compartidas pasadas "
            f"por puntero. La diferencia medida frente a la referencia es {' y '.join(textos)}. Esa diferencia "
            "es la **sobrecarga de la paralelización** (*overhead*). Medir el speedup contra la versión "
            "paralela con un hilo da el **speedup relativo**, que esconde esa sobrecarga y por eso infla las "
            "curvas cuando la sobrecarga es positiva; el que publicamos es el **speedup absoluto**, contra la "
            "referencia secuencial.")
        neg = [x for x in omp1 if x["sobrecarga"] < -1]
        if neg:
            x = min(neg, key=lambda z: z["sobrecarga"])
            m.p(f"En el modo {x['modo']} la versión con un hilo sale incluso un {pct(-x['sobrecarga'])} más rápida. "
                "No es que OpenMP acelere con un hilo: el bucle se compila en otro contexto (función extraída "
                "por OpenMP, variables locales distintas) y el código máquina resultante no es idéntico. Por eso "
                "mismo la base tiene que ser una sola, declarada y la misma en todas las gráficas: con la versión "
                f"de un hilo como base, todos los speedups de ese modo saldrían un {pct(-x['sobrecarga'])} más "
                "bajos.")
    m.h2("1.5 Conclusiones")
    m.lista([
        "La referencia en `float` es la de `double` recompilada con otra opción: el tipo `real` se declara "
        "una vez y el Ejercicio 1 se resuelve sin tocar el código.",
        f"El paso a `float` da un cociente cercano al 2 predicho cuando las mallas no caben en la caché"
        + (f" ({num(min(x['cociente'] for x in grandes), 2)} a {num(max(x['cociente'] for x in grandes), 2)})"
           if grandes else "")
        + (f", y {num(peq['cociente'], 2)} con N = 1024, donde el `float` cabe en la L3 y el `double` no." if peq else "."),
        "La firma de tres componentes y el comparador por error relativo con tolerancia parametrizable son "
        "el arnés con el que se verifica todo el laboratorio.",
        "El caso trivial de 8 × 8 coincide con las cuentas a mano en los dos modos, y la base de todos los "
        "speedups es la referencia secuencial, no OpenMP con un hilo.",
    ])


def ejercicio2(m):
    m.h1("2. Ejercicio 2")
    m.h2("2.1 Objetivo del ejercicio")
    m.p("El objetivo es demostrar que las tres versiones paralelas calculan lo mismo que la referencia, con "
        "una tolerancia declarada antes de medir y derivada del épsilon del tipo, y saber qué tiene que salir "
        "exacto y qué no puede salir exacto.")
    m.lista([
        "Tabla de firmas para N = 1024 y 512 iteraciones en los dos modos: secuencial, OpenMP con 1, 4 y 8 "
        "hilos, MPI con 1, 4 y 8 procesos y GPU, con su error relativo.",
        "Derivar la tolerancia y compararla con la del Laboratorio 1.",
        "Hacer a propósito la comparación mal hecha (`float` contra referencia en `double`).",
        "Predecir qué casillas salen exactas y contrastarlo.",
        "Comprobar los repartos que no dividen (N = 1000 con 7 procesos y N = 1001 con 6) y la repetibilidad.",
    ])
    m.h2("2.2 Código")
    m.p("El comparador es `verifica.c` (Ejercicio 1). Cada programa puede volcar su campo final con la "
        "opción `volcado=fichero`, y el script compara cada volcado con el de la referencia. La versión "
        "OpenMP es la del Laboratorio 1 revisada: el bucle de filas con `schedule(static)` llamando a "
        "`heat_fila`, la inicialización en paralelo con el mismo reparto (cada hilo toca primero las páginas "
        "que después calcula) y la firma calculada en paralelo, con una firma privada por hilo sobre su "
        "bloque de filas y las parciales combinadas con `reduction`.")
    m.h3("Programa termo_omp.c")
    m.codigo(L2 / "src" / "ejercicio2" / "termo_omp.c")
    m.h3("Script de verificación: scripts/ejecutar_ej2.sh")
    m.codigo(L2 / "scripts" / "ejecutar_ej2.sh")

    m.h2("2.3 Resultados")
    m.h3("La predicción, antes de mirar la tabla")
    m.tabla(["Comparación", "Campo", "Firma", "Por qué"], [
        ["OpenMP y MPI, modos 0 y 1", "exacto", "casi exacta",
         "misma heat_fila sobre los mismos datos; la reducción cambia de orden"],
        ["GPU, modo 0", "exacto", "casi exacta",
         "0,25 · (a + b + c + d): no hay producto-suma que fundir en FMA y 0,25 es exacto"],
        ["GPU, modo 1, exp rápida", "no exacto", "no exacta",
         "__expf no es expf de glibc, y nvcc funde productos y sumas en FMA"],
        ["GPU, modo 1, exp precisa", "no exacto", "no exacta",
         "sin FMA, pero el expf de CUDA tampoco es el de glibc"],
        ["float frente a double", "no exacto", "no exacta", "es la precisión del tipo"],
    ], pie="Predicción de qué sale exacto, hecha antes de medir", clave="prediccion",
        anchos=[2.6, 1.2, 1.3, 4.6], alin="lccl")
    m.p("Por «casi exacta» entendíamos que la suma y la norma podían cambiar en los últimos dígitos al "
        "cambiar el número de trabajadores, porque la suma en coma flotante no es asociativa.")
    tab = A.ej2_tabla_firmas()
    for modo, filas in tab.items():
        m.tabla(["Versión", "Suma", "Norma", "Máximo", "Error rel. firma", "Δ campo (grados)",
                 "Casillas distintas", "Veredicto"],
                [[x["etiqueta"], num(x["fila"]["suma"], 4), num(x["fila"]["norma"], 6),
                  num(x["fila"]["maxabs"], 5), sci(x["err"]), sci(x["delta"]),
                  num(x["distintas"], 0) if x["distintas"] is not None else "—",
                  x["veredicto"] or "—"] for x in filas],
                pie=f"Firmas con N = 1024 y 512 iteraciones, modo {modo}. Error relativo: el mayor de los tres "
                    f"componentes frente a la referencia en float", clave=f"firmas{modo}",
                anchos=[2.4, 1.9, 1.5, 1.2, 1.2, 1.2, 1.1, 1.2], tam=16)
    sal = bloque_orden("ejercicio2/salida_ej2.txt", r"verifica .*ref_1\.bin .*cuda_1\.bin")
    sal2 = bloque_orden("ejercicio2/salida_ej2.txt", r"verifica .*ref_1\.bin .*cudap_1\.bin")
    m.salida(sal + "\n" + sal2, pie="Verificación de la GPU en el modo 1 con las dos exponenciales: dónde está "
                                    "la mayor diferencia y veredicto", clave="verifgpu")
    m.figura(RES / "ejercicio2" / "campo_final.png",
             "Campo final con N = 1024 tras 512 iteraciones en los dos modos y perfil en la columna central. "
             "Lo que hay que mirar: en el modo 1 el calor penetra menos, porque la zona caliente conduce peor",
             clave="campo")
    m.figura(RES / "ejercicio2" / "diferencias_gpu_modo1.png",
             "Diferencia casilla a casilla entre la GPU y la referencia en el modo 1. Lo que hay que mirar: "
             "las diferencias solo aparecen donde el campo no vale exactamente 20 y no pasan de unos pocos "
             "escalones del tipo", clave="difgpu")

    m.h3("La comparación mal hecha, a propósito")
    mala = A.ej2_mala()
    m.tabla(["Modo", "Tolerancia campo", "Tolerancia firma", "Δ campo", "Error rel. suma", "Veredicto"],
            [[f["modo"], sci(f["tol_campo"], 0), sci(f["tol_rel"], 0), sci(f["delta_max"]),
              sci(f["err_rel_suma"]), f["veredicto"].replace("_", " ")] for f in mala],
            pie="La referencia en double comparada con la versión en float, con la tolerancia del Laboratorio 1 "
                "(10⁻⁹) y con la de este laboratorio", clave="mala", alin="cccccc")

    m.h3("El reparto que no divide")
    rep = A.ej2_reparto()
    m.tabla(["Versión", "N", "Modo", "Trabajadores", "Δ campo", "Veredicto"],
            [[x["etiqueta"], x["N"], x["modo"], x["P"], sci(x["delta"]), x["veredicto"]] for x in rep],
            pie="Verificación con N = 1000 y 7 trabajadores y con N = 1001 y 6, en los dos modos",
            clave="reparto", alin="lrrrrc")
    m.salida(bloque_orden("ejercicio2/salida_ej2.txt", r"-np 7 bin/termo_mpi 1000 512 0 .*bloqueante", 120, True)
             + "\n" + bloque_orden("ejercicio2/salida_ej2.txt", r"-np 6 bin/termo_mpi 1001 512 0 .*bloqueante", 120, True),
             pie="Salida de MPI con N = 1000 y 7 procesos y con N = 1001 y 6: filas de cada proceso y fila "
                 "global por la que empieza", clave="repartompi")
    m.h3("La misma ejecución cinco veces")
    rp = A.ej2_repetibilidad()
    m.tabla(["Versión (modo 1, N = 1024)", "Ejecuciones", "Firmas distintas", "Suma"],
            [[x["etiqueta"], x["ejecuciones"], x["firmas_distintas"], num(x["suma"], 6)] for x in rp],
            pie="Repetibilidad: la misma configuración ejecutada cinco veces", clave="repet", alin="lccr")

    m.h2("2.4 Análisis y justificación")
    m.h3("La tolerancia, derivada")
    m.p("La tolerancia la fijamos antes de medir, siguiendo la derivación del apartado V.C del enunciado:")
    m.lista([
        f"El épsilon de `float` es ε = 2⁻²³ ≈ {sci(EPS_F, 2)}.",
        f"El campo vale entre 20 y 100 grados, así que el escalón representable en la zona caliente es "
        f"100 · ε ≈ {sci(100 * EPS_F)} grados. Por debajo de eso no se puede distinguir nada.",
        "Cada iteración hace pocas operaciones por casilla (4 en el modo 0, unas 20 más 4 exponenciales en el "
        "modo 1) y cada una redondea como mucho medio escalón. Jacobi es una media ponderada con pesos "
        "positivos que suman 1, de modo que no amplifica el error: lo arrastra y lo promedia. A lo largo de "
        "cientos de iteraciones el error se queda en unos pocos escalones.",
        "Tomamos un margen de un orden y medio de magnitud por encima, para no rechazar programas correctos, "
        "y muy por debajo de un error real (un halo mal refrescado produce errores de grados).",
    ])
    m.p("El resultado es **Δ = max |u − u_ref| ≤ 10⁻³ grados** para el campo y **error relativo ≤ 10⁻⁵** "
        "para cada componente de la firma, que sobre campos del orden de 100 equivale a lo mismo. Respecto "
        "al Laboratorio 1 (10⁻⁹) es un cambio de seis órdenes de magnitud, y no es arbitrario: el cociente de "
        "épsilons entre `double` y `float` es 2²⁹ ≈ 5·10⁸. En `double` el escalón sobre 100 grados es "
        "2·10⁻¹⁴ y 10⁻⁹ dejaba un margen enorme; en `float` el escalón es 10⁻⁵ y 10⁻⁹ está cuatro órdenes "
        "por debajo de lo que el tipo puede representar.")
    gpu1 = [x for x in tab.get(1, []) if x["etiqueta"].startswith("GPU")]
    if gpu1:
        dg = max(x["delta"] or 0 for x in gpu1)
        m.p(f"La mayor diferencia que aparece dentro del laboratorio es la de la GPU en el modo 1, {sci(dg)} "
            f"grados: la tolerancia queda {num(1e-3 / dg, 0)} veces por encima. La diferencia entre `float` y "
            f"`double` es del mismo tamaño ({sci(dmax_mala(mala))} grados), es decir, está en el límite de lo "
            "que el tipo puede representar y no tiene sentido perseguirla.")
    m.h3("La comparación mal hecha")
    m.p("La versión en `float` comparada contra la referencia en `double` no pasa la tolerancia del "
        f"Laboratorio 1: Δ = {sci(dmax_mala(mala))} grados frente a 10⁻⁹. El fallo no es del programa, que "
        "es el mismo código recompilado, sino del método: esa comparación mide la precisión del tipo, no la "
        "corrección del reparto. Con la tolerancia derivada para `float` pasa. La regla que sale de aquí es "
        "la que gobierna todo el laboratorio: la referencia se compila en el mismo tipo que las versiones "
        "que se verifican.")
    m.h3("Exacto frente a aproximado: la predicción contrastada")
    ok_omp_mpi = all((x["delta"] == 0 and x["err"] == 0) for t in tab.values() for x in t
                     if x["etiqueta"].startswith(("OpenMP", "MPI")))
    gpu0 = [x for x in tab.get(0, []) if x["etiqueta"].startswith("GPU")]
    m.p("El campo salió como predijimos: bit a bit idéntico en OpenMP y MPI con cualquier número de "
        "trabajadores, en los dos modos, y también en la GPU en el modo 0"
        + (f" (Δ = {sci(gpu0[0]['delta'])})" if gpu0 else "")
        + ". En la GPU en el modo 1 aparecen diferencias de unos pocos escalones con las dos exponenciales. "
          "Con la precisa hay menos casillas distintas, porque desaparece el efecto de las FMA, pero la "
          "mayor diferencia es la misma: el `expf` de CUDA y el de glibc tienen errores de menos de 2 ulp, "
          "pero no redondean igual, y basta un ulp distinto en una conductividad para que la casilla cambie.")
    if ok_omp_mpi:
        m.p("La sorpresa fue la firma: también salió **idéntica** en OpenMP y MPI, cuando esperábamos "
            "diferencias en los últimos dígitos. La suma tiene una explicación exacta: todos los valores del "
            "campo están entre 16 y 128 y son `float`, así que son múltiplos de 2⁻¹⁹; la suma de un millón de "
            "ellos es menor que 2²⁷, y un número menor que 2²⁷ con resolución 2⁻¹⁹ cabe en 46 bits, menos que "
            "los 53 de la mantisa de `double`. Ninguna suma parcial redondea, y una suma sin redondeo no "
            "depende del orden. El máximo tampoco depende del orden. La norma sí podría redondear (un cuadrado "
            "necesita 48 bits), pero casi todas las casillas valen exactamente 20 y sus cuadrados son enteros, "
            "y las que no valen 20 están en las primeras filas, que suma casi siempre el mismo trabajador en "
            "el mismo orden. Es una propiedad de este caso de prueba y no una garantía, y por eso la "
            "tolerancia de la firma sigue siendo relativa y no cero. Lo que demuestra este resultado es que "
            "la firma global de MPI cuenta cada fila exactamente una vez: si contara un halo, la suma "
            "cambiaría en unos 20 · 1024 ≈ 2·10⁴, un error relativo de 10⁻³.")
    m.h3("El reparto que no divide y la repetibilidad")
    m.p("Con N = 1000 hay 998 filas interiores; entre 7 procesos tocan a 142 con resto 4, y los cuatro "
        "primeros procesos se llevan 143. Con N = 1001 hay 999 filas entre 6 procesos: 166 con resto 3. Es "
        "donde vive el error de índices por uno (una fila sin calcular o calculada dos veces), y en los dos "
        "casos el campo sale idéntico al de la referencia en las dos variantes de MPI y en OpenMP.")
    distintas = sum(x["firmas_distintas"] > 1 for x in rp)
    m.p("Cinco ejecuciones de la misma configuración dan "
        + ("siempre la misma firma en las cuatro versiones. "
           if distintas == 0 else f"firmas distintas en {distintas} versión(es). ")
        + "Si cambiara, el programa no sería determinista: lo normal sería una condición de carrera (dos "
          "hilos que escriben la misma casilla, o un halo que se lee antes de que llegue el mensaje), una "
          "reducción con un orden que depende del planificador (por ejemplo, `schedule(dynamic)` en la "
          "firma) o memoria sin inicializar. En los tres casos la verificación de un solo día no bastaría, y "
          "por eso la repetimos.")
    m.h2("2.5 Conclusiones")
    m.lista([
        "Las tres versiones verifican contra la referencia en `float` con N = 1024 y 512 iteraciones en los "
        "dos modos: OpenMP, MPI y la GPU en el modo 0, bit a bit; la GPU en el modo 1, con Δ de unos pocos "
        "escalones del tipo, muy por debajo de la tolerancia.",
        "La tolerancia (10⁻³ grados en el campo y 10⁻⁵ relativo en la firma) se deriva del épsilon de `float` "
        "y es seis órdenes mayor que la del Laboratorio 1; comparar contra una referencia en `double` falla "
        "por método, no por el programa.",
        "Los repartos que no dividen y las ejecuciones repetidas no cambian el resultado.",
        "La firma idéntica en OpenMP y MPI tiene explicación: la suma de valores `float` en `double` es "
        "exacta en este rango; no la presentamos como garantía general.",
    ])


def dmax_mala(mala):
    return max((f["delta_max"] for f in mala), default=None)
