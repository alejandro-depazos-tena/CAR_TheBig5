"""Memoria · Ejercicios 5 (escalabilidad) y 6 (roofline)."""

from comun import L2, RES, A, num, pct, sci, bloque_orden, gpu_info


def _pt(serie, p):
    return next((x for x in serie if x["p"] == p), None)


def _mpi12_modo0(fu):
    """Frase sobre MPI con 12 procesos en el modo 0, comparado con los otros experimentos de la sesión."""
    m12 = _pt(fu.get(("mpi", 0), []), 12)
    e3 = next((f for f in A.ej3_comunicacion() if f["N"] == 2048 and f["modo"] == 0 and f["iters"] == 300
               and f["variante"] == "bloqueante" and f["procesos"] == 12), None)
    r12 = next((f for f in A.ej_reto() if f["modo"] == 0 and f["procesos"] == 12 and f["hilos"] == 1), None)
    if not (m12 and e3 and r12) or m12["t"] < 1.2 * min(e3["t_min_s"], r12["t_min_s"]):
        return ""
    return (f" Lo mismo le pasó a MPI con 12 procesos en el modo 0: {num(m12['t'], 3)} s en este ejercicio frente "
            f"a {num(e3['t_min_s'], 3)} s en el Ejercicio 3 y {num(r12['t_min_s'], 3)} s en el reto, con el mismo "
            "programa y la misma malla. Por eso la curva de MPI cae en p = 12 en los dos modos: es ese momento "
            "de la máquina, no un límite del programa.")


