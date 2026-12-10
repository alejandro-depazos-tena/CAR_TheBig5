"""Memoria · Ejercicio 7, reto híbrido, conclusiones finales, bibliografía y anexo."""

from comun import L2, RES, A, num, pct, sci, aprox, bloque_orden, gpu_info

NOMBRES = {"seq": "secuencial", "omp": "OpenMP", "mpi": "MPI", "gpu": "GPU"}

POR_QUE = {
    "seq": "Con mallas tan pequeñas el cálculo cabe en la L1/L2 y dura microsegundos: crear hilos, "
           "sincronizarlos o lanzar kernels cuesta más que el propio cálculo.",
    "omp": "La malla cabe en las cachés de la CPU y no hay que transferir nada; varios hilos aprovechan el "
           "ancho de banda de las cachés, que es mucho mayor que el de la memoria.",
    "mpi": "Con la malla en caché una iteración dura microsegundos, y ahí pesa la sincronización: cada "
           "proceso solo espera a sus dos vecinos, mientras que OpenMP reúne a todos los hilos en una "
           "barrera por iteración.",
    "gpu": "El ancho de banda de la GPU es varias veces el de la CPU (modo 0) y la exponencial va en "
           "hardware (modo 1); a partir de este tamaño el cálculo pesa más que las transferencias y los "
           "lanzamientos.",
}

DEPENDE = {
    "seq": "De que haya pocas iteraciones: el coste fijo de paralelizar es por iteración, así que no cambia "
           "con T.",
    "omp": "De que los datos ya estén en la CPU y de que la malla quepa en la L3 (12 MB: N ≲ 1200 en "
           "float); si los datos ya estuvieran en la GPU, el cruce se adelantaría.",
    "mpi": "De que el cálculo por iteración sea corto: con mallas grandes manda la memoria y MPI y OpenMP "
           "quedan cerca. Con varios nodos MPI sería, además, el único camino posible.",
    "gpu": "Del número de iteraciones por cada subida y bajada (con más, la GPU gana antes), de que los "
           "datos tengan que volver a la CPU y de que las dos mallas quepan en los 4 GiB de la GPU "
           "(N ≲ 23 000 en float).",
}


def _ganadores(filas):
    """Lista (N, ganador, t_ganador, segundo) por tamaño, con la GPU contada con transferencias."""
    out = []
    for f in filas:
        cands = {k: f[k] for k in ("seq", "omp", "mpi", "gpu") if f.get(k)}
        if not cands:
            continue
        orden = sorted(cands, key=cands.get)
        out.append((f["N"], orden[0], cands[orden[0]], orden[1] if len(orden) > 1 else None, cands))
    return out


def _rangos(gan):
    """Agrupa tamaños consecutivos con el mismo ganador."""
    rangos = []
    for N, g, _, _, _ in gan:
        if rangos and rangos[-1][2] == g:
            rangos[-1][1] = N
        else:
            rangos.append([N, N, g])
    return rangos


def datos_conclusion():
    b7 = A.ej7_barrido()
    fu = A.ej5_fuerte()
    res = {}
    for mo, d in b7.items():
        fs = [f for f in d["filas"] if f["gpu"] and f["seq"] and f["omp"]]
        ns = [f["N"] for f in fs]
        gr = fs[-1] if fs else None
        mejor_cpu = min(gr["omp"], gr["mpi"] or 1e9, gr["seq"]) if gr else None
        cpu = [min(f["seq"], f["omp"], f["mpi"] or 1e9) for f in fs]
        res[mo] = {"d": d, "fs": fs, "gan": _ganadores(d["filas"]),
                   "cruce_omp": A.cruce(ns, [f["omp"] for f in fs], [f["gpu"] for f in fs]) if fs else None,
                   "cruce_seq": A.cruce(ns, [f["seq"] for f in fs], [f["gpu"] for f in fs]) if fs else None,
                   "cruce_cpu": A.cruce(ns, cpu, [f["gpu"] for f in fs]) if fs else None,
                   "gr": gr, "ventaja": mejor_cpu / gr["gpu"] if gr else None,
                   "smax_omp": max((x["S"] for x in fu.get(("openmp", mo), [])), default=None),
                   "smax_mpi": max((x["S"] for x in fu.get(("mpi", mo), [])), default=None)}
    return res


