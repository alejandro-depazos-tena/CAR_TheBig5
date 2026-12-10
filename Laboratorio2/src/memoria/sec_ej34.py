"""Memoria · Ejercicios 3 (MPI) y 4 (CUDA)."""

import math

from comun import L2, RES, A, num, pct, sci, aprox, bloque_orden, gpu_info


def _serie(com, N, iters, modo, variante):
    return sorted([f for f in com if f["N"] == N and f["iters"] == iters and f["modo"] == modo
                   and f["variante"] == variante], key=lambda f: f["procesos"])


def _p_cruce_2d(N, pp):
    """Menor P (potencia de 2 o 12) a partir del cual el modelo 2D comunica en menos tiempo."""
    for x in A.ej3_modelo_1d_2d(N, pp):
        if x["t_2d_us"] < x["t_1d_us"]:
            return x["P"], x
    return None, None


def ejercicio3(m):
    com = A.ej3_comunicacion()
    pp = A.ej3_pingpong()
    m.h1("3. Ejercicio 3")
    m.h2("3.1 Objetivo del ejercicio")
    m.p("El objetivo es resolver el problema con procesos que no comparten memoria. Cada proceso se queda con "
        "una banda de filas y, para calcular la primera y la última, necesita la fila de su vecino, que vive "
        "en otro espacio de direcciones y le llega por mensaje en cada iteración.")
    m.lista([
        "Reparto 1D por bandas de filas, equilibrado cuando N − 2 no es múltiplo de P.",
        "Dos filas fantasma por proceso e intercambio de halos en cada iteración, sin interbloqueos y con los "
        "extremos tratados con `MPI_PROC_NULL`.",
        "Firma global reduciendo las firmas locales, contando cada fila una sola vez.",
        "Medir la fracción del tiempo en comunicación para P = 1, 2, 4, 8 y 12 con N = 2048 y con N = 8192.",
        "Defender la descomposición 1D frente a la 2D, y medir una variante que solapa cálculo y comunicación.",
    ])
    m.h2("3.2 Código")
    m.p("**El reparto.** Las filas que se calculan son las M = N − 2 interiores. Con base = ⌊M / P⌋ y "
        "resto = M mód P, el proceso r recibe nloc(r) = base + 1 filas si r < resto y base si no, y su "
        "primera fila global es ini(r) = 1 + r · base + min(r, resto). Así la diferencia entre el proceso "
        "más cargado y el menos cargado es como mucho una fila; dar el resto entero al último proceso lo "
        "cargaría con hasta P − 1 filas de más, y como hay una sincronización por iteración todos esperarían "
        "por él.")
    m.p("**Los halos.** Cada proceso reserva nloc + 2 filas: la 0 y la nloc + 1 son las fantasma. "
        "`intercambia` hace dos `MPI_Sendrecv`: en la primera fase cada proceso envía su primera fila al "
        "vecino de arriba y recibe en su fantasma inferior la que sube del de abajo; en la segunda, al revés. "
        "Los extremos usan `MPI_PROC_NULL` como vecino: el envío y la recepción con ese rango no hacen nada, "
        "así que las filas fantasma del primer y del último proceso conservan el borde de la placa (que es "
        "justo la condición de contorno) sin ningún condicional en el bucle.")
    m.p("**Por qué no puede interbloquearse.** `MPI_Sendrecv` empareja el envío y la recepción en una sola "
        "llamada y la biblioteca los progresa a la vez, así que ningún proceso queda bloqueado en un envío "
        "esperando a que el otro llegue a su recepción. Además las dos fases van en la misma dirección para "
        "todos (primero todos hacia arriba, luego todos hacia abajo), de modo que la cadena de dependencias "
        "empieza siempre en un extremo con `MPI_PROC_NULL` y no hay ciclos. Con `MPI_Send` y `MPI_Recv` "
        "bloqueantes y todos enviando primero, el programa se colgaría en cuanto el mensaje (una fila de 8 o "
        "32 KiB) superara el umbral del protocolo de envío inmediato.")
    m.p("**La firma y el tiempo.** Cada proceso firma solo sus filas propias (de la 1 a la nloc, nunca los "
        "halos) y se combinan con `MPI_Reduce`: suma de sumas y de sumas de cuadrados, y máximo de máximos. "
        "El cronómetro arranca tras una `MPI_Barrier` y el tiempo publicado es el máximo entre procesos "
        "(`MPI_Allreduce` con `MPI_MAX`). La instrumentación acumula en cada proceso el tiempo que pasa dentro "
        "de `intercambia`, que incluye la espera a que el vecino llegue; se publica la media entre procesos "
        "como «tiempo de comunicación» y su cociente con el tiempo total como fracción.")
    m.p("**La variante con solape** (reto del ejercicio) lanza los dos `MPI_Irecv` y los dos `MPI_Isend`, "
        "calcula mientras viajan los mensajes las filas 2 a nloc − 1, que no tocan el halo, espera con "
        "`MPI_Waitall` y calcula al final la primera y la última fila. La misma fuente compilada con "
        "`-fopenmp` es la versión híbrida del reto (bloques `#ifdef _OPENMP`).")
    m.h3("Programa termo_mpi.c")
    m.codigo(L2 / "src" / "ejercicio3" / "termo_mpi.c")
    m.h3("Programa pingpong.c")
    m.p("Mide el tiempo de ida de un mensaje entre dos procesos para tamaños de 4 B a 4 MiB. Sirve para "
        "saber cuánto cuesta de verdad enviar una fila, y separar ese coste del tiempo de espera.")
    m.codigo(L2 / "src" / "ejercicio3" / "pingpong.c")
    m.h3("Script de medida: scripts/ejecutar_ej3.sh")
    m.codigo(L2 / "scripts" / "ejecutar_ej3.sh")

    m.h2("3.3 Resultados")
    m.h3("La fracción de tiempo en comunicación")
    filas = []
    for N, it, mo in ((2048, 300, 0), (8192, 100, 0), (2048, 50, 1)):
        bl = _serie(com, N, it, mo, "bloqueante")
        so = {f["procesos"]: f for f in _serie(com, N, it, mo, "solape")}
        for f in bl:
            s = so.get(f["procesos"])
            msg = 2 * A.t_mensaje_us(4 * N, pp) if pp and f["procesos"] > 1 else 0.0
            filas.append([f"{N}, modo {mo}", f["procesos"], num(f["t_min_s"], 3), num(f["t_comm_s"], 3),
                          f"**{pct(100 * f['frac_comm'])}**", num(f["t_comm_iter_us"], 1), num(msg, 1),
                          num(f["speedup"], 2), pct(100 * s["frac_comm"]) if s else "—",
                          num(f["t_min_s"] / s["t_min_s"], 2) if s else "—"])
    m.tabla(["N, modo", "P", "t (s)", "t comm (s)", "% comm", "µs comm / iter.", "µs mensajes / iter.",
             "S (vs P = 1)", "% comm solape", "t bloq. / t solape"], filas,
            pie="Fracción del tiempo en el intercambio de halos (media entre procesos, incluye la espera), "
                "coste de los dos mensajes por iteración según el ping-pong, speedup frente a MPI con un "
                "proceso, y la variante con solape", clave="comm",
            anchos=[1.5, 0.6, 1.0, 1.0, 1.0, 1.1, 1.1, 1.0, 1.1, 1.1], tam=16)
    m.figura(RES / "ejercicio3" / "comunicacion.png",
             "Fracción del tiempo en el intercambio de halos y speedup de MPI frente a P. Lo que hay que mirar: "
             "con N = 8192 la fracción es menor que con N = 2048 para el mismo P", clave="comm")
    m.figura(RES / "ejercicio3" / "calculo_y_comunicacion.png",
             "Tiempo por iteración repartido entre cálculo e intercambio (variante bloqueante, modo 0)",
             clave="desglose")
    if pp:
        m.h3("El coste real de un mensaje")
        m.figura(RES / "ejercicio3" / "pingpong_1d_2d.png",
                 "Tiempo de ida de un mensaje entre dos procesos (izquierda) y volumen de halo por proceso e "
                 "iteración en 1D y 2D (derecha). Lo que hay que mirar: enviar una fila cuesta microsegundos",
                 clave="pingpong")
        m.salida(bloque_orden("ejercicio3/salida_ej3.txt", r"pingpong"),
                 pie="Salida del ping-pong entre dos procesos MPI en la misma máquina", clave="pingpongsal")

    m.h2("3.4 Análisis y justificación")
    b2 = {f["procesos"]: f for f in _serie(com, 2048, 300, 0, "bloqueante")}
    b8 = {f["procesos"]: f for f in _serie(com, 8192, 100, 0, "bloqueante")}
    m.h3("El efecto del tamaño: superficie frente a volumen")
    if b2 and b8:
        ps = [p for p in (2, 4, 8, 12) if p in b2 and p in b8]
        baja = sum(b8[p]["frac_comm"] < b2[p]["frac_comm"] for p in ps)
        m.p("Por cada iteración, un proceso calcula unas N² / P casillas (su volumen) y envía y recibe dos "
            "filas de N valores (su superficie). El cociente comunicación / cálculo crece como 2P / N: al "
            "cuadruplicar N el volumen se multiplica por 16 y la superficie solo por 4, y la fracción de "
            "comunicación debe bajar. Es lo que medimos: con N = 8192 la fracción es menor que con N = 2048 "
            f"en {baja} de los {len(ps)} valores de P > 1"
            + (f" (con 12 procesos, {pct(100 * b8[12]['frac_comm'])} frente a {pct(100 * b2[12]['frac_comm'])})"
               if 12 in b2 and 12 in b8 else "") + ".")
    if pp and b2:
        p12 = b2.get(12) or b2[max(b2)]
        msg = 2 * A.t_mensaje_us(4 * 2048, pp)
        m.p(f"La tabla esconde un matiz importante. Según el ping-pong, enviar una fila de N = 2048 (8 KiB) "
            f"cuesta {num(A.t_mensaje_us(8192, pp), 1)} µs, así que los dos mensajes de una iteración deberían "
            f"costar unos {num(msg, 1)} µs. Con {p12['procesos']} procesos medimos {num(p12['t_comm_iter_us'], 0)} µs "
            f"por iteración dentro del intercambio: {num(p12['t_comm_iter_us'] / msg, 0)} veces más. Casi todo ese "
            "tiempo no es transferencia "
            "sino **espera**: el proceso que termina antes su banda se queda en el `MPI_Sendrecv` hasta que llega "
            "el vecino. En esta máquina los procesos no avanzan al mismo ritmo, porque unos caen en núcleos P y "
            "otros en núcleos E, dos procesos pueden compartir un núcleo P con hiperhilo, y los doce compiten por "
            "el mismo bus de memoria y con Windows por debajo de WSL. Con una sincronización por iteración, "
            "cualquier desequilibrio se convierte en espera, y la instrumentación la cuenta como comunicación."
            + (f" Por eso la fracción es pequeña con 2 procesos ({pct(100 * b2[2]['frac_comm'])}) y salta al "
               f"{pct(100 * min(b2[p]['frac_comm'] for p in b2 if p >= 4), 0)}–"
               f"{pct(100 * max(b2[p]['frac_comm'] for p in b2 if p >= 4), 0)} con 4 o más, cuando ya conviven "
               "procesos de velocidades distintas." if 2 in b2 and any(p >= 4 for p in b2) else ""))
        u1 = {f["procesos"]: f for f in _serie(com, 2048, 50, 1, "bloqueante")}
        if 2 in u1 and 4 in u1 and u1[4]["speedup"] < u1[2]["speedup"]:
            m.p(f"El caso más claro es el modo 1 con 4 procesos: el {pct(100 * u1[4]['frac_comm'], 0)} del tiempo se "
                f"va en el intercambio y el programa tarda más que con 2 procesos ({num(u1[4]['t_min_s'], 3)} s "
                f"frente a {num(u1[2]['t_min_s'], 3)} s). Con 2 procesos cada uno puede tener un núcleo P para él "
                "solo; con 4, o bien dos caen en núcleos E, que calculan las exponenciales más despacio, o bien "
                "comparten núcleo P por hiperhilo. En los dos casos unos procesos van más lentos que otros, y los "
                "rápidos los esperan en cada iteración.")
    m.h3("Bandas frente a bloques: las cuatro piezas de la decisión")
    if pp:
        pc2, x2 = _p_cruce_2d(2048, pp)
        pc8, x8 = _p_cruce_2d(8192, pp)
    else:
        pc2 = pc8 = None
    m.p("En 1D cada proceso intercambia dos filas completas, 2N valores, sea cual sea P. En 2D, con una "
        "rejilla de √P × √P bloques, intercambia cuatro lados de N / √P valores: 4N / √P. El volumen por "
        "proceso es menor en 2D cuando 4 / √P < 2, es decir, **a partir de P = 4**, y la ventaja crece con P. "
        "Pero en 2D se envían cuatro mensajes en lugar de dos (el doble de latencia) y las columnas no son "
        "contiguas en memoria, así que hay que empaquetarlas o usar un tipo derivado.")
    if pc2 or pc8:
        m.p("Con la latencia y el ancho de banda que mide nuestro ping-pong, el modelo de tiempo "
            "t = mensajes · α + bytes / β da que la 2D empezaría a comunicar en menos tiempo que la 1D "
            + (f"a partir de P ≈ {pc2} con N = 2048" if pc2 else "") + (" y " if pc2 and pc8 else "")
            + (f"a partir de P ≈ {pc8} con N = 8192" if pc8 else "")
            + ", sin contar el coste de empaquetar las columnas.")
    m.tabla(["Pieza", "Nuestra respuesta"], [
        ["Decisión", "Descomposición 1D por bandas de filas, con reparto equilibrado y halos de una fila."],
        ["Alternativa descartada", "Descomposición 2D por bloques (√P × √P), con cuatro vecinos y halos de "
                                   "columna no contiguos."],
        ["Evidencia", "Con P ≤ 12 el volumen de halo apenas difiere (en 2D, 4N/√12 ≈ 1,15 N frente a 2N) y el "
                      "tiempo medido en el intercambio es casi todo espera, no transferencia: reducir bytes no "
                      "acortaría el intercambio. Las filas son contiguas: cada halo es un solo mensaje sin copias."],
        ["Coste", "El volumen por proceso no baja al añadir procesos (2N siempre), así que la fracción de "
                  "comunicación crece con P y la 1D deja de escalar antes que la 2D. Con varios nodos y decenas "
                  "de procesos la respuesta cambiaría a 2D."],
    ], pie="Defensa de la descomposición 1D", clave="piezas", anchos=[1.8, 8], alin="ll")
    m.h3("¿Gana el solape?")
    ganas, pierde, igual = [], [], []
    for N, it, mo in ((2048, 300, 0), (8192, 100, 0), (2048, 50, 1)):
        so = {f["procesos"]: f for f in _serie(com, N, it, mo, "solape")}
        for f in _serie(com, N, it, mo, "bloqueante"):
            s = so.get(f["procesos"])
            if not s or f["procesos"] == 1:
                continue
            r = f["t_min_s"] / s["t_min_s"]
            (ganas if r > 1.03 else pierde if r < 0.97 else igual).append((N, mo, f["procesos"], r))
    todos = ganas + pierde + igual

    def _resumen(lista, modo):
        sel = [g for g in lista if g[1] == modo]
        return len(sel), (max((g[3] for g in sel), default=None))
    n1, _ = _resumen(todos, 1)
    g1, mx1 = _resumen(ganas, 1)
    n0, _ = _resumen(todos, 0)
    g0, mx0 = _resumen(ganas, 0)
    p0, _ = _resumen(pierde, 0)
    m.p(f"De los {len(todos)} casos con P > 1, el solape gana más de un 3 % en {len(ganas)}, pierde más de un 3 % "
        f"en {len(pierde)} y queda dentro de ±3 % en {len(igual)}. Pero el reparto no es al azar: en el modo 1 "
        f"gana en {g1} de {n1} casos" + (f" (hasta {num(mx1, 2)}×)" if mx1 else "")
        + (f", y en el modo 0 no gana en ninguno de los {n0}" if g0 == 0 else f", y en el modo 0 gana en {g0} de {n0}")
        + (f" (pierde en {p0})" if p0 else "") + ".")
    m.p("La explicación no es que los mensajes viajen solos mientras se calcula: en una sola máquina Open MPI "
        "transmite por memoria compartida y la copia la hace la propia CPU dentro de las llamadas de MPI, sin "
        "una tarjeta de red que la haga por su cuenta. Lo que hace el solape es relajar la sincronización. "
        "Cada proceso publica sus filas de frontera al empezar la iteración y, mientras el vecino lento llega, "
        "calcula su interior en lugar de esperar parado en el `MPI_Sendrecv`. Eso sirve cuando el desequilibrio "
        "viene del cálculo, como en el modo 1, donde núcleos P y E evalúan las exponenciales a ritmos distintos. "
        "Apenas sirve en el modo 0, donde todos los procesos esperan al mismo bus de memoria y adelantar trabajo "
        "no lo hace más rápido. Con una red de verdad entre nodos, el solape escondería además la transferencia.")
    m.h2("3.5 Conclusiones")
    m.lista([
        "El reparto equilibrado deja como mucho una fila de diferencia entre procesos, y los halos con "
        "`MPI_Sendrecv` y `MPI_PROC_NULL` verifican bit a bit con cualquier P, también cuando N − 2 no es "
        "múltiplo de P.",
        "La fracción de comunicación baja al pasar de N = 2048 a N = 8192, como predice el argumento de "
        "superficie frente a volumen.",
        "En esta máquina el «tiempo de comunicación» es sobre todo espera por desequilibrio entre procesos "
        "(núcleos P y E, hiperhilo): los mensajes cuestan microsegundos según el ping-pong, y la espera aparece "
        "en cuanto hay 4 procesos o más.",
        "El solape relaja esa sincronización: gana cuando el desequilibrio viene del cálculo (modo 1) y apenas "
        "cambia nada cuando todos esperan a la memoria (modo 0).",
        "La 1D es la decisión adecuada para P ≤ 12 en un solo nodo; su coste es que el volumen de halo no "
        "baja con P, y con muchos procesos la 2D sería mejor.",
    ])


