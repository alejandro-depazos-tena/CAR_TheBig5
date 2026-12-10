#!/usr/bin/env python3
"""Laboratorio 2 · Tablas derivadas de los CSV, en Markdown.

Uso (desde Laboratorio2):  python3 src/tablas_lab2.py > docs/tablas_lab2.md
Son las mismas cifras que lleva la memoria; aquí se pueden regenerar y revisar
sin abrir el documento.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analisis_lab2 as A  # noqa: E402


def n(x, d=3):
    if x is None:
        return "—"
    if isinstance(x, str):
        return x
    return f"{x:.{d}f}".replace(".", ",")


def e(x):
    if x is None:
        return "—"
    return "0" if x == 0 else f"{x:.1e}".replace(".", ",")


def tabla(cab, filas):
    print("| " + " | ".join(cab) + " |")
    print("|" + "|".join("---" for _ in cab) + "|")
    for f in filas:
        print("| " + " | ".join(str(c) for c in f) + " |")
    print()


def ej1():
    print("## Ejercicio 1\n")
    p = A.ej1_precision()
    tabla(["N", "iter.", "modo", "t float (s)", "t double (s)", "cociente", "ns/casilla float", "ns/casilla double"],
          [[x["N"], x["iters"], x["modo"], n(x["t_float"]), n(x["t_double"]), n(x["cociente"], 2),
            n(x["ns_float"]), n(x["ns_double"])] for x in p])
    tabla(["N", "iter.", "modo", "t mín (s)", "mediana (s)", "máx (s)", "dispersión %", "ns/casilla"],
          [[x["N"], x["iters"], x["modo"], n(x["t_min_s"]), n(x["t_med_s"]), n(x["t_max_s"]),
            n(x["disp"], 1), n(x["ns"])] for x in A.ej1_partida()])
    tabla(["N", "iter.", "modo", "t secuencial (s)", "t OpenMP 1 hilo (s)", "sobrecarga %"],
          [[x["N"], x["iters"], x["modo"], n(x["t_seq"]), n(x["t_omp1"]), n(x["sobrecarga"], 1)]
           for x in A.ej1_omp_un_hilo()])


def ej2():
    print("## Ejercicio 2\n")
    for m, t in A.ej2_tabla_firmas().items():
        print(f"### Firmas, N=1024, 512 iteraciones, modo {m}\n")
        tabla(["versión", "suma", "norma", "máx", "err. rel. máx", "Delta campo", "casillas distintas", "veredicto"],
              [[x["etiqueta"], f"{x['fila']['suma']:.10f}", f"{x['fila']['norma']:.10f}",
                f"{x['fila']['maxabs']:.7f}", e(x["err"]), e(x["delta"]), x["distintas"], x["veredicto"]]
               for x in t])
    print("### Comparación mal hecha (float contra referencia double)\n")
    tabla(["modo", "tol. campo", "tol. rel.", "Delta", "err. suma", "veredicto"],
          [[f["modo"], e(f["tol_campo"]), e(f["tol_rel"]), e(f["delta_max"]), e(f["err_rel_suma"]),
            f["veredicto"]] for f in A.ej2_mala()])
    print("### Reparto que no divide\n")
    tabla(["versión", "N", "modo", "P", "Delta", "veredicto"],
          [[x["etiqueta"], x["N"], x["modo"], x["P"], e(x["delta"]), x["veredicto"]] for x in A.ej2_reparto()])
    print("### Repetibilidad (5 ejecuciones)\n")
    tabla(["versión", "ejecuciones", "firmas distintas", "suma"],
          [[x["etiqueta"], x["ejecuciones"], x["firmas_distintas"], f"{x['suma']:.10f}"]
           for x in A.ej2_repetibilidad()])


def ej3():
    print("## Ejercicio 3\n")
    tabla(["N", "iter.", "modo", "variante", "P", "t (s)", "t comm (s)", "% comm", "speedup", "µs comm/iter"],
          [[f["N"], f["iters"], f["modo"], f["variante"], f["procesos"], n(f["t_min_s"]), n(f["t_comm_s"]),
            n(100 * f["frac_comm"], 1), n(f["speedup"], 2), n(f["t_comm_iter_us"], 1)]
           for f in A.ej3_comunicacion()])
    pp = A.ej3_pingpong()
    if pp:
        print(f"Ping-pong: latencia {n(pp['alfa_us'], 3)} µs, ancho de banda máximo {n(pp['bw_GBs'], 2)} GB/s.\n")


def ej4():
    print("## Ejercicio 4\n")
    for var, m in (("media", 0), ("exp_rapida", 1), ("exp_precisa", 1), ("media+fijada", 0)):
        fs = A.ej4_fases(var, m)
        if not fs:
            continue
        print(f"### Fases, modo {m}, {var}\n")
        tabla(["N", "iter.", "subida (ms)", "cálculo (ms)", "bajada (ms)", "total (ms)", "% transf.", "µs/iter", "GB/s kernel"],
              [[f["N"], f["iters"], n(f["t_subida_s"] * 1e3), n(f["t_calculo_s"] * 1e3), n(f["t_bajada_s"] * 1e3),
                n(f["total"] * 1e3), n(f["pct_transf"], 1), n(f["us_iter"], 2), n(f["gbs_kernel"], 1)] for f in fs])
    print("### Geometría del bloque (N=4096)\n")
    tabla(["modo", "bloque", "µs/iter", "GB/s", "relativo a 32x8"],
          [[b["modo"], f"{b['bx']}x{b['by']}", n(b["us_iter"], 1), n(b["gbs"], 1), n(b["rel"], 2)]
           for b in A.ej4_bloques()])
    print("Lanzamiento y bus:", {k: n(v, 3) for k, v in A.ej4_lanzamiento().items()}, "\n")


def ej5():
    print("## Ejercicio 5\n")
    techo = A.ej5_techo()
    tabla(["hilos", "GFLOP/s", "aceleración"], [[f["hilos"], n(f["ritmo"], 1), n(f["aceleracion"], 2)] for f in techo])
    fu = A.ej5_fuerte()
    for (v, m), s in sorted((k, v) for k, v in fu.items() if k[0] != "seq"):
        print(f"### Fuerte, {v}, modo {m} (T1 = {n(fu[('seq', m)]['t_min_s'])} s)\n")
        tabla(["p", "t (s)", "S", "E", "Karp-Flatt", "dispersión %"],
              [[x["p"], n(x["t"]), n(x["S"], 2), n(x["E"], 2), n(x["kf"], 3), n(x["disp"], 1)] for x in s])
    if techo:
        tabla(["versión", "modo", "p", "S", "techo", "hueco", "hardware", "programa", "% hw", "% prog"],
              [[h["version"], h["modo"], h["p"], n(h["S"], 2), n(h["techo"], 2), n(h["hueco"], 2),
                n(h["hardware"], 2), n(h["programa"], 2), n(h["pct_hw"], 0), n(h["pct_prog"], 0)]
               for h in A.ej5_hueco(fu, techo)])
    for (v, m, n1), s in sorted(A.ej5_debil().items()):
        print(f"### Débil, {v}, modo {m}, N1={n1}\n")
        tabla(["p", "N", "t (s)", "T(1)/T(p)", "t seq (s)", "ns/casilla seq", "E paralela"],
              [[x["p"], x["N"], n(x["t"]), n(x["E_debil"], 2), n(x["t_seq"]), n(x["ns_seq"]), n(x["E_par"], 2)]
               for x in s])


def ej6():
    print("## Ejercicio 6\n")
    puntos, t = A.ej6_puntos()
    tabla(["techo", "valor"], [[k, n(v, 2) if isinstance(v, float) else v] for k, v in t.items()])
    tabla(["punto", "I (op/B)", "GOP/s", "alcanzable", "% del techo", "GB/s equivalentes"],
          [[p["nombre"], n(p["I"], 3), n(p["GOPs"], 2), n(p["alcanzable"], 2), n(p["pct"], 1), n(p["GBs"], 1)]
           for p in puntos])


def ej7():
    print("## Ejercicio 7\n")
    for m, d in A.ej7_barrido().items():
        print(f"### Modo {m} ({d['iters']} iteraciones; OpenMP {d['hilos']} hilos, MPI {d['procesos']} procesos)\n")
        tabla(["N", "secuencial", "OpenMP", "MPI", "GPU total", "GPU kernel", "GPU precisa"],
              [[f["N"], n(f["seq"], 4), n(f["omp"], 4), n(f["mpi"], 4), n(f["gpu"], 4), n(f["gpu_kernel"], 4),
                n(f["gpu_precisa"], 4)] for f in d["filas"]])


def reto():
    print("## Reto: híbrido\n")
    tabla(["modo", "total", "P x hilos", "t (s)", "S", "dispersión %"],
          [[f["modo"], f["total"], f"{f['procesos']}x{f['hilos']}", n(f["t_min_s"]), n(f["S"], 2), n(f["disp"], 1)]
           for f in A.ej_reto()])


if __name__ == "__main__":
    print("# Laboratorio 2 · Tablas derivadas de los CSV\n")
    print("Generado por `src/tablas_lab2.py`. Criterio: mínimo de las repeticiones.\n")
    for f in (ej1, ej2, ej3, ej4, ej5, ej6, ej7, reto):
        try:
            f()
        except Exception as ex:  # una sección sin datos no debe impedir las demás
            print(f"\n(sección {f.__name__} sin datos o incompleta: {ex!r})\n")
