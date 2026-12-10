#!/usr/bin/env python3
"""Laboratorio 2 · Gráficas de todos los ejercicios a partir de los CSV.

Uso (desde Laboratorio2):
    python3 src/graficas_lab2.py todas            # todas las figuras
    python3 src/graficas_lab2.py ej4 ej6          # solo algunas
    python3 src/graficas_lab2.py campo ref0.bin ref1.bin gpu1.bin gpu1p.bin
        (la usa scripts/ejecutar_ej2.sh con los volcados temporales)

Cada PNG se guarda en la carpeta de resultados de su ejercicio. Las que no
tienen datos todavía se omiten con un aviso.
"""

import math
import sys
from pathlib import Path

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter, LogLocator, NullFormatter
except ImportError:
    raise SystemExit("Falta matplotlib: sudo apt install python3-matplotlib")

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analisis_lab2 as A  # noqa: E402

RES = A.RES
C = {"seq": "#555555", "omp": "#1f77b4", "mpi": "#ff7f0e", "gpu": "#2ca02c",
     "gpu2": "#98df8a", "techo": "#d62728", "mem": "#9467bd", "ideal": "#000000"}
plt.rcParams.update({"font.size": 10, "axes.titlesize": 11, "figure.dpi": 110,
                     "savefig.dpi": 160, "savefig.bbox": "tight"})


def estilo(ax):
    ax.grid(color="#DDDDDD", linewidth=0.7, zorder=0, which="major")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)


def eje_n(ax, ns):
    ax.set_xscale("log", base=2)
    ax.set_xticks(ns)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{int(x)}"))
    ax.xaxis.set_minor_formatter(NullFormatter())


def guarda(fig, ruta):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(ruta)
    plt.close(fig)
    print(f"  {ruta.relative_to(A.L2)}")


def num(x, d=2):
    return f"{x:.{d}f}".replace(".", ",")


# --------------------------------------------------------------------------
# Ejercicio 2: el campo final y las diferencias de la GPU (volcados)
# --------------------------------------------------------------------------

def lee_volcado(ruta):
    import numpy as np
    with open(ruta, "rb") as f:
        f.read(8)
        n, it, modo, tam = np.frombuffer(f.read(16), dtype=np.int32)
        datos = np.frombuffer(f.read(), dtype=np.float32 if tam == 4 else np.float64)
    return datos.reshape(n, n).astype(np.float64), int(it), int(modo)