def afirmacion():
    c = datos_conclusion()
    if 0 not in c or 1 not in c or not c[0]["gr"]:
        return ""
    def desde(x, ns):  # noqa: E301
        return "con cualquier tamaño medido" if x and x <= ns[0] else (f"desde N ≈ {aprox(x)}" if x else None)
    a0 = desde(c[0]["cruce_cpu"], [f["N"] for f in c[0]["fs"]])
    a1 = desde(c[1]["cruce_cpu"], [f["N"] for f in c[1]["fs"]])
    return (f"En nuestro portátil, la GPU con transferencias es el camino más rápido {a0 or 'solo en algún tamaño'} "
            f"en el modo 0 y {a1 or 'solo en algún tamaño'} en el modo 1 —con N = {c[0]['gr']['N']}, "
            f"{num(c[0]['ventaja'], 1)} y {num(c[1]['ventaja'], 1)} veces más rápida que la mejor versión de CPU—, "
            "mientras que en la CPU el modo 0 no pasa de un speedup de "
            f"{num(max(c[0]['smax_omp'] or 0, c[0]['smax_mpi'] or 0), 1)} con ningún número de hilos ni de "
            "procesos, porque está limitado por el ancho de banda de la memoria.")


def ejercicio7(m):
    c = datos_conclusion()
    g = gpu_info()
    m.h1("7. Ejercicio 7")
    m.h2("7.1 Objetivo del ejercicio")
    m.p("El último ejercicio junta todo para contestar la pregunta del laboratorio: qué camino conviene para "
        "este problema, con qué tamaño cambia la respuesta y por qué. Pide una gráfica con las cuatro "
        "versiones, una recomendación por tamaño y modo con su «depende de», los resultados que no nos "
        "favorecen, una autocrítica de la comparación y una frase de portada que pase la prueba de "
        "honestidad.")
    m.h2("7.2 Código")
    m.p("No hay programa nuevo: el barrido ejecuta las versiones de los ejercicios anteriores con N de 32 a "
        "8192 en los dos modos. Para OpenMP y MPI medimos 8 y 12 trabajadores, y en la gráfica usamos el que "
        "el Ejercicio 5 da como mejor en cada modo; la GPU sale de las fases del Ejercicio 4 (mismo N, mismas "
        "iteraciones y misma sesión), con las transferencias incluidas.")
    m.codigo(L2 / "scripts" / "ejecutar_ej7.sh")
    m.h2("7.3 Resultados")
    m.figura(RES / "ejercicio7" / "comparacion.png",
             "Tiempo frente a N de las cuatro versiones en los dos modos, en ejes logarítmicos (la GPU con "
             "transferencias). Lo que hay que mirar: dónde se cruzan las curvas de la CPU y de la GPU", clave="comp")
    for mo, x in c.items():
        d = x["d"]
        filas = []
        for f in d["filas"]:
            cand = {k: f[k] for k in ("seq", "omp", "mpi", "gpu") if f.get(k)}
            mejor = min(cand, key=cand.get) if cand else None
            fila = [f["N"]]
            for k in ("seq", "omp", "mpi", "gpu"):
                v = f.get(k)
                s = num(v * 1e3, 3) if v else "—"
                fila.append(f"**{s}**" if k == mejor else s)
            fila.append(num(f["gpu_kernel"] * 1e3, 3) if f.get("gpu_kernel") else "—")
            fila.append(NOMBRES.get(mejor, "—"))
            filas.append(fila)
        m.tabla(["N", "Secuencial", f"OpenMP ({d['hilos']} h.)", f"MPI ({d['procesos']} p.)", "GPU total",
                 "GPU solo kernel", "Más rápido"], filas,
                pie=f"Tiempos en ms del barrido en el modo {mo} ({d['iters']} iteraciones); en negrita, el más "
                    "rápido (la columna del kernel no compite)", clave=f"barrido{mo}", alin="rrrrrrl")

    m.h2("7.4 Análisis y justificación")
    m.h3("La recomendación")
    filas = []
    for mo, x in c.items():
        for a, b, gname in _rangos(x["gan"]):
            rango = f"N ≤ {b}" if a == x["gan"][0][0] else (f"N ≥ {a}" if b == x["gan"][-1][0] else f"{a} ≤ N ≤ {b}")
            filas.append([mo, rango, f"**{NOMBRES[gname]}**", POR_QUE[gname], DEPENDE[gname]])
    m.tabla(["Modo", "Tamaño", "Camino", "Por qué", "Depende de"], filas,
            pie="Recomendación por modo y tamaño de malla (con la GPU contando transferencias)",
            clave="recomendacion", anchos=[0.6, 1.4, 1.1, 3.6, 3.3], alin="clll" + "l", tam=16)
    m.p("Leída en conjunto: para mallas grandes la respuesta es la GPU en los dos modos, por razones "
        "distintas. En el modo 0 gana porque tiene más ancho de banda, y gana tanto como ese cociente. En el "
        "modo 1 gana por mucho más, porque en la GPU la exponencial sale gratis y en la CPU es lo que frena. "
        "Para mallas pequeñas gana la CPU: la secuencial cuando la iteración es tan corta que cualquier "
        "sincronización cuesta más que el cálculo, y MPI en el tramo intermedio, porque solo sincroniza "
        "vecinos. OpenMP no gana en ningún tamaño: con mallas pequeñas paga su barrera por iteración y con "
        "mallas grandes empata con MPI, porque entonces lo que decide es la memoria, no el modelo de "
        "programación.")
    m.h3("Lo que no nos favorece")
    sorpresas = []
    t6 = A.ej6_techos()
    if c.get(0) and c[0]["ventaja"]:
        sorpresas.append(
            f"**La ventaja de la GPU en el modo 0 es de {num(c[0]['ventaja'], 1)}×, no de 10×.** El enunciado "
            f"esperaba del orden de diez con malla grande. Nuestra GPU es una {g['nombre']} de portátil con un "
            f"bus de memoria de {g['bus']} bits ({num(g['pico'], 1)} GB/s teóricos), y su ancho de banda es solo "
            f"{num(t6['gpu_bw'] / t6['cpu_bw'], 1)} veces el de la CPU. Con 8 B por casilla en la GPU frente a 12 "
            f"en la CPU, el roofline del Ejercicio 6 predice {num(t6['gpu_bw'] / t6['cpu_bw'] * 12 / 8, 1)}×, muy "
            "cerca de lo medido: no es un fallo del kernel, que ya mueve lo mismo que una copia, sino del "
            "hardware.")
    if c.get(0) and c[0]["smax_omp"]:
        sorpresas.append(
            f"**En el modo 0, el mejor speedup de OpenMP es {num(c[0]['smax_omp'], 2)}** y añadir hilos a partir "
            "de unos pocos no mejora o empeora. Va en contra de la intuición de «más núcleos, más rápido», y es el "
            "resultado correcto para un problema limitado por memoria: el bus se satura con pocos hilos.")
    bl = A.ej4_bloques()
    r832 = next((b["rel"] for b in bl if b["modo"] == 0 and b["bx"] == 8 and b["by"] == 32), None)
    r464 = next((b["rel"] for b in bl if b["modo"] == 0 and b["bx"] == 4 and b["by"] == 64), None)
    if r832 and r832 < 1.1:
        sorpresas.append(
            f"**El bloque 8 × 32 tarda {num(r832, 2)} veces lo que el 32 × 8**"
            + (f" (y el 4 × 64, {num(r464, 2)})" if r464 else "")
            + ", cuando el enunciado anuncia que es claramente más lento. La explicación (Ejercicio 4) es que "
              "la parte del sector que un bloque no usa la usa el bloque vecino, que la encuentra en la L2: el "
              "tráfico con la memoria no cambia. La regla «ancho 32» es suficiente, pero no necesaria en esta "
              "GPU.")
    com = A.ej3_comunicacion()
    pares = {0: [], 1: []}
    for f in com:
        if f["variante"] != "bloqueante" or f["procesos"] == 1:
            continue
        s = next((z for z in com if z["variante"] == "solape" and z["N"] == f["N"] and z["modo"] == f["modo"]
                  and z["iters"] == f["iters"] and z["procesos"] == f["procesos"]), None)
        if s:
            pares[f["modo"]].append(f["t_min_s"] / s["t_min_s"])
    g0 = sum(r > 1.03 for r in pares[0])
    if pares[0] and g0 < len(pares[0]) / 2:
        sorpresas.append(
            f"**Solapar cálculo y comunicación no gana en el modo 0** (gana más de un 3 % en {g0} de "
            f"{len(pares[0])} casos)"
            + (f", aunque en el modo 1 gana en {sum(r > 1.03 for r in pares[1])} de {len(pares[1])}" if pares[1] else "")
            + ". En una sola máquina los mensajes los copia la propia CPU; el solape solo relaja la espera al "
              "vecino, y eso no sirve cuando todos los procesos esperan a la misma memoria.")
    db = A.ej5_debil()
    s1 = db.get(("openmp", 0, 1024))
    s2 = db.get(("openmp", 0, 2048))
    if s1 and s1[-1]["t"] / s1[0]["t"] > s1[-1]["p"]:
        sorpresas.append(
            "**La escalabilidad débil del modo 0 sale peor que no paralelizar**: con N₁ = 1024 y "
            f"{s1[-1]['p']} hilos el tiempo crece {num(s1[-1]['t'] / s1[0]['t'], 1)} veces cuando el trabajo crece "
            f"{s1[-1]['p']}. La mayor parte no es el reparto, sino que N₁ = 1024 cabe en la L3 y los tamaños "
            "mayores no"
            + (f": con N₁ = 2048, que ya empieza fuera de la caché, crece {num(s2[-1]['t'] / s2[0]['t'], 1)} veces, "
               "también algo más que el trabajo, pero mucho menos que con N₁ = 1024. Lo que queda es lo que cabe "
               "esperar de 12 trabajadores compitiendo por un solo bus de memoria." if s2 else "."))
    for mo, x in c.items():
        if x["d"]["hilos"] < 12:
            continue
        malas = [f for f in x["d"]["filas"] if f["N"] <= 512 and f.get("omp") and f.get("seq")
                 and f["omp"] > 2 * f["seq"]]
        if malas:
            peor_f = max(malas, key=lambda f: f["omp"] / f["seq"])
            gan = next((g for g in x["gan"] if g[0] == peor_f["N"]), None)
            sorpresas.append(
                f"**En el modo {mo}, OpenMP con 12 hilos es hasta {num(peor_f['omp'] / peor_f['seq'], 1)} veces más "
                f"lento que la secuencial con mallas pequeñas** (N = {peor_f['N']}: "
                f"{num(peor_f['omp'] * 1e3, 1)} ms frente a {num(peor_f['seq'] * 1e3, 2)} ms). Con 12 hilos en 12 "
                "procesadores lógicos no queda ninguno libre: en cuanto otro proceso del sistema ocupa uno, un hilo "
                "deja de correr y los demás lo esperan en la barrera de cada iteración, que con mallas pequeñas "
                "dura microsegundos. "
                + ("En ese tamaño gana la GPU de todas formas, pero " if gan and gan[1] == "gpu" else "")
                + "el número de hilos que el Ejercicio 5 da como mejor (con N = 2048) no vale para todas las "
                  "mallas.")
    fu = A.ej5_fuerte()
    o12 = next((z for z in fu.get(("openmp", 1), []) if z["p"] == 12), None)
    tomp = [z["t"] for z in A.comprobaciones()["omp_hibrido"] if z["version"] == "openmp"]
    if o12 and tomp and o12["t"] > 1.2 * min(tomp):
        sorpresas.append(
            "**El mismo experimento con 12 trabajadores no da lo mismo en distintos momentos.** OpenMP con 12 "
            f"hilos en el modo 1 (N = 2048) tardó {num(o12['t'], 3)} s en el Ejercicio 5 y entre "
            f"{num(min(tomp), 3)} y {num(max(tomp), 3)} s en la comprobación posterior, con el mismo programa. Es "
            "la máquina (límite de potencia, núcleos P y E, actividad del sistema), no el código, y afecta a "
            "todas las cifras con 12 trabajadores: el Ejercicio 5 lo cuantifica.")
    m.p("Señalamos los resultados que van en contra de lo esperado o de nuestra propia conclusión, con su "
        "explicación:")
    m.lista(sorpresas or ["(Sin resultados desfavorables detectados automáticamente: revisar a mano.)"])
    m.h3("La autocrítica: ¿es justa la comparación?")
    m.lista([
        "**Lo que la hace justa.** Todas las versiones usan `float`, las mismas opciones de compilación "
        "(`-O3 -march=native -std=c11 -ffp-contract=off`), la misma máquina y la misma sesión; todas verifican "
        "contra la misma referencia; la base de los speedups es la referencia secuencial; la GPU se cuenta con "
        "transferencias; y para OpenMP y MPI usamos el número de trabajadores que mejor les va.",
        "**El esfuerzo no fue el mismo.** OpenMP es la versión más sencilla: un `parallel for` estático, sin "
        "afinidad ni escritura no temporal. En el Laboratorio 1 la escritura no temporal, en este mismo problema "
        "y en esta misma máquina, mejoró 1,28× con 12 hilos y 1,44× con 8, y aquí no la aplicamos: la CPU en "
        "el modo 0 podría recortar la ventaja de la GPU en esa proporción. MPI recibió más trabajo (reparto equilibrado, dos variantes) y la GPU un kernel directo, "
        "sin memoria compartida ni bloqueo temporal, que ya está en su techo de ancho de banda.",
        "**El modo 1 favorece a la GPU por una razón que hay que decir.** La CPU usa `expf` escalar de glibc, "
        "sin vectorizar. Con una exponencial vectorizada (por ejemplo, libmvec con `-ffast-math`) la CPU podría "
        "ganar hasta un factor cercano a 8 en el modo 1 y la ventaja de la GPU se reduciría mucho. Lo dejamos "
        "fuera porque `-ffast-math` rompe la igualdad bit a bit con la referencia, pero la conclusión del modo 1 "
        "depende de esta decisión.",
        "**La máquina.** Es un portátil con Windows por debajo de WSL 2: el lanzamiento de kernels y los "
        "procesos de MPI pagan una capa de virtualización que en Linux nativo no existiría, y los núcleos P y E "
        "hacen que el reparto estático no sea equilibrado en tiempo. Medimos con el modo de energía "
        "«Equilibrado» de Windows; con 12 trabajadores el estado de la máquina cambia los tiempos en decenas "
        "de por ciento, más que algunas de las diferencias entre versiones.",
    ])
    m.h3("La afirmación de portada")
    m.p("*" + afirmacion() + "*")
    m.p("La prueba de honestidad es que un lector con todas nuestras tablas sacara la misma conclusión. La "
        "frase da los dos modos y no solo el favorable, cuenta las transferencias, da el tamaño a partir del "
        "cual es cierta (por debajo no lo es) y compara con la mejor versión de CPU que medimos, no con la "
        "secuencial. Lo que no dice, y está en la autocrítica, es que una CPU con escritura no temporal y una "
        "exponencial vectorizada recortaría esas ventajas.")
    m.h2("7.5 Conclusiones")
    m.lista([
        "Para mallas grandes la GPU es el camino en los dos modos; en el modo 0 gana lo que da su ancho de "
        "banda y en el modo 1 mucho más, porque la exponencial es lo que frena a la CPU.",
        "Para mallas pequeñas gana la CPU: el cálculo es tan corto que manda el coste fijo de lanzar y "
        "transferir.",
        "Con mallas grandes OpenMP y MPI quedan cerca, porque manda la memoria; con mallas pequeñas gana MPI, "
        "porque solo sincroniza vecinos. Entre varios nodos sería, además, el único camino posible.",
        "La conclusión depende de cosas que declaramos: la GPU de portátil, el número de iteraciones por "
        "transferencia y que la CPU no use exponencial vectorizada ni escritura no temporal.",
    ])