def ejercicio5(m):
    techo = sorted(A.ej5_techo(), key=lambda f: f["hilos"])
    fu = A.ej5_fuerte()
    t6 = A.ej6_techos()
    m.h1("5. Ejercicio 5")
    m.h2("5.1 Objetivo del ejercicio")
    m.p("Medimos las dos escalabilidades, que contestan preguntas distintas. La fuerte deja el problema fijo "
        "y lo reparte entre más trabajadores: ¿cuánto más rápido va? La débil hace crecer el problema con los "
        "trabajadores para que cada uno tenga siempre lo mismo: ¿tarda lo mismo, y por tanto podríamos atacar "
        "un problema mayor con más máquina?")
    m.lista([
        "Escalabilidad fuerte con N = 2048 en los dos modos: OpenMP de 1 a 24 hilos y MPI de 1 a 12 procesos, "
        "con la referencia secuencial como base.",
        "El techo real de la máquina, medido con un bucle de aritmética sobre registros, dibujado junto a la "
        "diagonal ideal y las medidas, y la descomposición del hueco con el mayor número de trabajadores.",
        "Escalabilidad débil con el trabajo por trabajador constante, explicando cómo crece N.",
        "Explicar por qué los dos modos escalan tan distinto y la limitación del experimento débil.",
    ])
    m.h2("5.2 Código")
    m.p("Las versiones son las de los ejercicios 2 y 3. El programa nuevo es `techo_cpu.c`, que mide los "
        "techos de la CPU para este ejercicio y el siguiente. El techo de cálculo (`calculo`) es un bucle "
        "con ocho acumuladores independientes de FMA de AVX2 sobre registros: no toca memoria y no "
        "sincroniza, y cada hilo hace la misma cantidad de trabajo, así que el cociente entre el ritmo con p "
        "hilos y con uno es, por definición, el mejor speedup que la máquina puede dar a un código que "
        "escalara perfectamente. Los ocho acumuladores esconden la latencia de la FMA (4 ciclos, con dos "
        "unidades por núcleo P). El mismo programa mide la versión escalar sin vectorizar, el ritmo de `expf`, "
        "la propia plantilla con los datos en caché y el ancho de banda con un STREAM en `float`.")
    m.h3("Programa techo_cpu.c")
    m.codigo(L2 / "src" / "ejercicio5" / "techo_cpu.c")
    m.h3("Script de medida: scripts/ejecutar_ej5.sh")
    m.codigo(L2 / "scripts" / "ejecutar_ej5.sh")

    m.h2("5.3 Resultados")
    m.h3("El techo real de la máquina")
    m.tabla(["Hilos", "GFLOP/s", "Aceleración (techo real)", "Eficiencia del techo"],
            [[f["hilos"], num(f["ritmo"], 1), f"**{num(f['aceleracion'], 2)}**", num(f["aceleracion"] / f["hilos"], 2)]
             for f in techo],
            pie="Techo de cálculo de la CPU: FMA de AVX2 sobre registros, mismo trabajo por hilo", clave="techo",
            alin="rrrr")
    m.salida(bloque_orden("ejercicio5/salida_ej5.txt", r"techo_cpu calculo"),
             pie="Salida de techo_cpu calculo: el techo real de 1 a 24 hilos", clave="techosal")
    m.h3("Escalabilidad fuerte")
    for mo in (0, 1):
        seq = fu.get(("seq", mo))
        so, sm = fu.get(("openmp", mo), []), fu.get(("mpi", mo), [])
        if not seq:
            continue
        ps = sorted({x["p"] for x in so} | {x["p"] for x in sm})
        filas = []
        for p in ps:
            o, q = _pt(so, p), _pt(sm, p)
            filas.append([p,
                          num(o["t"], 3) if o else "—", num(o["S"], 2) if o else "—", num(o["E"], 2) if o else "—",
                          num(o["kf"], 3) if o and o["kf"] is not None else "—",
                          num(q["t"], 3) if q else "—", num(q["S"], 2) if q else "—", num(q["E"], 2) if q else "—",
                          num(q["kf"], 3) if q and q["kf"] is not None else "—",
                          num(A.techo_speedup(p, techo), 2) if techo and p <= 24 else "—"])
        m.tabla(["p", "OpenMP t (s)", "S", "E", "Karp-Flatt", "MPI t (s)", "S", "E", "Karp-Flatt", "Techo real"],
                filas, pie=f"Escalabilidad fuerte en el modo {mo} (N = 2048, {seq['iters']} iteraciones; "
                           f"T₁ secuencial = {num(seq['t_min_s'], 3)} s; S = T₁ / Tₚ, E = S / p)",
                clave=f"fuerte{mo}", anchos=[0.6, 1.1, 0.8, 0.8, 1, 1.1, 0.8, 0.8, 1, 1], tam=16)
    m.figura(RES / "ejercicio5" / "fuerte_speedup.png",
             "Speedup frente al número de trabajadores, con la diagonal ideal, el techo real medido y, en el "
             "modo 0, el techo de memoria. Lo que hay que mirar: el modo 0 se queda pegado al techo de "
             "memoria y el modo 1 sigue al techo real", clave="fuerte")
    m.figura(RES / "ejercicio5" / "fuerte_eficiencia.png", "Eficiencia S / p de las dos versiones en los dos "
             "modos", clave="eficiencia")
    hueco = A.ej5_hueco(fu, techo)
    if hueco:
        m.h3("El hueco con 12 trabajadores")
        m.tabla(["Versión", "Modo", "S medido", "Techo real", "Hueco (12 − S)", "Hardware (12 − techo)",
                 "Programa (techo − S)", "% hardware", "% programa"],
                [["OpenMP" if h["version"] == "openmp" else "MPI", h["modo"], num(h["S"], 2), num(h["techo"], 2),
                  num(h["hueco"], 2), num(h["hardware"], 2), num(h["programa"], 2),
                  pct(h["pct_hw"], 0), pct(h["pct_prog"], 0) if abs(h["pct_prog"]) >= 0.5 else "0 %"]
                 for h in hueco],
                pie="Descomposición de la distancia al ideal lineal con 12 trabajadores", clave="hueco",
                alin="lrrrrrrrr", tam=16)
    m.h3("Escalabilidad débil")
    db = A.ej5_debil()
    filas = []
    for (v, mo, n1), s in sorted(db.items(), key=lambda kv: (kv[0][1], kv[0][2], kv[0][0])):
        for x in s:
            filas.append(["OpenMP" if v == "openmp" else "MPI", mo, n1, x["p"], x["N"], num(x["t"], 3),
                          num(x["t"] / s[0]["t"], 2), num(x["t_seq"], 3) if x["t_seq"] else "—",
                          num(x["ns_seq"], 3) if x["ns_seq"] else "—", num(x["E_par"], 2) if x["E_par"] else "—"])
    m.tabla(["Versión", "Modo", "N₁", "p", "N", "Tₚ (s)", "Tₚ / T₁", "Secuencial con ese N (s)",
             "ns / casilla secuencial", "S / p con ese N"], filas,
            pie="Escalabilidad débil: N = N₁·√p redondeado, iteraciones fijas (200 en el modo 0, 20 en el "
                "modo 1). La última columna compara cada punto con la secuencial del mismo N",
            clave="debil", anchos=[1, 0.7, 0.8, 0.5, 0.8, 0.9, 0.9, 1.3, 1.2, 1.1], tam=15)
    m.figura(RES / "ejercicio5" / "debil.png",
             "Escalabilidad débil (izquierda, escala logarítmica) y coste por casilla de la secuencial con cada "
             "N (derecha). Lo que hay que mirar: el coste por casilla sube en cuanto las mallas dejan de caber "
             "en la L3", clave="debil")

    m.h2("5.4 Análisis y justificación")
    m.h3("Las dos preguntas, contestadas")
    o0, o1 = fu.get(("openmp", 0), []), fu.get(("openmp", 1), [])
    mp0, mp1 = fu.get(("mpi", 0), []), fu.get(("mpi", 1), [])
    best = lambda s: max(s, key=lambda x: x["S"]) if s else None  # noqa: E731
    b00, b01, bm0, bm1 = best(o0), best(o1), best(mp0), best(mp1)
    if b00 and b01:
        m.p("**Fuerte: ¿merece la pena añadir máquina a nuestro problema?** En el modo 0, apenas: el mejor "
            f"speedup de OpenMP es {num(b00['S'], 2)} con {b00['p']} hilos"
            + (f" y el de MPI {num(bm0['S'], 2)} con {bm0['p']} procesos" if bm0 else "")
            + ", y a partir de ahí añadir trabajadores no mejora o empeora. En el modo 1 sí: OpenMP llega a "
              f"{num(b01['S'], 2)} con {b01['p']} hilos"
            + (f" y MPI a {num(bm1['S'], 2)} con {bm1['p']} procesos" if bm1 else "")
            + ", aunque lejos del ideal lineal.")
    m.p("**Débil: ¿podríamos atacar un problema mayor con más máquina?** En una sola máquina, no en el modo 0: "
        "con p trabajadores y p veces más casillas el tiempo crece casi tanto como el trabajo, porque todos "
        "comparten el mismo bus de memoria. En el modo 1 el tiempo crece bastante menos que p, porque la "
        "parte de cálculo sí se reparte. Lo que de verdad contesta la pregunta débil es añadir nodos con su "
        "propia memoria, que es justo lo que un portátil no puede medir (ver la limitación más abajo).")
    m.h3("Por qué los dos modos escalan de forma distinta")
    tmem = A.ej5_techo_memoria(fu, t6)
    m.p("Los dos modos hacen los mismos accesos a memoria; solo cambia la aritmética por casilla, y eso los "
        "sitúa en lados opuestos del roofline (Ejercicio 6). El modo 0 está limitado por el ancho de banda: "
        + (f"la secuencial con N = {tmem['N']} ya mueve {num(tmem['bw1'], 1)} GB/s (12 B por casilla) y el "
           f"máximo de la máquina, medido con la triada de STREAM, es {num(tmem['stream'], 1)} GB/s, así que el "
           f"speedup no puede pasar de {num(tmem['techo'], 2)} por mucho que se repartan las filas. "
           if tmem else "")
        + "Ese es el techo de memoria dibujado en la figura"
        + (f", y el mejor punto medido ({num(b00['S'], 2)} con OpenMP"
           + (f", {num(bm0['S'], 2)} con MPI" if bm0 else "") + ") está en él: con dos trabajadores el programa ya "
           "consume todo el ancho de banda de la máquina. " if b00 else ". ")
        + "El modo 1 está limitado por el cálculo de las cuatro `expf`, y el cálculo sí se reparte entre "
          "núcleos: la curva de OpenMP sigue de cerca al techo real medido con FMA (con un matiz que "
          "explicamos más abajo).")
    if techo:
        t12 = A.techo_speedup(12, techo)
        m.p(f"El techo real es bajo: {num(t12, 2)} con 12 hilos. No es un defecto del bucle sino del procesador. "
            "El i7-1355U tiene dos núcleos P, con dos hilos cada uno, y ocho núcleos E. Un núcleo E ejecuta las "
            "instrucciones AVX2 de 256 bits partidas en dos mitades, con la mitad de rendimiento por ciclo que "
            "un núcleo P y a menor frecuencia; los dos hilos de un núcleo P comparten sus unidades de FMA; y "
            "con todos los núcleos activos el límite de potencia de un portátil de 15 W baja la frecuencia de "
            "todos. Con un hilo el bucle corre en un núcleo P a su frecuencia máxima, que es la referencia.")
    if hueco:
        hh = {(h["version"], h["modo"]): h for h in hueco}
        txt = []
        for (v, mo), h in sorted(hh.items(), key=lambda kv: (kv[0][1], kv[0][0])):
            nombre = f"{'OpenMP' if v == 'openmp' else 'MPI'} en el modo {mo}"
            txt.append(f"{nombre}: hueco {num(h['hueco'], 2)}, {num(h['hardware'], 2)} del hardware "
                       f"({pct(h['pct_hw'], 0)}) y {num(h['programa'], 2)} del programa ({pct(h['pct_prog'], 0)})")
        h0 = [h for h in hueco if h["modo"] == 0]
        h1 = [h for h in hueco if h["modo"] == 1]
        frase1 = ""
        for h in h1:
            nom = "OpenMP" if h["version"] == "openmp" else "MPI"
            r = h["S"] / h["techo"]
            if r >= 0.8:
                frase1 += (f"En el modo 1, {nom} llega al {pct(100 * r, 0)} de lo que la máquina puede dar con "
                           "12 trabajadores: casi todo el hueco lo pone el hardware. ")
            else:
                serie = fu.get((h["version"], 1), [])
                mejor = max((x for x in serie if x["p"] > 1), key=lambda x: x["S"] / A.techo_speedup(x["p"], techo),
                            default=None)
                frase1 += (f"{nom} se queda en el {pct(100 * r, 0)} con 12"
                           + (f", pero con {mejor['p']} llegaba a {num(mejor['S'], 2)}, el "
                              f"{pct(100 * mejor['S'] / A.techo_speedup(mejor['p'], techo), 0)} del techo con "
                              f"{mejor['p']}: su punto con 12 es víctima de la variabilidad que cuantificamos más "
                              "abajo, no del programa. " if mejor else ". "))
        frase0 = ("En el modo 0 la parte del «programa» es casi todo el hueco: el speedup medido es solo el "
                  + " y el ".join(f"{pct(100 * h['S'] / h['techo'], 0)}" for h in h0)
                  + " del techo real. No es que el programa esté mal hecho: el techo real mide la aritmética, y el "
                    "modo 0 no está limitado por la aritmética sino por la memoria, cuyo techo es mucho más bajo"
                  + (f" ({num(tmem['techo'], 2)}). El programa lo alcanza con dos trabajadores; con 12 cae por "
                     "debajo, porque los trabajadores de más compiten por el mismo bus sin aportar nada y añaden "
                     "sincronización." if tmem else ".")) if h0 else ""
        m.p("**El hueco con 12 trabajadores.** " + "; ".join(txt) + ". " + frase1 + frase0)
    ex = A.comprobaciones()["expf"]
    if techo and ex.get(("expf_indep", 1)) and ex.get(("plantilla_modo1", 1)):
        ae = ex[("expf_indep", 12)] / ex[("expf_indep", 1)]
        ap = ex[("plantilla_modo1", 12)] / ex[("plantilla_modo1", 1)]
        r12 = next((f for f in A.ej_reto() if f["modo"] == 1 and f["procesos"] == 1 and f["hilos"] == 12), None)
        m.p("Un matiz sobre el techo del modo 1. El techo real lo medimos con FMA vectoriales, que es justo lo "
            "que peor llevan los núcleos E. El modo 1 pasa casi todo su tiempo en `expf` escalar, y ese código "
            f"escala mejor: en la comprobación posterior, `expf` con 12 hilos rinde {num(ae, 2)} veces lo que con "
            f"uno, y la plantilla del modo 1 en caché, {num(ap, 2)} veces. Ese es el techo que de verdad le "
            f"corresponde al modo 1, más alto que el de FMA ({num(A.techo_speedup(12, techo), 2)}). Visto así, el "
            "programa queda más lejos de su techo de lo que dice la tabla, y la distancia es sobre todo la "
            "variabilidad con 12 trabajadores"
            + (f": en el reto, el mismo bucle con 1 proceso × 12 hilos llegó a S = {num(r12['S'], 2)}, a la altura "
               "de ese techo (incluso algo por encima, porque la referencia secuencial se midió en otro momento)."
               if r12 and r12["S"] else "."))
    m.p("La métrica de Karp-Flatt de las tablas (e = (1/S − 1/p) / (1 − 1/p)) refuerza el diagnóstico: si el "
        "problema fuera una parte serie fija, e sería constante; en el modo 0 crece con p, que es la firma "
        "de un recurso compartido que se satura (el bus), no de código serie.")
    comp = A.comprobaciones()
    seq1 = fu.get(("seq", 1))
    o12 = _pt(fu.get(("openmp", 1), []), 12)
    m12 = _pt(fu.get(("mpi", 1), []), 12)
    if comp["omp_hibrido"] and seq1 and o12:
        tomp = [x["t"] for x in comp["omp_hibrido"] if x["version"] == "openmp"]
        thib = [x["t"] for x in comp["omp_hibrido"] if x["version"] == "hibrido"]
        e3 = next((f for f in A.ej3_comunicacion() if f["N"] == 2048 and f["modo"] == 1 and f["iters"] == 50
                   and f["variante"] == "bloqueante" and f["procesos"] == 12), None)
        r12 = next((f for f in A.ej_reto() if f["modo"] == 1 and f["procesos"] == 12 and f["hilos"] == 1), None)
        m.h3("Cuánto fiarse de las medidas con 12 trabajadores")
        m.p("Dentro de cada experimento las cinco repeticiones suelen coincidir, pero el mismo experimento con "
            "12 trabajadores en el modo 1 (el que más calcula) no da lo mismo en distintos momentos de la misma "
            f"sesión. OpenMP con 12 hilos tardó {num(o12['t'], 3)} s en este ejercicio y, en la comprobación "
            f"posterior, entre {num(min(tomp), 3)} y {num(max(tomp), 3)} s; el híbrido con 1 proceso × 12 hilos, que "
            f"ejecuta el mismo bucle, entre {num(min(thib), 3)} y {num(max(thib), 3)} s"
            + (f". MPI con 12 procesos tardó {num(m12['t'], 3)} s aquí" if m12 else "")
            + (f", {num(e3['t_min_s'], 3)} s en el Ejercicio 3" if e3 else "")
            + (f" y {num(r12['t_min_s'], 3)} s en el reto" if r12 else "") + ". "
            "Alternando OpenMP y el híbrido en la comprobación, los dos programas dan lo mismo: la diferencia no "
            "es del programa sino de la máquina. Con todos los procesadores lógicos ocupados, el límite de "
            "potencia de 15 W reparte la frecuencia según la temperatura y la carga de los minutos anteriores, "
            "Windows decide qué hilos van a los núcleos P y cuáles a los E, y cualquier actividad del sistema "
            "detiene a un trabajador al que los demás esperan. Por eso las conclusiones con 12 trabajadores las "
            "damos con un margen amplio, y en el roofline comparamos solo medidas tomadas seguidas."
            + _mpi12_modo0(fu))
    m.h3("La escalabilidad débil y su limitación en una sola máquina")
    m.p("Para que cada trabajador tenga siempre el mismo trabajo hacemos crecer el número de casillas con p: "
        "N² = p · N₁², es decir, N = N₁ · √p redondeado al entero, con las iteraciones fijas. En OpenMP y en "
        "MPI cada trabajador recibe así unas N₁² casillas por iteración. Usamos dos tamaños de partida en el "
        "modo 0, N₁ = 1024 y N₁ = 2048, y N₁ = 1024 en el modo 1.")
    m.p("El experimento tiene un problema de fondo que se ve en la figura de la derecha: al crecer N cambia "
        "el régimen de memoria. Con N₁ = 1024 las dos mallas ocupan 8 MB y caben en la L3 de 12 MB, y la "
        "secuencial cuesta "
        + (lambda v: f"{num(v, 3)} ns por casilla" if v else "poco por casilla")(
            next((x["ns_seq"] for s in db.values() for x in s if x["N"] == 1024 and x["ns_seq"]), None))
        + "; con p = 2 ya no caben y el coste por casilla sube, y lo hace aunque no haya ningún reparto. La "
          "curva débil mezcla dos efectos: el del reparto y el de salir de la caché, y el segundo hace que "
          "salga peor de lo que el reparto merece. Por eso añadimos la serie con N₁ = 2048, que ya empieza "
          "fuera de la caché: su curva es la que aísla el efecto del reparto, y sale mejor que la de "
          "N₁ = 1024. La columna S / p con ese N compara cada punto con la secuencial del mismo tamaño, y "
          "separa también los dos efectos. En una sola máquina, además, la escalabilidad débil no puede salir "
          "bien en un problema limitado por memoria: los p trabajadores comparten un solo bus, y con varios "
          "nodos cada uno traería el suyo.")
    m.h2("5.5 Conclusiones")
    m.lista([
        "El techo real de la máquina es mucho menor que el ideal lineal (núcleos P y E, hiperhilo y límite "
        "de potencia): con 12 hilos el hardware se lleva la mayor parte del hueco.",
        "El modo 0 no escala porque está limitado por el ancho de banda: el speedup se queda en el cociente "
        "entre el ancho de banda de la máquina y el que ya mueve un hilo"
        + (f" ({num(tmem['techo'], 2)}), y lo alcanza con dos trabajadores" if tmem else "")
        + ", como predecía el enunciado.",
        "El modo 1 escala bastante mejor porque su límite es el cálculo. Su techo propio, el de `expf` "
        "escalar, es más alto que el medido con FMA, y con 12 trabajadores el programa se acerca más o menos "
        "a él según el momento.",
        "Con 12 trabajadores el mismo experimento varía mucho de un momento a otro por el estado de la máquina "
        "(potencia, núcleos P y E), así que esos puntos se leen con un margen amplio.",
        "La escalabilidad débil en un solo portátil mezcla el reparto con la salida de la caché; con N₁ = 2048 "
        "se ve el efecto del reparto aislado, y en el modo 0 tampoco es buena porque el bus es uno solo.",
    ])