def campo(ref0, ref1, gpu1, gpu1p=None):
    import numpy as np
    u0, it, _ = lee_volcado(ref0)
    u1, _, _ = lee_volcado(ref1)
    fig, ax = plt.subplots(1, 3, figsize=(13, 4.0))
    for a, u, t in ((ax[0], u0, "Modo 0 (media lisa)"), (ax[1], u1, "Modo 1 (conductividad variable)")):
        im = a.imshow(u, cmap="inferno", vmin=20, vmax=100, origin="upper")
        a.set_title(f"{t}: campo tras {it} iteraciones")
        a.set_xlabel("columna j")
        a.set_ylabel("fila i")
        fig.colorbar(im, ax=a, label="temperatura (grados)", fraction=0.046)
    n = u0.shape[0]
    filas = np.arange(n)
    ax[2].plot(u0[:, n // 2], filas, color=C["omp"], label="modo 0")
    ax[2].plot(u1[:, n // 2], filas, color=C["techo"], label="modo 1")
    ax[2].invert_yaxis()
    ax[2].set_xlabel("temperatura en la columna central (grados)")
    ax[2].set_ylabel("fila i")
    ax[2].set_title("Perfil vertical en j = N/2")
    ax[2].legend()
    estilo(ax[2])
    guarda(fig, RES / "ejercicio2" / "campo_final.png")

    paneles = [(gpu1, "GPU, exponencial rápida (__expf)")]
    if gpu1p:
        paneles.append((gpu1p, "GPU, exponencial precisa (expf, sin FMA)"))
    fig, ax = plt.subplots(1, len(paneles), figsize=(5.6 * len(paneles), 4.4), squeeze=False)
    for a, (ruta, t) in zip(ax[0], paneles):
        g, _, _ = lee_volcado(ruta)
        d = np.abs(g - u1)
        im = a.imshow(d * 1e5, cmap="viridis", origin="upper", vmin=0, vmax=max(4.0, d.max() * 1e5))
        a.set_title(f"|u_GPU - u_ref| en el modo 1\n{t}: máx {d.max():.1e} grados".replace(".", ","))
        a.set_xlabel("columna j")
        a.set_ylabel("fila i")
        fig.colorbar(im, ax=a, label="diferencia (1e-5 grados)", fraction=0.046)
    guarda(fig, RES / "ejercicio2" / "diferencias_gpu_modo1.png")


# --------------------------------------------------------------------------
# Ejercicio 1
# --------------------------------------------------------------------------

def ej1():
    p = [x for x in A.ej1_precision() if x["modo"] == 0]
    if not p:
        print("  (ej1: sin datos)")
        return
    ns = [x["N"] for x in p]
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.0))
    ax[0].plot(ns, [x["ns_float"] for x in p], "o-", color=C["omp"], label="float (4 B por casilla)")
    ax[0].plot(ns, [x["ns_double"] for x in p], "s-", color=C["techo"], label="double (8 B por casilla)")
    for x in p:
        ax[0].annotate(f"{num(x['ns_float'])}", (x["N"], x["ns_float"]), textcoords="offset points",
                       xytext=(0, -14), ha="center", fontsize=8, color=C["omp"])
        ax[0].annotate(f"{num(x['ns_double'])}", (x["N"], x["ns_double"]), textcoords="offset points",
                       xytext=(0, 7), ha="center", fontsize=8, color=C["techo"])
    eje_n(ax[0], ns)
    ax[0].set_ylim(bottom=0)
    ax[0].set_xlabel("tamaño de la malla N")
    ax[0].set_ylabel("tiempo por casilla y paso (ns)")
    ax[0].set_title("Referencia secuencial, modo 0, 300 pasos")
    ax[0].legend(loc="center right")
    estilo(ax[0])
    ax[1].bar([str(n) for n in ns], [x["cociente"] for x in p], color=C["mem"], zorder=3)
    ax[1].axhline(2.0, color="k", linestyle="--", label="predicción por bytes: 2")
    for i, x in enumerate(p):
        ax[1].text(i, x["cociente"] + 0.05, num(x["cociente"]), ha="center", fontsize=9)
        ax[1].text(i, 0.12, f"{x['mb_float']:.0f} /\n{x['mb_double']:.0f} MB", ha="center",
                   fontsize=7.5, color="white")
    ax[1].set_xlabel("tamaño de la malla N")
    ax[1].set_ylabel("t(double) / t(float)")
    ax[1].set_title("Cociente de tiempos (las dos mallas ocupan float / double)")
    ax[1].legend(loc="upper right")
    estilo(ax[1])
    guarda(fig, RES / "ejercicio1" / "precision.png")

    part = [x for x in A.ej1_partida() if x["modo"] == 0]
    if part:
        fig, ax = plt.subplots(figsize=(6.2, 3.8))
        ns = [x["N"] for x in part]
        ax.bar([str(n) for n in ns], [x["ns"] for x in part], color=C["seq"], zorder=3)
        for i, x in enumerate(part):
            ax.text(i, x["ns"] * 1.02, f"{num(x['ns'], 3)} ns\n{num(x['t_min_s'], 3)} s",
                    ha="center", va="bottom", fontsize=8)
        ax.set_ylim(0, max(x["ns"] for x in part) * 1.3)
        ax.set_xlabel("tamaño de la malla N")
        ax.set_ylabel("tiempo por casilla y paso (ns)")
        ax.set_title("Tiempos de partida: secuencial float, modo 0, 200 iteraciones")
        estilo(ax)
        guarda(fig, RES / "ejercicio1" / "tiempos_partida.png")


# --------------------------------------------------------------------------
# Ejercicio 3
# --------------------------------------------------------------------------

def ej3():
    com = A.ej3_comunicacion()
    if not com:
        print("  (ej3: sin datos)")
        return
    fig, ax = plt.subplots(1, 2, figsize=(11.5, 4.2))
    series = [(2048, 300, 0, C["omp"], "N=2048, modo 0"), (8192, 100, 0, C["techo"], "N=8192, modo 0"),
              (2048, 50, 1, C["gpu"], "N=2048, modo 1")]
    for N, it, m, col, et in series:
        for var, ls, mk in (("bloqueante", "-", "o"), ("solape", "--", "^")):
            s = sorted([f for f in com if f["N"] == N and f["iters"] == it and f["modo"] == m
                        and f["variante"] == var], key=lambda f: f["procesos"])
            if not s:
                continue
            ps = [f["procesos"] for f in s]
            ax[0].plot(ps, [100 * f["frac_comm"] for f in s], ls, marker=mk, color=col,
                       label=f"{et} ({'Sendrecv' if var == 'bloqueante' else 'solape'})")
            ax[1].plot(ps, [f["speedup"] for f in s], ls, marker=mk, color=col)
    ax[0].set_xlabel("procesos P")
    ax[0].set_ylabel("tiempo en el intercambio de halos (%)")
    ax[0].set_title("Fracción del tiempo en comunicación (incluye la espera)")
    ax[0].set_xticks([1, 2, 4, 8, 12])
    ax[0].legend(fontsize=7.5)
    estilo(ax[0])
    ax[1].plot([1, 12], [1, 12], "k:", label="ideal")
    ax[1].set_xlabel("procesos P")
    ax[1].set_ylabel("speedup frente a MPI con P = 1")
    ax[1].set_title("Speedup de la versión MPI")
    ax[1].set_xticks([1, 2, 4, 8, 12])
    ax[1].legend()
    estilo(ax[1])
    guarda(fig, RES / "ejercicio3" / "comunicacion.png")

    # descomposición del tiempo por iteración (bloqueante, modo 0)
    fig, ax = plt.subplots(1, 2, figsize=(11, 3.8))
    for a, (N, it) in zip(ax, ((2048, 300), (8192, 100))):
        s = sorted([f for f in com if f["N"] == N and f["iters"] == it and f["modo"] == 0
                    and f["variante"] == "bloqueante"], key=lambda f: f["procesos"])
        if not s:
            continue
        x = [str(f["procesos"]) for f in s]
        calc = [f["t_calc"] / it * 1e3 for f in s]
        comm = [f["t_comm_s"] / it * 1e3 for f in s]
        a.bar(x, calc, color=C["omp"], label="cálculo", zorder=3)
        a.bar(x, comm, bottom=calc, color=C["mpi"], label="intercambio (+ espera)", zorder=3)
        for i, f in enumerate(s):
            a.text(i, calc[i] + comm[i], f"{100 * f['frac_comm']:.0f} %", ha="center", va="bottom", fontsize=8)
        a.set_xlabel("procesos P")
        a.set_ylabel("ms por iteración (proceso medio)")
        a.set_title(f"N = {N}, modo 0")
        a.legend(fontsize=8)
        estilo(a)
    guarda(fig, RES / "ejercicio3" / "calculo_y_comunicacion.png")

    pp = A.ej3_pingpong()
    if pp:
        fig, ax = plt.subplots(1, 2, figsize=(11, 3.8))
        b = [f["bytes"] for f in pp["filas"]]
        ax[0].loglog(b, [f["t_ida_us"] for f in pp["filas"]], "o-", color=C["mpi"])
        for N, col in ((2048, C["omp"]), (8192, C["techo"])):
            ax[0].axvline(4 * N, color=col, linestyle=":", label=f"una fila de N={N} ({4 * N // 1024} KiB)")
        ax[0].set_xlabel("tamaño del mensaje (bytes)")
        ax[0].set_ylabel("tiempo de ida (µs)")
        ax[0].set_title(f"Ping-pong: latencia ≈ {num(pp['alfa_us'], 2)} µs")
        ax[0].legend(fontsize=8)
        estilo(ax[0])
        for N, col in ((2048, C["omp"]), (8192, C["techo"])):
            mod = A.ej3_modelo_1d_2d(N, pp)
            ps = [x["P"] for x in mod]
            ax[1].plot(ps, [x["vol_1d"] * 4 / 1024 for x in mod], "-", color=col, label=f"1D (franjas), N={N}")
            ax[1].plot(ps, [x["vol_2d"] * 4 / 1024 for x in mod], "--", color=col, label=f"2D (cuadros), N={N}")
        ax[1].axvline(4, color="k", linestyle=":", linewidth=0.8)
        ax[1].text(4.2, ax[1].get_ylim()[1] * 0.5 if ax[1].get_ylim()[1] > 0 else 1, "P = 4", fontsize=8)
        ax[1].set_xscale("log", base=2)
        ax[1].set_yscale("log", base=2)
        ax[1].xaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{int(x)}"))
        ax[1].set_xlabel("procesos P")
        ax[1].set_ylabel("KiB enviados por proceso e iteración")
        ax[1].set_title("Volumen de halo por proceso: 1D frente a 2D")
        ax[1].legend(fontsize=7.5)
        estilo(ax[1])
        guarda(fig, RES / "ejercicio3" / "pingpong_1d_2d.png")


# --------------------------------------------------------------------------
# Ejercicio 4
# --------------------------------------------------------------------------

def ej4():
    f0 = A.ej4_fases("media", 0)
    if not f0:
        print("  (ej4: sin datos)")
        return
    ns = [f["N"] for f in f0]
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.2))
    x = [str(n) for n in ns]
    sub = [f["t_subida_s"] * 1e3 for f in f0]
    ker = [f["t_calculo_s"] * 1e3 for f in f0]
    baj = [f["t_bajada_s"] * 1e3 for f in f0]
    tot = [a + b + c for a, b, c in zip(sub, ker, baj)]
    ax[0].bar(x, [100 * a / t for a, t in zip(sub, tot)], color="#f5a623", label="subida (H2D)", zorder=3)
    ax[0].bar(x, [100 * b / t for b, t in zip(ker, tot)], bottom=[100 * a / t for a, t in zip(sub, tot)],
              color=C["gpu"], label="cálculo (kernels)", zorder=3)
    ax[0].bar(x, [100 * c / t for c, t in zip(baj, tot)],
              bottom=[100 * (a + b) / t for a, b, t in zip(sub, ker, tot)], color="#c47d0e",
              label="bajada (D2H)", zorder=3)
    for i, f in enumerate(f0):
        ax[0].text(i, 101, f"{f['pct_transf']:.0f}%", ha="center", fontsize=8)
    ax[0].set_ylim(0, 110)
    ax[0].set_xlabel("tamaño de la malla N")
    ax[0].set_ylabel("% del tiempo total de la GPU")
    ax[0].set_title("Reparto del tiempo (encima: % en transferencias)")
    ax[0].legend(fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=3)
    estilo(ax[0])
    ax[1].loglog(ns, sub, "o-", color="#f5a623", label="subida")
    ax[1].loglog(ns, ker, "s-", color=C["gpu"], label="cálculo (200 iteraciones)")
    ax[1].loglog(ns, baj, "^-", color="#c47d0e", label="bajada")
    ax[1].loglog(ns, tot, "k--", label="total")
    eje_n(ax[1], ns)
    ax[1].set_xlabel("tamaño de la malla N")
    ax[1].set_ylabel("tiempo (ms)")
    ax[1].set_title("Las tres fases, modo 0, bloque 32x8")
    ax[1].legend(fontsize=8)
    estilo(ax[1])
    guarda(fig, RES / "ejercicio4" / "fases.png")

    lz = A.ej4_lanzamiento()
    fig, ax = plt.subplots(figsize=(6.5, 4))
    ax.loglog(ns, [f["us_iter"] for f in f0], "o-", color=C["gpu"], label="cálculo por iteración, modo 0")
    f1 = A.ej4_fases("exp_rapida", 1)
    if f1:
        ax.loglog([f["N"] for f in f1], [f["us_iter"] for f in f1], "s--", color=C["gpu2"],
                  label="cálculo por iteración, modo 1")
    if "lanzamiento_encadenado" in lz:
        ax.axhline(lz["lanzamiento_encadenado"], color=C["techo"], linestyle=":",
                   label=f"lanzar un kernel vacío: {num(lz['lanzamiento_encadenado'], 1)} µs")
    eje_n(ax, ns)
    ax.set_xlabel("tamaño de la malla N")
    ax.set_ylabel("µs por iteración")
    ax.set_title("Coste por iteración frente al de lanzar")
    ax.legend(fontsize=8)
    estilo(ax)
    guarda(fig, RES / "ejercicio4" / "coste_lanzamiento.png")

    bl = [b for b in A.ej4_bloques() if b["modo"] == 0]
    if bl:
        fig, ax = plt.subplots(figsize=(11, 4))
        et = [f"{b['bx']}x{b['by']}" for b in bl]
        cols = [C["gpu"] if b["bx"] >= 32 else (C["omp"] if b["bx"] >= 8 else C["techo"]) for b in bl]
        ax.bar(et, [b["us_iter"] for b in bl], color=cols, zorder=3)
        for i, b in enumerate(bl):
            ax.text(i, b["us_iter"] * 1.01, f"{b['gbs']:.0f}\nGB/s", ha="center", va="bottom", fontsize=7.5)
        ax.set_ylim(0, max(b["us_iter"] for b in bl) * 1.18)
        ax.set_xlabel("geometría del bloque (ancho x alto)")
        ax.set_ylabel("µs por iteración (N = 4096)")
        ax.set_title("Geometría del bloque, modo 0 (verde: ancho ≥ 32; azul: 8 ≤ ancho < 32; rojo: ancho < 8)")
        estilo(ax)
        guarda(fig, RES / "ejercicio4" / "bloques.png")

    b7 = A.ej7_barrido()
    if b7:
        fig, ax = plt.subplots(1, 2, figsize=(12, 4.3))
        for a, m in zip(ax, (0, 1)):
            d = b7.get(m)
            if not d:
                continue
            fs = [f for f in d["filas"] if f["gpu"] and f["seq"]]
            ns = [f["N"] for f in fs]
            a.loglog(ns, [f["seq"] for f in fs], "o-", color=C["seq"], label="CPU secuencial")
            a.loglog(ns, [f["omp"] for f in fs], "s-", color=C["omp"], label=f"CPU OpenMP {d['hilos']} hilos")
            a.loglog(ns, [f["gpu"] for f in fs], "^-", color=C["gpu"], label="GPU con transferencias")
            a.loglog(ns, [f["gpu_kernel"] for f in fs], "^:", color=C["gpu2"], label="GPU, solo el kernel")
            notas = []
            for ref, col, nom in (("seq", C["seq"], "secuencial"), ("omp", C["omp"], "OpenMP")):
                xc = A.cruce(ns, [f[ref] for f in fs], [f["gpu"] for f in fs])
                if xc and xc > ns[0]:
                    a.axvline(xc, color=col, linestyle="--", linewidth=0.9)
                    a.text(xc * 1.06, 0.03, f"cruce con {nom}: N ≈ {xc:.0f}", fontsize=7.5, color=col,
                           rotation=90, va="bottom", transform=a.get_xaxis_transform())
                elif xc:
                    notas.append(f"la GPU gana a {nom} ya con N = {ns[0]}")
                else:
                    notas.append(f"la GPU no gana a {nom} en el barrido")
            if notas:
                a.text(0.98, 0.03, "\n".join(notas), transform=a.transAxes, ha="right", va="bottom",
                       fontsize=7.5, color="#444444")
            eje_n(a, ns)
            a.set_xlabel("tamaño de la malla N")
            a.set_ylabel("tiempo (s)")
            a.set_title(f"Modo {m}, {d['iters']} iteraciones")
            a.legend(fontsize=7.5, loc="upper left")
            estilo(a)
        guarda(fig, RES / "ejercicio4" / "punto_de_cruce.png")