def reto(m):
    r = A.ej_reto()
    m.h1("8. Reto: versión híbrida MPI + OpenMP")
    m.h2("8.1 Objetivo del ejercicio")
    m.p("El reto combina los dos modelos: procesos de MPI entre sí y hilos de OpenMP dentro de cada proceso. "
        "Con un número total de trabajadores fijo se miden todos los repartos posibles entre procesos e hilos "
        "para ver si hay uno mejor que los dos extremos (todo procesos o todo hilos).")
    m.h2("8.2 Código")
    m.p("La versión híbrida sale del mismo fuente que la de MPI (`termo_mpi.c`, Ejercicio 3), compilado con "
        "`-fopenmp`. Los bloques `#ifdef _OPENMP` hacen tres cosas: inicializan MPI con "
        "`MPI_Init_thread(..., MPI_THREAD_FUNNELED, ...)` y comprueban que la biblioteca lo admite; paralelizan "
        "con `#pragma omp parallel for schedule(static)` el bucle de filas de cada proceso, y dejan el "
        "intercambio de halos fuera de la región paralela, así que solo el hilo principal llama a MPI (eso es "
        "lo que garantiza FUNNELED); y etiquetan la salida como `hibrido` con el número de hilos por proceso. "
        "Sin `-fopenmp` esos bloques desaparecen y queda la versión MPI pura, de modo que las dos comparten "
        "literalmente el mismo código de reparto, halos y firma.")
    m.codigo(L2 / "scripts" / "ejecutar_reto.sh")
    m.h2("8.3 Resultados")
    ver = A.res("reto", "verificacion.csv")
    if ver:
        m.p("Antes de medir verificamos el híbrido (4 procesos × 3 hilos, N = 1024, 512 iteraciones): "
            + "; ".join(f"modo {v['modo']}: Δ = {sci(v['delta_max'])}, {v['veredicto']}" for v in ver) + ".")
    for mo in (0, 1):
        filas = []
        for f in sorted([f for f in r if f["modo"] == mo], key=lambda f: (-f["total"], f["procesos"])):
            filas.append([f["total"], f"{f['procesos']} × {f['hilos']}", num(f["t_min_s"], 3),
                          num(f["S"], 2) if f["S"] else "—", pct(f["disp"])])
        if filas:
            it = next((f["iters"] for f in r if f["modo"] == mo), "")
            m.tabla(["Trabajadores", "Procesos × hilos", "t (s)", "S frente a la secuencial", "Dispersión"], filas,
                    pie=f"Todos los repartos de 12 y de 8 trabajadores, modo {mo} (N = 2048, {it} iteraciones)",
                    clave=f"hibrido{mo}", alin="crrrr")
    m.figura(RES / "reto" / "hibrido.png", "Speedup de cada reparto entre procesos e hilos. Lo que hay que "
             "mirar: si algún reparto intermedio queda por encima de los extremos", clave="hibrido")
    m.h2("8.4 Análisis y justificación")
    txt = []
    for mo in (0, 1):
        for total in (12, 8):
            s = [f for f in r if f["modo"] == mo and f["total"] == total and f["S"]]
            if len(s) < 3:
                continue
            ext = [f for f in s if f["procesos"] in (1, total)]
            mej = max(s, key=lambda f: f["S"])
            mej_ext = max(ext, key=lambda f: f["S"])
            gana = mej not in ext and mej["S"] > 1.05 * mej_ext["S"]
            txt.append((mo, total, mej, mej_ext, gana))
    for mo, total, mej, mej_ext, gana in txt:
        if mej is mej_ext:
            seg = max((f for f in r if f["modo"] == mo and f["total"] == total and f["S"] and f is not mej),
                      key=lambda f: f["S"])
            m.p(f"**Modo {mo}, {total} trabajadores.** El mejor reparto es un extremo, {mej['procesos']} × "
                f"{mej['hilos']} (S = {num(mej['S'], 2)}); el segundo, {seg['procesos']} × {seg['hilos']} "
                f"(S = {num(seg['S'], 2)}). Ningún reparto intermedio lo supera.")
        else:
            m.p(f"**Modo {mo}, {total} trabajadores.** El mejor reparto es {mej['procesos']} × {mej['hilos']} "
                f"(S = {num(mej['S'], 2)}); el mejor extremo, {mej_ext['procesos']} × {mej_ext['hilos']} "
                f"(S = {num(mej_ext['S'], 2)}). "
                + ("Un reparto intermedio gana por más de un 5 %." if gana else
                   "La diferencia no llega al 5 %, menos que la dispersión entre repeticiones: en la práctica, "
                   "empate."))
    if any(t[4] for t in txt):
        m.p("Cuando gana un reparto intermedio la explicación es la del Ejercicio 3: con menos procesos hay "
            "menos fronteras y menos puntos de espera por iteración (el desequilibrio entre núcleos P y E se "
            "paga en cada `MPI_Sendrecv`), y dentro de cada proceso los hilos reparten su banda sin mensajes. "
            "Con todo hilos, en cambio, un solo equipo de 12 hilos sincroniza en una barrera por iteración "
            "con hilos en núcleos de velocidades distintas.")
    mejor = {(mo, tot): max((f["S"] for f in r if f["modo"] == mo and f["total"] == tot and f["S"]), default=None)
             for mo in (0, 1) for tot in (12, 8)}
    s0 = [f["S"] for f in r if f["modo"] == 0 and f["total"] == 12 and f["S"]]
    if mejor[(0, 12)] and mejor[(0, 8)] and mejor[(0, 12)] < mejor[(0, 8)]:
        m.p(f"En el modo 0, con 12 trabajadores todos los repartos rinden peor que el mejor de 8 "
            f"(S = {num(mejor[(0, 12)], 2)} frente a {num(mejor[(0, 8)], 2)}). Es el mismo efecto que en los "
            "ejercicios 3 y 5: el bus de memoria ya está saturado con pocos trabajadores, así que pasar de 8 a 12 "
            "no añade ancho de banda, y en cambio deja sin ningún procesador lógico libre. Cualquier otra "
            "actividad del sistema detiene a un trabajador y, con una sincronización por iteración, los demás "
            "lo esperan.")
    if s0 and max(s0) / min(s0) < 1.2:
        m.p("Que en el modo 0 no haya grandes diferencias entre repartos tampoco es raro: el problema está "
            "limitado por el ancho de banda, y cualquier combinación de procesos e hilos comparte el mismo bus. "
            "El reparto solo cambia cuánto se espera y cuánto se sincroniza, que es un efecto de segundo orden "
            "frente a la memoria.")
    elif s0:
        m.p(f"En el modo 0 los repartos de 12 trabajadores van de S = {num(min(s0), 2)} a S = {num(max(s0), 2)}. "
            "Esa diferencia no viene del bus, que es el mismo para todos, sino de cuánto se espera en cada "
            "iteración: en las barreras de OpenMP y en los `MPI_Sendrecv`. Es un efecto sensible al ruido del "
            "sistema, y por eso la dispersión entre repeticiones de la tabla es parte de la respuesta.")
    r1 = sorted([f for f in r if f["modo"] == 1 and f["total"] == 12 and f["S"]], key=lambda f: f["procesos"])
    if len(r1) >= 4:
        pocos = [f for f in r1 if f["procesos"] <= 2]
        muchos = [f for f in r1 if f["procesos"] >= 3]
        fu = A.ej5_fuerte()
        o12 = next((z for z in fu.get(("openmp", 1), []) if z["p"] == 12), None)
        uno = next((f for f in r1 if f["procesos"] == 1), None)
        if pocos and muchos and min(f["S"] for f in pocos) > 1.1 * max(f["S"] for f in muchos):
            m.p(f"En el modo 1, con 12 trabajadores, los repartos con uno o dos procesos (S = "
                f"{num(min(f['S'] for f in pocos), 2)}–{num(max(f['S'] for f in pocos), 2)}) ganan a los de tres o "
                f"más (S = {num(min(f['S'] for f in muchos), 2)}–{num(max(f['S'] for f in muchos), 2)}). Nuestra "
                "explicación, que no hemos aislado con una medida, es la del Ejercicio 3: MPI reparte las filas a "
                "partes iguales entre procesos que pueden caer en núcleos de velocidades distintas, y cada "
                "frontera es un punto de espera por iteración; con más procesos hay más fronteras.")
        if uno and o12:
            m.p(f"Las cifras del modo 1 son más altas que las del Ejercicio 5: 1 × 12 tardó {num(uno['t_min_s'], 3)} s "
                f"aquí y OpenMP con 12 hilos, que ejecuta el mismo bucle, {num(o12['t'], 3)} s allí. Es la "
                "variabilidad con 12 trabajadores que cuantifica el Ejercicio 5, y por eso solo comparamos "
                "repartos dentro de este barrido, que se midió seguido.")
    m.p("En una sola máquina con memoria compartida el híbrido no tiene la ventaja que tiene en un clúster, "
        "donde reduce el número de mensajes entre nodos y la memoria ocupada por los halos: aquí solo puede "
        "cambiar cuánto se sincroniza.")
    ver = A.res("reto", "verificacion.csv")
    exacto = ver and all(v["delta_max"] == 0 for v in ver)
    m.h2("8.5 Conclusiones")
    m.lista([
        "El híbrido sale del mismo fuente que MPI con `-fopenmp` y `MPI_THREAD_FUNNELED`, y verifica "
        + ("bit a bit con la referencia." if exacto else "dentro de la tolerancia."),
        "Hemos medido todos los repartos de 12 y de 8 trabajadores en los dos modos.",
        ("En el modo 1 el mejor reparto llega a S = " + num(max(v for k, v in mejor.items() if k[0] == 1 and v), 2)
         + "; en el modo 0 ningún reparto escapa del límite de memoria (S ≤ "
         + num(max(v for k, v in mejor.items() if k[0] == 0 and v), 2) + ")."
         if all(mejor.values()) else "El modo 0 sigue limitado por la memoria con cualquier reparto."),
        "En una sola máquina el híbrido no aporta lo que aportaría entre nodos.",
    ])