def ejercicio4(m):
    g = gpu_info()
    f0 = A.ej4_fases("media", 0)
    f1 = A.ej4_fases("exp_rapida", 1)
    f1p = A.ej4_fases("exp_precisa", 1)
    ffij = {f["N"]: f for f in A.ej4_fases("media+fijada", 0)}
    lz = A.ej4_lanzamiento()
    bl = A.ej4_bloques()
    m.h1("4. Ejercicio 4")
    m.h2("4.1 Objetivo del ejercicio")
    m.p(f"El objetivo es llevar el cálculo a la GPU del portátil, una {g['nombre']} (arquitectura Ampere, "
        f"{g['sm']} multiprocesadores, 4 GiB de memoria con un bus de {g['bus']} bits y un pico teórico de "
        f"{num(g['pico'], 1)} GB/s), y medir con honestidad cuánto se gana, contando las transferencias.")
    m.lista([
        "Un kernel de una hebra por casilla con los dos modos y las T iteraciones enteras en la GPU, "
        "intercambiando punteros; comprobación de errores en todas las llamadas.",
        "Las tres fases (subida, cálculo y bajada) cronometradas por separado con eventos para N de 512 a "
        "8192 (y menores), con el porcentaje de la transferencia.",
        "El barrido de la geometría del bloque, el coste de lanzar un kernel y el punto de cruce con la CPU.",
        "Declarar qué exponencial se usa en el modo 1 y qué implica para la comparación.",
    ])
    m.h2("4.2 Código")
    m.p("**El kernel.** Cada hebra calcula su casilla (i, j) a partir de `blockIdx` y `threadIdx`, con "
        "`threadIdx.x` a lo largo de las columnas: hebras consecutivas de un warp leen casillas consecutivas "
        "de una fila. Las hebras que caen en el borde o fuera de la malla no hacen nada. El modo y el tipo de "
        "exponencial son parámetros de plantilla, así que el compilador genera un kernel sin ramas para cada "
        "caso. El bucle de iteraciones está en el anfitrión: lanza un kernel por iteración e intercambia los "
        "punteros de las dos mallas de la GPU, sin bajar nada hasta el final.")
    m.p("**La medida.** Cuatro eventos delimitan las tres fases: subida (la copia de la condición inicial al "
        "dispositivo y su copia a la segunda malla, que necesita los bordes), cálculo (los T lanzamientos) y "
        "bajada. Cada repetición vuelve a subir la condición inicial desde un vector del anfitrión, `h_ini`, "
        "que nunca se sobrescribe; el resultado baja a otro vector. Así se evita la trampa del arnés que "
        "miente: si se bajara sobre el mismo vector que se sube, la segunda repetición empezaría donde acabó "
        "la primera. Todas las llamadas pasan por `CUDA_CHECK`, y tras cada lanzamiento se comprueba "
        "`cudaGetLastError`.")
    m.p("**Las dos exponenciales.** `exp=rapida` usa `__expf`, que se evalúa en la unidad de funciones "
        "especiales con un error de unos pocos ulp, y deja que nvcc funda productos y sumas en FMA (lo hace "
        "por defecto). `exp=precisa` usa `expf` de CUDA (error máximo de 2 ulp) y escribe los productos y "
        "las sumas con `__fmul_rn` y `__fadd_rn`, que el compilador no puede fundir, para que el redondeo sea "
        "el mismo que en la CPU compilada con `-ffp-contract=off`.")
    m.h3("Programa termo_cuda.cu")
    m.codigo(L2 / "src" / "ejercicio4" / "termo_cuda.cu")
    m.h3("Script de medida: scripts/ejecutar_ej4.sh")
    m.codigo(L2 / "scripts" / "ejecutar_ej4.sh")

    m.h2("4.3 Resultados")
    m.salida(bloque_orden("ejercicio4/salida_ej4.txt", r"termo_cuda 4096 200 0 reps=\d+$", 150),
             pie="Salida de la versión CUDA con N = 4096 en el modo 0: la GPU y las tres fases", clave="cudasal")
    m.h3("Las tres fases por separado")
    m.tabla(["N", "Subida (ms)", "Cálculo (ms)", "Bajada (ms)", "Total (ms)", "% transferencia",
             "µs / iteración", "GB/s del kernel"],
            [[f["N"], num(f["t_subida_s"] * 1e3, 3), num(f["t_calculo_s"] * 1e3, 3), num(f["t_bajada_s"] * 1e3, 3),
              num(f["total"] * 1e3, 3), f"**{pct(f['pct_transf'])}**", num(f["us_iter"], 1),
              num(f["gbs_kernel"], 1)] for f in f0],
            pie="Las tres fases de la GPU en el modo 0 (200 iteraciones, bloque 32 × 8, memoria del anfitrión "
                "paginable). GB/s del kernel con 8 B por casilla", clave="fases0")
    m.figura(RES / "ejercicio4" / "fases.png",
             "Reparto del tiempo de la GPU entre subida, cálculo y bajada (izquierda) y las tres fases en "
             "escala logarítmica (derecha). Lo que hay que mirar: con mallas grandes el porcentaje de "
             "transferencia se estabiliza en lugar de desaparecer, porque con T fijo el cálculo y la "
             "transferencia crecen los dos como N²", clave="fases")
    if ffij:
        filas = []
        for f in f0:
            q = ffij.get(f["N"])
            if q:
                filas.append([f["N"], num(f["t_subida_s"] * 1e3, 2), num(q["t_subida_s"] * 1e3, 2),
                              num(f["t_bajada_s"] * 1e3, 2), num(q["t_bajada_s"] * 1e3, 2),
                              pct(f["pct_transf"]), pct(q["pct_transf"])])
        m.tabla(["N", "Subida paginable", "Subida fijada", "Bajada paginable", "Bajada fijada",
                 "% transf. paginable", "% transf. fijada"], filas,
                pie="Memoria del anfitrión paginable frente a fijada (cudaMallocHost), en ms", clave="fijada")
    if f1:
        pr = {f["N"]: f for f in f1p}
        m.tabla(["N", "Cálculo rápida (ms)", "Cálculo precisa (ms)", "µs/iter. rápida", "µs/iter. precisa",
                 "µs/iter. modo 0", "% transf. rápida"],
                [[f["N"], num(f["t_calculo_s"] * 1e3, 3), num(pr[f["N"]]["t_calculo_s"] * 1e3, 3) if f["N"] in pr else "—",
                  num(f["us_iter"], 1), num(pr[f["N"]]["us_iter"], 1) if f["N"] in pr else "—",
                  num(next((z["us_iter"] for z in f0 if z["N"] == f["N"]), None), 1), pct(f["pct_transf"])]
                 for f in f1],
                pie="El modo 1 en la GPU (50 iteraciones) con las dos exponenciales, y el coste por iteración "
                    "del modo 0 al lado", clave="fases1")

    m.h3("La geometría del bloque")
    b0 = [b for b in bl if b["modo"] == 0]
    b1 = {(b["bx"], b["by"]): b for b in bl if b["modo"] == 1}
    m.tabla(["Bloque (ancho × alto)", "Hebras", "µs / iter. modo 0", "GB/s modo 0", "Relativo a 32 × 8",
             "µs / iter. modo 1"],
            [[f"{b['bx']} × {b['by']}", b["bx"] * b["by"], num(b["us_iter"], 1), num(b["gbs"], 1),
              num(b["rel"], 2), num(b1[(b["bx"], b["by"])]["us_iter"], 1) if (b["bx"], b["by"]) in b1 else "—"]
             for b in b0],
            pie="Barrido de la geometría del bloque con N = 4096 (modo 0, 200 iteraciones; modo 1, 50)",
            clave="bloques", alin="lrrrrr")
    m.figura(RES / "ejercicio4" / "bloques.png",
             "Tiempo por iteración según la geometría del bloque. Lo que hay que mirar: el tiempo solo se "
             "dispara cuando el ancho baja de 4 hebras", clave="bloques")

    m.h3("El coste de lanzar")
    m.figura(RES / "ejercicio4" / "coste_lanzamiento.png",
             "Tiempo de cálculo por iteración frente a N y coste de lanzar un kernel vacío. Lo que hay que "
             "mirar: con mallas pequeñas la curva es plana, porque cada iteración cuesta lo que cuesta lanzar",
             clave="lanzamiento")
    m.h3("El punto de cruce")
    m.figura(RES / "ejercicio4" / "punto_de_cruce.png",
             "Tiempo frente a N de la CPU (secuencial y OpenMP con su mejor número de hilos) y de la GPU con y "
             "sin transferencias. Lo que hay que mirar: el cruce se calcula con la curva de la GPU con "
             "transferencias, no con la del kernel", clave="cruce")
    b7 = A.ej7_barrido()
    cruces = {}
    for mo, d in b7.items():
        fs = [f for f in d["filas"] if f["gpu"] and f["seq"] and f["omp"]]
        ns = [f["N"] for f in fs]
        cruces[mo] = {ref: A.cruce(ns, [f[ref] for f in fs], [f["gpu"] for f in fs]) for ref in ("seq", "omp")}
        cruces[mo]["cpu"] = A.cruce(ns, [min(f["seq"], f["omp"], f["mpi"] or 1e9) for f in fs],
                                    [f["gpu"] for f in fs])
        cruces[mo]["hilos"] = d["hilos"]
        cruces[mo]["ns"] = ns
        cruces[mo]["filas"] = fs
    filas = []
    for mo, c in cruces.items():
        for ref, nom in (("seq", "secuencial"), ("omp", f"OpenMP ({c['hilos']} hilos)"),
                         ("cpu", "la más rápida de las versiones de CPU en cada N")):
            v = c[ref]
            txt = ("ya con el menor N" if v and v <= c["ns"][0] else
                   (f"N ≈ {aprox(v)}" if v else "no se alcanza"))
            filas.append([mo, nom, f"**{txt}**" if ref == "cpu" else txt])
    m.tabla(["Modo", "Frente a", "La GPU con transferencias gana a partir de"], filas,
            pie="Punto de cruce de la GPU: tamaño a partir del cual gana en todas las mallas mayores medidas "
                "(interpolado en escala logarítmica)", clave="cruce", anchos=[1, 3.6, 3.6], alin="cll")

    m.h2("4.4 Análisis y justificación")
    m.h3("Transferencia frente a cálculo")
    if f0:
        gr = f0[-1]
        m.p(f"Con N = {gr['N']} y 200 iteraciones la transferencia es el {pct(gr['pct_transf'])} del tiempo "
            f"total de la GPU: {num((gr['t_subida_s'] + gr['t_bajada_s']) * 1e3, 1)} ms de subida y bajada frente "
            f"a {num(gr['t_calculo_s'] * 1e3, 1)} ms de cálculo. Con T fijo, el cálculo y la transferencia crecen los "
            "dos como N², y por eso el porcentaje no tiende a cero al crecer la malla sino a un valor fijo, que "
            "depende del número de iteraciones y de la razón entre los dos anchos de banda.")
        sub, baj = lz.get("pcie_subida_paginable"), lz.get("pcie_bajada_paginable")
        if sub and baj:
            ns_tr = 4 / sub + 4 / baj
            ns_k = 200 * 8 / gr["gbs_kernel"]
            m.p(f"Lo podemos predecir. Cada casilla sube y baja una vez (4 B a {num(sub, 2)} GB/s y 4 B a "
                f"{num(baj, 2)} GB/s según la prueba de PCIe: {num(ns_tr, 2)} ns) y el kernel la toca 200 veces a "
                f"8 B por casilla y {num(gr['gbs_kernel'], 1)} GB/s ({num(ns_k, 1)} ns). La transferencia debería "
                f"ser el {pct(100 * ns_tr / (ns_tr + ns_k))} del total, y medimos el {pct(gr['pct_transf'])}. Con "
                "mallas pequeñas el porcentaje es algo mayor y más irregular por otro motivo: el cálculo está "
                "dominado por el coste fijo de lanzar 200 kernels, y las copias pequeñas pagan su propia latencia.")
        m.p("Si se presentara solo el tiempo del kernel como «el tiempo de la GPU», con "
            f"N = {gr['N']} la ventaja quedaría inflada un {pct(100 * gr['total'] / gr['t_calculo_s'] - 100, 0)} "
            "en el modo 0, y bastante más en el modo 1, donde con 50 iteraciones la transferencia pesa "
            + (f"el {pct(f1[-1]['pct_transf'])}." if f1 else "más."))
    if ffij and f0:
        q = ffij.get(f0[-1]["N"])
        if q:
            sf, bf = lz.get("pcie_subida_fijada"), lz.get("pcie_bajada_fijada")
            sp, bp = lz.get("pcie_subida_paginable"), lz.get("pcie_bajada_paginable")
            m.p(f"Con memoria fijada (`cudaMallocHost`), la subida pasa de {num(f0[-1]['t_subida_s'] * 1e3, 1)} a "
                f"{num(q['t_subida_s'] * 1e3, 1)} ms y la bajada de {num(f0[-1]['t_bajada_s'] * 1e3, 1)} a "
                f"{num(q['t_bajada_s'] * 1e3, 1)} ms con N = {q['N']}: apenas cambia nada"
                + (f", y la prueba de PCIe da lo mismo ({num(sp, 2)} frente a {num(sf, 2)} GB/s de subida y "
                   f"{num(bp, 2)} frente a {num(bf, 2)} de bajada)" if sf and sp else "")
                + ". La teoría dice que la fijada debería ganar, porque con memoria paginable el controlador tiene "
                  "que copiar los datos a un búfer intermedio fijado antes de que la GPU los lea por DMA. En nuestra "
                  "máquina no gana porque el cuello de botella es el enlace PCIe de esta GPU de portátil, que se "
                  "queda en unos 6 GB/s: el controlador copia por trozos y la copia intermedia, que la CPU hace a "
                  "decenas de GB/s, se solapa con la transferencia por el enlace. La comparación de los "
                  "ejercicios 4 y 7 usa la memoria paginable, que es la que usaría un programa normal.")
    m.h3("Por qué el ancho del bloque importa más que el alto")
    ref = next((b for b in b0 if b["bx"] == 32 and b["by"] == 8), None)
    peor = max(b0, key=lambda b: b["us_iter"]) if b0 else None
    anchos8 = [b for b in b0 if b["bx"] >= 8]
    if ref and peor:
        m.p("Las hebras de un warp son 32 consecutivas en `threadIdx.x`. Con un bloque de ancho 32, un warp "
            "lee 32 `float` contiguos de una fila: 128 B que la memoria sirve como cuatro sectores de 32 B "
            "completos, sin desperdicio. Si el bloque es más estrecho, el warp se reparte entre varias filas: "
            "con ancho 8, cuatro filas y 32 B de cada una; con ancho 1, 32 filas y un solo `float` de cada "
            "una. El alto, en cambio, solo decide cuántas filas tiene el bloque, y no cambia cómo lee un warp.")
        estrechos = [b for b in b0 if b["bx"] < 4]
        anchos4 = [b for b in b0 if b["bx"] >= 4]
        b3232 = next((b for b in b0 if b["bx"] == 32 and b["by"] == 32), None)
        m.p(f"Lo que medimos matiza la regla del enunciado. Todos los bloques con ancho ≥ 4 quedan entre "
            f"{num(min(b['rel'] for b in anchos4), 2)} y {num(max(b['rel'] for b in anchos4), 2)} veces el tiempo "
            "de 32 × 8, incluidos 16 × 16, 8 × 32 y 4 × 64, y el tiempo solo se dispara por debajo: "
            + ", ".join(f"{b['bx']} × {b['by']} tarda {num(b['rel'], 2)} veces más" for b in estrechos)
            + ". La memoria de la GPU sirve sectores de 32 B (8 `float`). Con ancho 4, un warp usa medio sector "
              "de cada fila, pero la otra mitad la necesita el bloque vecino, que se ejecuta a la vez y la "
              "encuentra en la L2: el tráfico con la memoria, que es lo que limita este kernel, no cambia. Lo que "
              "crece es el número de peticiones a la L1 y la L2: el doble con ancho 4, cuatro veces con ancho 2 y "
              "ocho con ancho 1. Mientras la L2 tenga margen sobre la memoria, no se nota; con ancho 2 y 1 ya no "
              "lo tiene y el tiempo crece casi en proporción.")
        if b3232 and b3232["rel"] > 1.03:
            m.p(f"El único bloque ancho que pierde algo es 32 × 32 ({num(b3232['rel'], 2)}×), y no por el acceso a "
                "memoria sino por la ocupación: con 1024 hebras por bloque solo cabe un bloque en cada "
                "multiprocesador, que admite 1536 hebras, así que un tercio de su capacidad queda sin usar y hay "
                "menos warps para esconder la latencia de la memoria.")
    m.h3("El coste de lanzar")
    lanz = lz.get("lanzamiento_encadenado")
    lanz_s = lz.get("lanzamiento_con_espera")
    if f0 and lanz:
        piso = min(f["us_iter"] for f in f0)
        deja = next((f["N"] for f in f0 if f["us_iter"] > 10 * lanz), None)
        m.p(f"Con la malla más pequeña cada iteración cuesta {num(f0[0]['us_iter'], 1)} µs y la curva es "
            f"casi plana hasta N = 256 (mínimo {num(piso, 1)} µs): ahí el kernel apenas hace trabajo y lo que se "
            "mide es el lanzamiento. Lo confirma la medida directa con un kernel vacío: "
            f"{num(lanz, 1)} µs por lanzamiento encadenado y {num(lanz_s, 1) if lanz_s else '—'} µs si se espera "
            "a cada uno. Son valores altos para una GPU, que en Linux nativo suele lanzar en unos pocos "
            "microsegundos: bajo WSL 2 cada lanzamiento atraviesa además la capa de virtualización de la GPU de "
            "Windows. El coste de lanzar deja de importar cuando el trabajo de una iteración lo supera con "
            "holgura"
            + (f": el cálculo por iteración pasa de diez veces el lanzamiento a partir de N = {deja}, y desde ahí "
               "el tiempo crece como N²." if deja else ", algo que en nuestro barrido no llega a ocurrir."))
    m.h3("El punto de cruce")
    for mo, c in cruces.items():
        fs = c["filas"]
        if not fs:
            continue
        gr = fs[-1]
        m.p(f"En el modo {mo}, la GPU con transferencias gana a la secuencial "
            + ("desde el menor tamaño medido" if c["seq"] and c["seq"] <= c["ns"][0] else
               (f"a partir de N ≈ {aprox(c['seq'])}" if c["seq"] else "en ningún tamaño medido"))
            + f" y a OpenMP con {c['hilos']} hilos "
            + ("desde el menor tamaño medido" if c["omp"] and c["omp"] <= c["ns"][0] else
               (f"a partir de N ≈ {aprox(c['omp'])}" if c["omp"] else "en ningún tamaño medido"))
            + f". Con N = {gr['N']} es {num(gr['seq'] / gr['gpu'], 1)} veces más rápida que la secuencial y "
              f"{num(gr['omp'] / gr['gpu'], 1)} veces más rápida que OpenMP, transferencias incluidas. "
            + ("Por debajo del cruce, la GPU pierde porque cada una de las iteraciones paga el lanzamiento y la "
               "malla cabe en las cachés de la CPU." if mo == 0 else
               "En el modo 1 el cruce llega mucho antes, porque cada casilla tiene mucho más cálculo y la CPU "
               "paga cuatro llamadas a `expf` por casilla."))
    m.h3("La honestidad del kernel en el modo 1")
    if f1 and f1p:
        a = f1[-1]
        b = next((z for z in f1p if z["N"] == a["N"]), None)
        tab = A.ej2_tabla_firmas().get(1, [])
        dr = next((x for x in tab if x["etiqueta"] == "GPU (exp rápida)"), None)
        dp = next((x for x in tab if x["etiqueta"] == "GPU (exp precisa)"), None)
        if dr and dp:
            ulp = dr["delta"] / 2 ** -17
            misma = abs(dr["delta"] - dp["delta"]) <= 1e-12
            m.p("Los resultados de la GPU en el modo 1 que comparamos con la CPU usan la **exponencial rápida** "
                "(`__expf`), que es la opción por defecto del programa. Con N = 1024 tras 512 iteraciones su "
                f"diferencia máxima con la referencia es {sci(dr['delta'])} grados"
                + (f", exactamente la misma que con la precisa: {num(ulp, 0)} ulp de un `float` entre 64 y 128, "
                   "donde está el valor que más se aleja. Donde sí se nota la diferencia es en el resto de la "
                   f"malla: con la rápida difieren {num(dr['distintas'], 0)} casillas y la suma se aleja "
                   f"{sci(dr['err_suma'])} en relativo; con la precisa, {num(dp['distintas'], 0)} casillas y "
                   f"{sci(dp['err_suma'])}." if misma else
                   f", frente a {sci(dp['delta'])} con la precisa.")
                + f" Las dos quedan unas {num(1e-3 / max(dr['delta'], dp['delta']), 0)} veces por debajo de la "
                  "tolerancia y son del mismo tamaño que la diferencia entre `float` y `double` (Ejercicio 1): "
                  "ninguna de las dos cambia el resultado físico. Que la precisa tampoco sea idéntica a la CPU "
                  "es lo esperado: `expf` de CUDA puede diferir en 1 o 2 ulp de la de glibc, y esa diferencia se "
                  "propaga por las iteraciones.")
        if b:
            m.p(f"La comparación con la CPU es justa por un motivo que medimos: con N = {a['N']}, el cálculo tarda "
                f"{num(a['t_calculo_s'] * 1e3, 1)} ms con la rápida y {num(b['t_calculo_s'] * 1e3, 1)} ms con la "
                "precisa, y cuesta lo mismo por iteración que el modo 0. Es decir, en la GPU el modo 1 sigue "
                "limitado por la memoria y la exponencial sale gratis con cualquiera de las dos funciones. Si "
                "la ventaja de la GPU dependiera de usar una exponencial menos exacta que la de la CPU, la "
                "comparación no sería justa; aquí no depende, y la versión precisa da los mismos tiempos.")
    m.h2("4.5 Conclusiones")
    c0, c1 = cruces.get(0, {}), cruces.get(1, {})

    def _desde(c):
        v = c.get("cpu")
        return "en ningún tamaño medido" if not v else (
            "desde la malla más pequeña" if v <= c["ns"][0] else f"a partir de N ≈ {aprox(v)}")
    m.lista([
        "El kernel de una hebra por casilla verifica en los dos modos y deja las T iteraciones en la GPU; la "
        "malla solo cruza el bus dos veces.",
        "Con T fijo las transferencias son una fracción estable del tiempo de la GPU (" +
        (f"{pct(f0[-1]['pct_transf'])} con N = {f0[-1]['N']} y 200 iteraciones" if f0 else "") +
        "), que se predice con los dos anchos de banda; publicar solo el kernel inflaría la ventaja. La memoria "
        "fijada no mejora nada en esta máquina, porque manda el enlace PCIe.",
        "El ancho del bloque solo importa por debajo de 4 hebras; de ahí para arriba todas las geometrías "
        "rinden casi igual, porque la L2 absorbe los sectores a medias. 32 × 32 pierde un poco por ocupación.",
        (f"Lanzar un kernel cuesta {num(lanz, 1)} µs bajo WSL 2, y con mallas pequeñas eso es casi todo el "
         "tiempo de cálculo." if lanz else "Con mallas pequeñas el coste de lanzar es casi todo el tiempo."),
        f"Frente a la versión de CPU más rápida en cada tamaño, la GPU con transferencias gana {_desde(c0)} en el modo 0 y "
        f"{_desde(c1)} en el modo 1; la exponencial rápida no cambia la conclusión.",
    ])