# --------------------------------------------------------------------------
# Ejercicio 5
# --------------------------------------------------------------------------

def ej5():
    fu = A.ej5_fuerte()
    techo = A.ej5_techo()
    if not fu or not techo:
        print("  (ej5: sin datos)")
        return
    t6 = A.ej6_techos()
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.6))
    th = sorted(techo, key=lambda f: f["hilos"])
    for a, m in zip(ax, (0, 1)):
        a.plot([1, 24], [1, 24], "k:", label="ideal lineal")
        a.plot([f["hilos"] for f in th], [f["aceleracion"] for f in th], "D-", color=C["techo"],
               label="techo real medido (FMA en registros)")
        ex = A.comprobaciones()["expf"] if m == 1 else {}
        if ex.get(("expf_indep", 1)) and ex.get(("expf_indep", 12)):
            ae = ex[("expf_indep", 12)] / ex[("expf_indep", 1)]
            a.plot([12], [ae], "*", color=C["mem"], markersize=14, markeredgecolor="k",
                   label=f"techo del modo 1 con 12 hilos: expf escalar (comprobación) = {num(ae)}")
        tmem = A.ej5_techo_memoria(fu, t6) if m == 0 else None
        if tmem:
            a.axhline(tmem["techo"], color=C["mem"], linestyle="--",
                      label=f"techo de memoria: STREAM {num(tmem['stream'], 1)} / secuencial "
                            f"{num(tmem['bw1'], 1)} GB/s = {num(tmem['techo'])}")
        for v, col, mk in (("openmp", C["omp"], "o"), ("mpi", C["mpi"], "s")):
            s = fu.get((v, m), [])
            a.plot([x["p"] for x in s], [x["S"] for x in s], "-", marker=mk, color=col,
                   label="OpenMP" if v == "openmp" else "MPI")
        a.set_xticks([1, 2, 4, 6, 8, 10, 12, 16, 20, 24])
        a.set_xlabel("trabajadores (hilos o procesos)")
        a.set_ylabel("speedup frente a la referencia secuencial")
        seq = fu.get(("seq", m))
        a.set_title(f"Modo {m}: N = 2048, {seq['iters']} iteraciones (T1 = {num(seq['t_min_s'], 3)} s)")
        a.set_ylim(0, 13 if m == 1 else 8)
        a.legend(fontsize=7.5, loc="upper left")
        estilo(a)
    guarda(fig, RES / "ejercicio5" / "fuerte_speedup.png")

    fig, ax = plt.subplots(figsize=(7, 4))
    for m, ls in ((0, "-"), (1, "--")):
        for v, col, mk in (("openmp", C["omp"], "o"), ("mpi", C["mpi"], "s")):
            s = fu.get((v, m), [])
            ax.plot([x["p"] for x in s], [x["E"] for x in s], ls, marker=mk, color=col,
                    label=f"{'OpenMP' if v == 'openmp' else 'MPI'}, modo {m}")
    ax.axhline(1, color="k", linestyle=":")
    ax.set_xticks([1, 2, 4, 6, 8, 10, 12, 16, 20, 24])
    ax.set_xlabel("trabajadores")
    ax.set_ylabel("eficiencia E = S / p")
    ax.set_title("Eficiencia en la escalabilidad fuerte (N = 2048)")
    ax.legend(fontsize=8)
    estilo(ax)
    guarda(fig, RES / "ejercicio5" / "fuerte_eficiencia.png")

    db = A.ej5_debil()
    if db:
        fig, ax = plt.subplots(1, 2, figsize=(12, 4.3))
        estilos = {(0, 1024): "-", (0, 2048): "--", (1, 1024): ":"}
        for (v, m, n1), s in sorted(db.items()):
            col = C["omp"] if v == "openmp" else C["mpi"]
            ax[0].plot([x["p"] for x in s], [x["t"] / s[0]["t"] for x in s], estilos.get((m, n1), "-"),
                       marker="o" if v == "openmp" else "s", color=col,
                       label=f"{'OpenMP' if v == 'openmp' else 'MPI'}, modo {m}, N1={n1}")
        ax[0].axhline(1, color="k", linestyle=":", label="ideal: el mismo tiempo")
        ax[0].plot([1, 12], [1, 12], color="#999999", linestyle="--", linewidth=1,
                   label="sin paralelismo: T(p) = p·T(1)")
        ax[0].set_yscale("log", base=2)
        ax[0].yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
        ax[0].set_xticks([1, 2, 4, 8, 12])
        ax[0].set_xlabel("trabajadores p (N = N1·√p)")
        ax[0].set_ylabel("T(p) / T(1) (escala logarítmica)")
        ax[0].set_title("Escalabilidad débil: tiempo relativo")
        ax[0].legend(fontsize=7)
        estilo(ax[0])
        vistos = {}
        for (v, m, n1), s in db.items():
            if m != 0:
                continue
            for x in s:
                if x["ns_seq"]:
                    vistos[x["N"]] = x["ns_seq"]
        ns = sorted(vistos)
        ax[1].plot(ns, [vistos[n] for n in ns], "o-", color=C["seq"])
        for n in ns:
            ax[1].annotate(f"{2 * n * n * 4 / 2 ** 20:.0f} MB", (n, vistos[n]), textcoords="offset points",
                           xytext=(0, 6), ha="center", fontsize=7)
        ax[1].set_xlabel("N")
        ax[1].set_ylabel("secuencial: ns por casilla y paso")
        ax[1].set_title("Coste por casilla del secuencial en cada N (modo 0)\n(etiqueta: memoria de las dos mallas; L3 = 12 MB)")
        ax[1].set_ylim(bottom=0)
        estilo(ax[1])
        guarda(fig, RES / "ejercicio5" / "debil.png")