def conclusiones_finales(m, reparto):
    c = datos_conclusion()
    prec = [x for x in A.ej1_precision() if x["modo"] == 0 and x["N"] >= 2048]
    m.h1("Conclusiones finales y reparto del trabajo")
    m.h2("Qué hemos aprendido")
    m.lista([
        "**Que verificar es lo primero.** Montar la firma y el comparador en el primer ejercicio nos dio un "
        "veredicto automático para cada versión nueva. La comparación con la tolerancia del Laboratorio 1 falla "
        "por método, y la tolerancia correcta (10⁻³ grados) sale del épsilon de `float`, no de mirar los "
        "resultados.",
        "**Que el roofline explica las curvas.** El speedup bajo del modo 0 "
        + (f"(como mucho {num(c[0]['smax_omp'], 2)} con OpenMP) " if c.get(0) and c[0]["smax_omp"] else "")
        + "no es un fallo: es el cociente entre el ancho de banda de la máquina y el que ya mueve un hilo. El "
          "modo 1 escala "
          "mejor porque lo limita el cálculo, y la ventaja de la GPU en el modo 0 es el cociente de anchos de "
          "banda corregido por los bytes por casilla.",
        "**Que medir el tiempo de comunicación no es medir la red.** En MPI el tiempo dentro del intercambio "
        "es casi todo espera por desequilibrio: el ping-pong dice que los mensajes cuestan microsegundos.",
        "**Que la GPU hay que contarla entera.** Las transferencias son una fracción fija del tiempo con T "
        "fijo, y con mallas pequeñas lo que domina es el coste de lanzar kernels.",
    ])
    m.h2("Dónde coincidió lo medido con lo predicho, y dónde no")
    m.lista([
        "Coincidió, en el orden de magnitud: el cociente de tiempos double/float con mallas grandes, que el "
        "modelo de bytes predice en 2"
        + (f" (medido: entre {num(min(x['cociente'] for x in prec), 2)} y {num(max(x['cociente'] for x in prec), 2)})"
           if prec else "")
        + "; el diagrama roofline predice el cociente del cambio de precisión; la fracción de comunicación baja "
          "con N; la ventaja de la GPU sigue al cociente de anchos de banda.",
        "No coincidió: el cociente double/float con N = 1024 (la caché); la firma idéntica en OpenMP y MPI "
        "(la suma es exacta en este rango); el bloque 8 × 32 tan rápido como el 32 × 8 (la L2 absorbe los "
        "sectores a medias); la memoria fijada, que no mejora nada porque manda el enlace PCIe; y la ventaja "
        "de la GPU, muy lejos de 10× por el bus de 64 bits.",
    ])
    m.h2("Dificultades y cómo las resolvimos")
    m.lista([
        "**La igualdad bit a bit.** Para poder exigir Δ = 0 entre versiones de CPU compilamos todo con "
        "`-ffp-contract=off` y usamos una sola `heat_fila`; en la GPU, la variante precisa escribe los productos "
        "y las sumas con redondeo explícito.",
        "**MPI en WSL.** Open MPI solo veía 6 núcleos y se negaba a lanzar 12 procesos; `--use-hwthread-cpus` "
        "lo resuelve. Además los tiempos de comunicación salían enormes y tuvimos que separar espera de "
        "transferencia con el ping-pong.",
        "**El arnés que miente.** En la GPU cada repetición vuelve a subir la condición inicial desde un vector "
        "que nunca se sobrescribe; lo comprobamos con la repetibilidad de la firma.",
        "**Una máquina compartida.** La campaña se hizo de una vez, con las demás aplicaciones cerradas, y la "
        "ficha de reproducibilidad registra el estado antes y después. Aun así, con 12 trabajadores los "
        "tiempos varían de un momento a otro; lo medimos con un bloque corto de comprobaciones justo después.",
        "**Un techo que quedaba por debajo de su punto.** El límite de `expf` medido en la campaña salía por "
        "debajo del rendimiento del propio programa. Lo resolvimos midiendo de nuevo, seguidos, el límite y el "
        "punto (Ejercicio 6): la comparación entre un techo y un punto solo vale si se miden en el mismo "
        "estado de la máquina.",
    ])
    m.h2("Reparto del trabajo")
    m.tabla(["Parte", "Integrante", "Qué hizo"], reparto,
            pie="Reparto del trabajo dentro del grupo", clave="reparto", anchos=[1.6, 2.6, 5.4], alin="lll")