def ejercicio6(m):
    puntos, t = A.ej6_puntos()
    g = gpu_info()
    m.h1("6. Ejercicio 6")
    m.h2("6.1 Objetivo del ejercicio")
    m.p("Este ejercicio explica los demás: contamos a mano operaciones y bytes por casilla, medimos los cuatro "
        "techos de la máquina (memoria y cálculo, en la CPU y en la GPU), situamos las versiones en un "
        "diagrama roofline y de su posición sacamos el diagnóstico y las optimizaciones que tienen sentido.")
    m.lista([
        "Contar operaciones y bytes por casilla en cada modo y calcular la intensidad aritmética, declarando "
        "el convenio.",
        "Medir los cuatro techos: el ancho de banda con nuestro propio programa y la malla más grande, y el "
        "cálculo con un bucle sobre registros.",
        "Dibujar el roofline con al menos cuatro puntos medidos y diagnosticar cada uno.",
        "Situar el punto en `double`, comprobar el cociente del Ejercicio 1 y predecir la ventaja de la GPU a "
        "partir de los anchos de banda.",
    ])
    m.h2("6.2 Código")
    m.p("Los techos de la CPU los mide `techo_cpu.c` (Ejercicio 5). Los de la GPU los mide `techos_gpu.cu`: "
        "el coste de lanzar un kernel vacío, el ancho de banda con un kernel de copia sobre 256 MiB, el "
        "cálculo con FMA en registros, el ritmo de `__expf` y de `expf`, y el bus PCIe en los dos sentidos.")
    m.h3("Programa techos_gpu.cu")
    m.codigo(L2 / "src" / "ejercicio6" / "techos_gpu.cu")
    m.h3("Script de medida: scripts/ejecutar_ej6.sh")
    m.codigo(L2 / "scripts" / "ejecutar_ej6.sh")

    m.h2("6.3 Resultados")
    m.h3("La cuenta a mano")
    m.p("**Operaciones.** En el modo 0 contamos las que hace nuestro código: 3 sumas y 1 producto, **4** por "
        "casilla. El enunciado habla de 5; contar 5 movería los puntos del modo 0 un 25 % hacia arriba y a la "
        "derecha, en diagonal, sin cambiar el diagnóstico. En el modo 1, por cada una de las cuatro vecinas "
        "hay una resta (T − T₀), un producto (−β por la diferencia), una exponencial y un producto (k · T): "
        "12 operaciones y 4 exponenciales; después 3 sumas en el numerador, 3 en el denominador y una "
        "división: **19 operaciones y 4 exponenciales**. Contamos cada exponencial como **4 operaciones**: "
        "`expf` se evalúa con una reducción de argumento y un polinomio corto, unas diez operaciones en la "
        "CPU, y en la GPU `__expf` son dos instrucciones de la unidad especial; 4 es un convenio intermedio "
        "que da las «unas 35» del enunciado: 19 + 4 · 4 = **35**.")
    m.p("**Bytes.** Suponemos que las tres filas que usa la plantilla (arriba, centro y abajo) están en la "
        "caché: con N = 8192 son 96 KiB, que caben en la L2 de cada núcleo. Entonces cada casilla trae de "
        "memoria un valor nuevo (la fila de abajo) y escribe uno. En la CPU la escritura provoca una lectura "
        "previa de la línea (*write-allocate*), así que son **12 B** en `float` y 24 B en `double`. En la "
        "GPU las escrituras de sectores completos no se leen antes: **8 B** por casilla. Ese 12 frente a 8 es un "
        "convenio declarado, y lo contrastamos: con 12 B por casilla el programa mueve "
        f"{num(t['cpu_bw'], 1)} GB/s, a un {pct(abs(100 * (1 - t['cpu_bw'] / t['cpu_stream_triada'])), 0)} de "
        f"la tríada de STREAM medida con el mismo modelo ({num(t['cpu_stream_triada'], 1)} GB/s); con 8 B "
        f"saldrían {num(t['cpu_bw'] * 8 / 12, 1)} GB/s, muy por debajo de lo que la máquina demuestra que puede "
        "mover.")
    m.tabla(["Caso", "Operaciones", "Bytes", "Intensidad (op/B)"], [
        ["Modo 0, CPU, float", "4", "12", num(4 / 12, 3)],
        ["Modo 0, CPU, double", "4", "24", num(4 / 24, 3)],
        ["Modo 0, GPU, float", "4", "8", num(4 / 8, 3)],
        ["Modo 1, CPU, float", "19 + 4 exp = 35", "12", num(35 / 12, 3)],
        ["Modo 1, CPU, double", "35", "24", num(35 / 24, 3)],
        ["Modo 1, GPU, float", "35", "8", num(35 / 8, 3)],
    ], pie="Operaciones, bytes por casilla e intensidad aritmética con nuestro convenio", clave="intensidad",
        alin="lrrr")
    m.h3("Los cuatro techos, medidos")
    m.tabla(["Techo", "Cómo se mide", "Valor"], [
        ["CPU, memoria", "TermoHPC en modo 0 con N = 8192, mejor nº de hilos, 12 B por casilla",
         f"**{num(t['cpu_bw'], 1)} GB/s**"],
        ["CPU, memoria (contraste)", "STREAM tríada en float, 12 B por elemento con lectura previa",
         f"{num(t['cpu_stream_triada'], 1)} GB/s"],
        ["CPU, memoria, 1 hilo", "TermoHPC secuencial con N = 8192", f"{num(t['cpu_bw_programa_1'], 1)} GB/s"],
        ["CPU, cálculo", "FMA AVX2 en registros, 12 hilos (máximo del barrido)", f"**{num(t['cpu_calculo'], 0)} GFLOP/s**"],
        ["CPU, cálculo, 1 hilo", "Lo mismo con un hilo", f"{num(t['cpu_calculo_1'], 0)} GFLOP/s"],
        ["CPU, escalar", "El mismo bucle sin vectorizar, 12 hilos", f"{num(t['cpu_escalar'], 0)} GFLOP/s"],
        ["CPU, expf (campaña)", "expf de glibc encadenada (cada llamada usa el resultado de la anterior), "
                                "12 hilos", f"{num(t['cpu_exp'], 2)} Gexp/s"],
        ["CPU, expf (comprobación)", "La misma prueba encadenada / con llamadas independientes, 12 hilos, "
                                     "medidas seguidas tras la campaña",
         (f"{num(A.comprobaciones()['expf'].get(('expf', 12)), 2)} / **{num(t['cpu_exp_indep'], 2)}** Gexp/s"
          if t.get("cpu_exp_indep") else "—")],
        ["GPU, memoria", "Kernel de copia sobre 256 MiB", f"**{num(t['gpu_copia'], 1)} GB/s**"],
        ["GPU, memoria (contraste)", "Kernel de TermoHPC con N = 8192, 8 B por casilla", f"{num(t['gpu_bw_programa'], 1)} GB/s"],
        ["GPU, cálculo", "FMA en registros", f"**{num(t['gpu_calculo'], 0)} GFLOP/s**"],
        ["GPU, exponencial", "__expf / expf en registros",
         f"{num(t['gpu_expf_rapida'], 0)} / {num(t['gpu_expf_precisa'], 0)} Gexp/s"],
    ], pie="Techos de la máquina, todos medidos. En negrita, los cuatro del diagrama", clave="techos",
        anchos=[2.2, 5, 2], alin="llr")
    m.salida("\n".join(bloque_orden("ejercicio6/salida_ej6.txt", rf"techos_gpu {o}\b", 130)
                       for o in ("ancho", "calculo", "exp")),
             pie="Salida de techos_gpu: ancho de banda con un kernel de copia, cálculo con FMA y las dos "
                 "exponenciales", clave="techosgpu")
    m.h3("El diagrama")
    m.figura(RES / "ejercicio6" / "roofline.png",
             "Roofline de la máquina con los cuatro techos medidos y las versiones paralelas (N = 4096). Lo que "
             "hay que mirar: tres puntos están sobre una rampa y el de la CPU en el modo 1 cae muy por debajo, "
             "justo bajo la línea de la expf", clave="roofline")
    m.tabla(["Punto", "I (op/B)", "GOP/s", "Techo alcanzable", "% del techo", "GB/s equivalentes", "Diagnóstico"],
            [[p["nombre"], num(p["I"], 3), num(p["GOPs"], 1), num(p["alcanzable"], 1), pct(p["pct"], 0),
              num(p["GBs"], 1), _diagnostico(p, t)] for p in puntos],
            pie="Puntos del roofline: rendimiento medido, techo alcanzable a su intensidad y diagnóstico",
            clave="puntos", anchos=[2.3, 0.8, 0.9, 1.0, 0.9, 1.0, 2.6], alin="lrrrrrl", tam=16)
    m.figura(RES / "ejercicio6" / "roofline_precision.png",
             "Roofline de un solo núcleo con la referencia en float y en double. Lo que hay que mirar: al pasar a "
             "float el punto se desplaza a la derecha por la rampa", clave="rooflineprec")

    m.h2("6.4 Análisis y justificación")
    m.h3("El diagnóstico de cada punto")
    cpu0 = next((p for p in puntos if p["nombre"].startswith("CPU modo 0")), None)
    cpu1 = next((p for p in puntos if p["nombre"].startswith("CPU modo 1")), None)
    gpu0 = next((p for p in puntos if p["nombre"].startswith("GPU modo 0")), None)
    gpu1 = next((p for p in puntos if p["nombre"].startswith("GPU modo 1 (exp r")), None)
    codo_c = t["cpu_calculo"] / t["cpu_bw"]
    codo_g = t["gpu_calculo"] / t["gpu_bw"]
    m.p(f"Los codos están en {num(codo_c, 1)} op/B en la CPU y {num(codo_g, 1)} op/B en la GPU: cualquier "
        "punto a la izquierda está, como mucho, limitado por la memoria.")
    if cpu0:
        m.p(f"**CPU, modo 0** (I = {num(cpu0['I'], 2)}): está {num(codo_c / cpu0['I'], 0)} veces a la izquierda del "
            f"codo y alcanza el {pct(cpu0['pct'], 0)} de la rampa. **Limitado por memoria**: el rendimiento máximo "
            f"es {num(cpu0['alcanzable'], 1)} GOP/s, el {pct(100 * cpu0['alcanzable'] / t['cpu_calculo'], 1)} de "
            "la potencia de cálculo de la CPU, y no es un fallo: es lo que le pasa a cualquier núcleo de "
            "intensidad tan baja.")
    if gpu0:
        m.p(f"**GPU, modo 0** (I = {num(gpu0['I'], 2)}): alcanza el {pct(gpu0['pct'], 0)} de su rampa. **Limitado "
            "por memoria**, y prácticamente en el techo: el kernel mueve los mismos GB/s que un kernel de copia."
            + (" Que salga un poco por encima del 100 % indica que parte de las lecturas se sirven desde la L2 "
               "y el tráfico real con la memoria es algo menor de 8 B por casilla." if gpu0["pct"] > 100 else ""))
    if gpu1:
        m.p(f"**GPU, modo 1** (I = {num(gpu1['I'], 2)}): también sobre la rampa ({pct(gpu1['pct'], 0)}), con el "
            "mismo número de casillas por segundo que el modo 0. **Limitado por memoria**: su intensidad está "
            f"{num(codo_g / gpu1['I'], 0)} veces por debajo del codo, así que las 35 operaciones se hacen mientras "
            "se espera a la memoria, y da igual usar la exponencial rápida o la precisa.")
    comp = A.comprobaciones()
    ex = comp["expf"]
    if cpu1 and ex.get(("expf_indep", 12)):
        e1, e12 = ex[("expf_indep", 1)], ex[("expf_indep", 12)]
        p1, p12 = ex.get(("plantilla_modo1", 1)), ex.get(("plantilla_modo1", 12))
        q1 = next((q for q in comp["puntos"] if q["hilos"] == 1), None)
        q12 = next((q for q in comp["puntos"] if q["hilos"] == 12), None)
        lim = e12 / 4 * A.OPS[1]
        m.p(f"**CPU, modo 1** (I = {num(cpu1['I'], 2)}): cae muy por debajo de los dos techos, al "
            f"{pct(cpu1['pct'], 0)} del alcanzable. **Limitado por otra cosa: la exponencial de la biblioteca.** "
            "`expf` es una llamada a glibc que el compilador no vectoriza (sin `-ffast-math` no puede usar la "
            "versión vectorial), así que cada casilla paga cuatro llamadas escalares. Para demostrarlo medimos, "
            "seguidos, el ritmo de `expf` con llamadas independientes (como las cuatro de cada casilla), la "
            "plantilla del modo 1 con los datos en caché y el propio programa:")
        m.tabla(["Medida", "1 hilo", "12 hilos"], [
            ["expf con llamadas independientes (Gexp/s)", num(e1, 3), num(e12, 3)],
            ["Límite del modo 1 si solo costaran las 4 expf (Gcasillas/s)", f"**{num(e1 / 4, 3)}**",
             f"**{num(e12 / 4, 3)}**"],
            ["Plantilla del modo 1 con los datos en caché (Gcasillas/s)", num(p1, 3), num(p12, 3)],
            ["Programa real con la malla en memoria (Gcasillas/s)",
             f"{num(q1['Gcasillas'], 3)} (N = {q1['N']})" if q1 else "—",
             f"{num(q12['Gcasillas'], 3)} (N = {q12['N']})" if q12 else "—"],
        ], pie="El modo 1 en la CPU frente al ritmo de expf, medido todo seguido "
               "(resultados/comprobaciones/)", clave="expf", anchos=[5.5, 1.8, 1.8], alin="lrr")
        m.p(f"Con un hilo, la plantilla en caché va a {num(p1, 3)} Gcasillas/s y el ritmo de `expf` dividido "
            f"entre cuatro da {num(e1 / 4, 3)}: las cuatro exponenciales son prácticamente todo el coste de una "
            "casilla. El programa real, con la malla en memoria, llega al "
            + (f"{pct(100 * q1['Gcasillas'] / (e1 / 4), 0)} de ese ritmo con un hilo y al "
               f"{pct(100 * q12['Gcasillas'] / (e12 / 4), 0)} con 12" if q1 and q12 else "mismo ritmo")
            + ": la memoria no le frena. En el diagrama, la línea de `expf` con 12 hilos queda en "
              f"{num(lim, 1)} GOP/s y el punto de la campaña, en {num(cpu1['GOPs'], 1)} GOP/s "
              f"({pct(100 * cpu1['GOPs'] / lim, 0)} de ella). Esa es la línea que lo frena, no la memoria ni "
              "la potencia bruta.")
        if t.get("cpu_exp") and ex.get(("expf", 12)):
            m.p("Esta comprobación resuelve una incoherencia de la campaña. Allí medimos `expf` encadenando "
                "cada llamada con el resultado de la anterior, y dio "
                f"{num(t['cpu_exp'], 2)} Gexp/s con 12 hilos: una línea que quedaba por *debajo* del punto, lo "
                "que no puede ser si es un límite. Sospechamos primero del encadenamiento, que mide sobre todo la "
                "latencia de `expf`. Pero repetida justo antes que la variante independiente, la prueba "
                f"encadenada dio {num(ex[('expf', 12)], 2)} Gexp/s y la independiente {num(e12, 2)}: el "
                f"encadenamiento solo explica un {pct(100 * (e12 / ex[('expf', 12)] - 1), 0)}, y el resto es que "
                "la máquina estaba en otro estado. Con 12 hilos y "
                "cálculo intenso, el ritmo de este portátil varía mucho de un momento a otro (lo cuantificamos "
                "en el Ejercicio 5), así que un límite y un punto solo se pueden comparar si se miden seguidos. "
                "Por eso la comparación que vale es la de la tabla anterior. En el diagrama dibujamos la línea de "
                "la comprobación junto al punto de la campaña, y la relación es la misma: el punto queda justo "
                "por debajo de la línea.")
    elif cpu1:
        m.p(f"**CPU, modo 1** (I = {num(cpu1['I'], 2)}): cae muy por debajo de los dos techos, al "
            f"{pct(cpu1['pct'], 0)} del alcanzable: **limitado por la exponencial de la biblioteca**, que se "
            "evalúa con cuatro llamadas escalares por casilla.")
    m.h3("La consecuencia práctica")
    m.tabla(["Caso", "Tendría sentido", "Sería una pérdida de tiempo"], [
        ["Modo 0, CPU", "Mover menos bytes: escritura no temporal (de 12 a 8 B por casilla, hasta 1,5× en teoría; "
                        "la variante it4_nt del Lab 1 dio 1,44× con 8 hilos) o bloqueo temporal (varias "
                        "iteraciones sobre un trozo que quepa en la caché)",
         "Vectorizar mejor, quitar operaciones, añadir hilos más allá de los que saturan el bus"],
        ["Modo 0, GPU", "Bloqueo temporal (varias iteraciones por lectura) o pasar a half: lo único que mueve el "
                        "punto es reducir bytes", "Memoria compartida para reutilizar vecinas: la L1 y la L2 ya "
                                                   "la dan y el kernel ya está al 100 % del ancho de banda"],
        ["Modo 1, CPU", "Una exponencial vectorizada (libmvec con -ffast-math, o un polinomio con AVX2): hasta 8 "
                        "exponenciales por instrucción; y más hilos, porque el cálculo sí escala",
         "Reducir bytes o escritura no temporal: el punto no está en la rampa"],
        ["Modo 1, GPU", "Lo mismo que en el modo 0: reducir bytes", "Acelerar la exponencial: ya sale gratis"],
    ], pie="Optimizaciones con sentido y sin sentido según la posición en el roofline", clave="consecuencia",
        anchos=[1.3, 4.3, 3.6], alin="lll", tam=16)
    m.h3("El cambio de precisión, visto en el diagrama")
    f0 = next((p for p in puntos if p["nombre"] == "1 núcleo, modo 0, float"), None)
    d0 = next((p for p in puntos if p["nombre"] == "1 núcleo, modo 0, double"), None)
    f1 = next((p for p in puntos if p["nombre"] == "1 núcleo, modo 1, float"), None)
    d1 = next((p for p in puntos if p["nombre"] == "1 núcleo, modo 1, double"), None)
    if f0 and d0:
        pred = f0["I"] / d0["I"]
        med = d0["t"] / f0["t"]
        m.p(f"Al pasar de `double` a `float` las operaciones por casilla no cambian y los bytes se reducen a la "
            f"mitad: la intensidad se **duplica** ({num(d0['I'], 3)} → {num(f0['I'], 3)} op/B en el modo 0) y "
            "el punto se mueve a la derecha. Como está sobre la rampa, cuya pendiente es 1 en escala "
            f"logarítmica, el rendimiento alcanzable también se duplica: el diagrama predice un cociente de "
            f"tiempos de {num(pred, 2)}. Con N = 4096 en un núcleo medimos {num(med, 2)}: "
            + ("el diagrama acierta." if abs(med - pred) / pred < 0.15 else
               "el diagrama acierta en el orden pero no en el detalle, porque no modela los efectos de caché "
               "del Ejercicio 1."))
    if f1 and d1:
        m.p(f"En el modo 1 el punto también se mueve a la derecha ({num(d1['I'], 2)} → {num(f1['I'], 2)} op/B), "
            "pero eso no lo acelera en la misma proporción, porque no está sobre la rampa: el cociente medido "
            f"es {num(d1['t'] / f1['t'], 2)}, el de `exp` frente a `expf`.")
    m.h3("La predicción de la ventaja de la GPU")
    fs = A.ej4_fases("media", 0)
    b7 = A.ej7_barrido().get(0)
    if fs and b7 and t.get("gpu_bw") and t.get("cpu_bw"):
        ratio_bw = t["gpu_bw"] / t["cpu_bw"]
        pred = (t["gpu_bw"] / 8) / (t["cpu_bw"] / 12)
        g8 = next((f for f in fs if f["N"] == 8192), fs[-1])
        omp = next((f for f in b7["filas"] if f["N"] == g8["N"]), None)
        if omp and omp["omp"]:
            k = omp["omp"] / g8["t_calculo_s"]
            tot = omp["omp"] / g8["total"]
            m.p(f"El cociente de anchos de banda es {num(t['gpu_bw'], 1)} / {num(t['cpu_bw'], 1)} = "
                f"{num(ratio_bw, 2)}. Como en el modo 0 las dos plataformas están limitadas por memoria, la "
                "ventaja en casillas por segundo es ese cociente corregido por los bytes por casilla (8 en la "
                f"GPU, 12 en la CPU): {num(ratio_bw, 2)} · 12 / 8 = **{num(pred, 2)}**. Con N = {g8['N']}, "
                f"frente a OpenMP con {b7['hilos']} hilos, medimos {num(k, 2)} solo con el kernel y "
                f"{num(tot, 2)} con las transferencias. "
                + ("La predicción acierta para el kernel" if abs(k - pred) / pred < 0.2 else
                   "La predicción se queda corta o se pasa para el kernel")
                + ", y la diferencia con la cifra con transferencias es exactamente el coste del bus, que el "
                  "roofline no ve. El enunciado esperaba una ventaja del orden de diez: con una GPU de portátil "
                  f"de entrada, con un bus de memoria de {g['bus']} bits, el cociente de anchos de banda es mucho "
                  "menor, y la ventaja con él.")
    m.h2("6.5 Conclusiones")
    m.lista([
        "Con nuestro convenio (exponencial = 4 operaciones; 12 B por casilla en la CPU y 8 en la GPU) las "
        "intensidades van de 0,33 a 4,4 op/B, todas a la izquierda de los dos codos.",
        "Tres de los cuatro puntos están sobre una rampa: limitados por memoria. El cuarto, la CPU en el modo 1, "
        "lo limita la exponencial de la biblioteca sin vectorizar.",
        "Para el modo 0 lo único que sirve es mover menos bytes; para el modo 1 en la CPU, una exponencial "
        "vectorizada; acelerar la exponencial en la GPU sería tiempo perdido.",
        "El paso a `float` duplica la intensidad y el diagrama predice el cociente 2 del Ejercicio 1; la "
        "ventaja de la GPU en el modo 0 sale del cociente de anchos de banda corregido por los bytes.",
    ])


def _diagnostico(p, t):
    if p["plataforma"] == "cpu1":
        return "memoria" if p["modo"] == 0 else "expf de biblioteca"
    if p["pct"] >= 70:
        return "memoria (sobre la rampa)" if p["I"] < (t["cpu_calculo"] / t["cpu_bw"] if p["plataforma"] == "cpu"
                                                      else t["gpu_calculo"] / t["gpu_bw"]) else "cálculo"
    return "otra cosa: expf de biblioteca" if p["modo"] == 1 else "por debajo del techo"