# --------------------------------------------------------------------------
# Ejercicio 6
# --------------------------------------------------------------------------

def _rampa(ax, bw, pico, color, etiqueta, x0=0.05, x1=200):
    import numpy as np
    xs = np.logspace(math.log10(x0), math.log10(x1), 200)
    ax.loglog(xs, [min(pico, bw * x) for x in xs], "-", color=color, linewidth=2, label=etiqueta)


def ej6():
    puntos, t = A.ej6_puntos()
    if not puntos or not t.get("cpu_bw") or not t.get("gpu_bw"):
        print("  (ej6: sin datos)")
        return
    fig, ax = plt.subplots(figsize=(9.5, 6))
    _rampa(ax, t["gpu_bw"], t["gpu_calculo"], C["gpu"],
           f"techo GPU: {num(t['gpu_bw'], 1)} GB/s, {num(t['gpu_calculo'], 0)} GFLOP/s")
    _rampa(ax, t["cpu_bw"], t["cpu_calculo"], C["omp"],
           f"techo CPU (12 hilos): {num(t['cpu_bw'], 1)} GB/s, {num(t['cpu_calculo'], 0)} GFLOP/s")
    if t.get("cpu_escalar"):
        ax.axhline(t["cpu_escalar"], color=C["omp"], linestyle=":", linewidth=1,
                   label=f"CPU escalar (sin vectorizar): {num(t['cpu_escalar'], 0)} GFLOP/s")
    exp12 = t.get("cpu_exp_indep") or t.get("cpu_exp")
    if exp12:
        lim = exp12 / 4 * A.OPS[1]
        ax.axhline(lim, color=C["mem"], linestyle="-.", linewidth=1.2,
                   label=f"CPU, modo 1: límite de la expf de glibc, 12 hilos ({num(exp12, 2)} Gexp/s → "
                         f"{num(lim, 1)} GOP/s)")
    desplaz = {"GPU modo 1 (exp rápida)": (12, 6), "GPU modo 1 (exp precisa)": (12, -20), "CPU modo 0": (8, -20)}
    marcas = {"CPU modo 0": ("o", C["omp"]), "CPU modo 1": ("s", C["omp"]),
              "GPU modo 0": ("o", C["gpu"]), "GPU modo 1 (exp rápida)": ("s", C["gpu"]),
              "GPU modo 1 (exp precisa)": ("D", C["gpu2"])}
    for p in puntos:
        if p["plataforma"] == "cpu1":
            continue
        clave = next((k for k in marcas if p["nombre"].startswith(k)), None)
        mk, col = marcas.get(clave, ("x", "k"))
        ax.loglog(p["I"], p["GOPs"], mk, color=col, markersize=10, markeredgecolor="k", zorder=5, alpha=0.85)
        ax.annotate(f"{p['nombre']}: {num(p['GOPs'], 1)} GOP/s ({p['pct']:.0f} % del techo)",
                    (p["I"], p["GOPs"]), textcoords="offset points", xytext=desplaz.get(clave, (12, -4)),
                    fontsize=8)
    for nombre, bw, pico, col in (("CPU", t["cpu_bw"], t["cpu_calculo"], C["omp"]),
                                  ("GPU", t["gpu_bw"], t["gpu_calculo"], C["gpu"])):
        codo = pico / bw
        ax.axvline(codo, color=col, linestyle="--", linewidth=0.7)
        ax.text(codo * 1.05, 1.2, f"codo {nombre}\n{num(codo, 1)} op/B", fontsize=7.5, color=col)
    ax.set_xlim(0.05, 200)
    ax.set_ylim(1, 2e4)
    ax.set_xlabel("intensidad aritmética (operaciones por byte)")
    ax.set_ylabel("rendimiento (GOP/s)")
    ax.set_title("Roofline con los cuatro techos medidos (N = 4096)")
    ax.legend(fontsize=8, loc="upper left")
    estilo(ax)
    guarda(fig, RES / "ejercicio6" / "roofline.png")

    uno = [p for p in puntos if p["plataforma"] == "cpu1"]
    if uno and t.get("cpu_bw_programa_1") and t.get("cpu_calculo_1"):
        fig, ax = plt.subplots(figsize=(9, 5.5))
        _rampa(ax, t["cpu_bw_programa_1"], t["cpu_calculo_1"], C["omp"],
               f"un núcleo: {num(t['cpu_bw_programa_1'], 1)} GB/s, {num(t['cpu_calculo_1'], 0)} GFLOP/s (FMA AVX2)",
               x0=0.05, x1=100)
        if t.get("cpu_escalar_1"):
            ax.axhline(t["cpu_escalar_1"], color=C["omp"], linestyle=":",
                       label=f"un núcleo, escalar: {num(t['cpu_escalar_1'], 1)} GFLOP/s")
        if t.get("cpu_plantilla1_1"):
            v = t["cpu_plantilla1_1"] * 35
            ax.axhline(v, color=C["techo"], linestyle="-.",
                       label=f"modo 1 con los datos en caché: {num(v, 1)} GOP/s")
        for p in uno:
            col = C["omp"] if p["real"] == "float" else C["techo"]
            mk = "o" if p["modo"] == 0 else "s"
            ax.loglog(p["I"], p["GOPs"], mk, color=col, markersize=10, markeredgecolor="k", zorder=5)
            ax.annotate(f"{p['nombre']}\n{num(p['GOPs'], 2)} GOP/s", (p["I"], p["GOPs"]),
                        textcoords="offset points", xytext=(10, -10 if p["real"] == "double" else 4), fontsize=8)
        ax.set_xlim(0.05, 100)
        ax.set_ylim(0.1, 500)
        ax.set_xlabel("intensidad aritmética (operaciones por byte)")
        ax.set_ylabel("rendimiento (GOP/s)")
        ax.set_title("Un solo núcleo: el cambio de double a float en el roofline")
        ax.legend(fontsize=8, loc="upper left")
        estilo(ax)
        guarda(fig, RES / "ejercicio6" / "roofline_precision.png")