def bibliografia(m):
    m.h1("Bibliografía y herramientas utilizadas")
    m.h2("Bibliografía")
    m.lista([
        "Apuntes de la asignatura Computación de Alto Rendimiento (Temas 4 a 8) y enunciado del Laboratorio 2, "
        "Universidad Francisco de Vitoria, curso 2026-2027.",
        "Memoria del Laboratorio 1 del grupo (TermoHPC I), de la que parte la versión OpenMP.",
        "S. Williams, A. Waterman y D. Patterson, «Roofline: An Insightful Visual Performance Model for "
        "Multicore Architectures», *Communications of the ACM*, 52(4), 2009.",
        "J. D. McCalpin, «Memory Bandwidth and Machine Balance in Current High Performance Computers», IEEE "
        "TCCA Newsletter, 1995 (STREAM).",
        "A. H. Karp y H. P. Flatt, «Measuring Parallel Processor Performance», *Communications of the ACM*, "
        "33(5), 1990.",
        "MPI Forum, *MPI: A Message-Passing Interface Standard*, versión 4.0, 2021.",
        "OpenMP Architecture Review Board, *OpenMP Application Programming Interface*, versión 5.2, 2021.",
        "NVIDIA, *CUDA C++ Programming Guide* y *CUDA C++ Best Practices Guide*, versión 12.6.",
        "Intel, *Intel 64 and IA-32 Architectures Optimization Reference Manual* (núcleos P y E).",
    ])
    m.h2("Herramientas")
    m.lista([
        "gcc 13.3.0, Open MPI 4.1.6 y CUDA 12.6 (nvcc) sobre Ubuntu 24.04 en WSL 2.",
        "Python 3.12 con matplotlib y numpy para las gráficas y tablas, y python-docx para montar esta memoria "
        "a partir de los CSV.",
        "Git y GitHub para el control de versiones del grupo.",
        "Claude (Anthropic) como asistente de programación y de redacción, usado bajo la supervisión del "
        "grupo; todo el código y todas las medidas se han revisado y ejecutado en nuestra máquina.",
    ])


def anexo(m):
    m.h1("Anexo: código de análisis, tablas y gráficas")
    m.p("Las tablas y gráficas de la memoria se generan sin pasos a mano a partir de los CSV de "
        "`resultados/`. `analisis_lab2.py` calcula las magnitudes derivadas (speedups, eficiencias, GB/s, "
        "intensidades, cruces), `graficas_lab2.py` dibuja las figuras y `tablas_lab2.py` vuelca las tablas en "
        "`docs/tablas_lab2.md`.")
    m.h3("src/analisis_lab2.py")
    m.codigo(L2 / "src" / "analisis_lab2.py")
    m.h3("src/graficas_lab2.py")
    m.codigo(L2 / "src" / "graficas_lab2.py")
    m.h3("src/tablas_lab2.py")
    m.codigo(L2 / "src" / "tablas_lab2.py")