# --------------------------------------------------------------------------
# Ejercicio 7 y reto
# --------------------------------------------------------------------------

def ej7():
    b7 = A.ej7_barrido()
    if not b7 or not b7.get(0, {}).get("filas"):
        print("  (ej7: sin datos)")
        return
    fig, ax = plt.subplots(1, 2, figsize=(12.5, 4.8))
    for a, m in zip(ax, (0, 1)):
        d = b7.get(m)
        if not d:
            continue
        fs = d["filas"]
        ns = [f["N"] for f in fs]
        a.loglog(ns, [f["seq"] for f in fs], "o-", color=C["seq"], label="secuencial")
        a.loglog(ns, [f["omp"] for f in fs], "s-", color=C["omp"], label=f"OpenMP ({d['hilos']} hilos)")
        a.loglog(ns, [f["mpi"] for f in fs], "D-", color=C["mpi"], label=f"MPI ({d['procesos']} procesos)")
        a.loglog(ns, [f["gpu"] for f in fs], "^-", color=C["gpu"],
                 label="GPU con transferencias" + (" (exp rápida)" if m == 1 else ""))
        if m == 1 and any(f["gpu_precisa"] for f in fs):
            a.loglog(ns, [f["gpu_precisa"] for f in fs], "v--", color=C["gpu2"], label="GPU (exp precisa)")
        eje_n(a, ns)
        a.set_xlabel("tamaño de la malla N")
        a.set_ylabel("tiempo (s)")
        a.set_title(f"Modo {m}, {d['iters']} iteraciones")
        a.legend(fontsize=8)
        estilo(a)
    guarda(fig, RES / "ejercicio7" / "comparacion.png")


def reto():
    r = A.ej_reto()
    if not r:
        print("  (reto: sin datos)")
        return
    fig, ax = plt.subplots(1, 2, figsize=(12, 4))
    for a, m in zip(ax, (0, 1)):
        for total, col in ((12, C["omp"]), (8, C["mpi"])):
            s = sorted([f for f in r if f["modo"] == m and f["total"] == total], key=lambda f: f["procesos"])
            a.plot([f"{f['procesos']}x{f['hilos']}" for f in s], [f["S"] for f in s], "o-", color=col,
                   label=f"{total} trabajadores")
        a.set_xlabel("procesos x hilos")
        a.set_ylabel("speedup frente al secuencial")
        a.set_title(f"Híbrido MPI + OpenMP, modo {m}, N = 2048")
        a.legend(fontsize=8)
        estilo(a)
    guarda(fig, RES / "reto" / "hibrido.png")


FIGURAS = {"ej1": ej1, "ej3": ej3, "ej4": ej4, "ej5": ej5, "ej6": ej6, "ej7": ej7, "reto": reto}

if __name__ == "__main__":
    args = sys.argv[1:] or ["todas"]
    if args[0] == "campo":
        campo(*args[1:])
    else:
        for nombre in (FIGURAS if "todas" in args else args):
            print(f"[{nombre}]")
            try:
                FIGURAS[nombre]()
            except Exception as e:  # una figura rota no debe impedir las demás
                print(f"  ERROR en {nombre}: {e!r}")
                if "--estricto" in sys.argv:
                    raise
