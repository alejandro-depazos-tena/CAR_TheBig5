"""Resumen y grafica de speedup del ejercicio 5 (Practica 4).

Lee resultados/ejercicio5/tiempos.csv, que escribe ejecutar_ej5.sh, y genera en
la misma carpeta:
    resumen.csv           una fila por configuracion: tiempo minimo y mediano,
                          repeticiones y speedup frente a calor_sec
    correccion.csv        posiciones distintas (la peor de todas las
                          ejecuciones) y suma frente a la del secuencial
    grafica_speedup.png   speedup frente a calor_sec, con la diagonal ideal

Desde PracticaT4:
    python src/ejercicio5/grafica_ej5.py
"""

import argparse
import csv
import statistics
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # guarda la imagen sin necesitar ventana
import matplotlib.pyplot as plt

# Los mismos colores que la grafica del ejercicio 1.
AZUL = "#2a78d6"
GRIS_IDEAL = "#8a8984"
TEXTO = "#0b0b0b"
TEXTO_2 = "#52514e"
REJILLA = "#e4e3df"


def coma(valor, decimales):
    return f"{valor:.{decimales}f}".replace(".", ",")


def leer(ruta):
    secuencial = []
    paralelo = defaultdict(list)
    with ruta.open(newline="", encoding="utf-8") as fichero:
        for fila in csv.DictReader(fichero):
            if fila["programa"] == "calor_sec":
                secuencial.append(fila)
            else:
                paralelo[int(fila["procesos"])].append(fila)
    if not secuencial:
        raise ValueError("Falta calor_sec en tiempos.csv: es la referencia del speedup.")
    return secuencial, dict(sorted(paralelo.items()))


def resumir(secuencial, paralelo, carpeta):
    tiempos_sec = [float(f["tiempo_s"]) for f in secuencial]
    t_sec = min(tiempos_sec)
    filas = [{
        "programa": "calor_sec", "procesos": 1,
        "t_min_s": f"{t_sec:.4f}",
        "t_mediana_s": f"{statistics.median(tiempos_sec):.4f}",
        "repeticiones": len(tiempos_sec),
        "speedup_vs_calor_sec": "1.00",
    }]
    for p, ejecuciones in paralelo.items():
        tiempos = [float(f["tiempo_s"]) for f in ejecuciones]
        filas.append({
            "programa": "p4_ej5", "procesos": p,
            "t_min_s": f"{min(tiempos):.4f}",
            "t_mediana_s": f"{statistics.median(tiempos):.4f}",
            "repeticiones": len(tiempos),
            "speedup_vs_calor_sec": f"{t_sec / min(tiempos):.2f}",
        })
    with (carpeta / "resumen.csv").open("w", newline="", encoding="utf-8") as fichero:
        escritor = csv.DictWriter(fichero, fieldnames=list(filas[0]))
        escritor.writeheader()
        escritor.writerows(filas)

    correccion = []
    suma_sec = {f["suma"] for f in secuencial}
    for p, ejecuciones in paralelo.items():
        correccion.append({
            "procesos": p,
            "ejecuciones": len(ejecuciones),
            "posiciones_distintas_max": max(int(f["posiciones_distintas"]) for f in ejecuciones),
            "sumas_distintas_vistas": len({f["suma"] for f in ejecuciones}),
            "suma": ejecuciones[0]["suma"],
            "suma_secuencial": ejecuciones[0]["suma_secuencial"],
        })
    with (carpeta / "correccion.csv").open("w", newline="", encoding="utf-8") as fichero:
        escritor = csv.DictWriter(fichero, fieldnames=list(correccion[0]))
        escritor.writeheader()
        escritor.writerows(correccion)

    print(f"calor_sec: minimo {t_sec:.4f} s de {len(tiempos_sec)} ejecuciones; "
          f"suma(s) {', '.join(sorted(suma_sec))}")
    for f in filas[1:]:
        print(f"  P = {f['procesos']:2d}: {f['t_min_s']} s (mediana {f['t_mediana_s']}), "
              f"speedup {f['speedup_vs_calor_sec']}, {f['repeticiones']} repeticiones")
    for c in correccion:
        print(f"  P = {c['procesos']:2d}: posiciones distintas (peor caso) "
              f"{c['posiciones_distintas_max']}, suma {c['suma']} frente a {c['suma_secuencial']}")
    return filas


def dibujar(filas, carpeta):
    paralelas = [f for f in filas if f["programa"] == "p4_ej5"]
    procesos = [f["procesos"] for f in paralelas]
    speedup = [float(f["speedup_vs_calor_sec"]) for f in paralelas]
    reps = paralelas[0]["repeticiones"]
    reps_sec = filas[0]["repeticiones"]
    pmax = max(procesos)

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11,
                         "text.color": TEXTO, "axes.labelcolor": TEXTO_2,
                         "xtick.color": TEXTO_2, "ytick.color": TEXTO_2})
    fig, ax = plt.subplots(figsize=(9, 5.8))
    fig.subplots_adjust(left=0.09, right=0.80, bottom=0.18, top=0.86)

    ax.plot([1, pmax], [1, pmax], color=GRIS_IDEAL, lw=1.5, ls=(0, (5, 4)), zorder=2)
    ax.annotate("ideal (S = P)", xy=(pmax, pmax), xytext=(pmax + 0.4, pmax),
                color=TEXTO_2, fontsize=10, va="center", annotation_clip=False)

    ax.plot(procesos, speedup, color=AZUL, lw=2, marker="o", ms=7,
            markeredgecolor="white", markeredgewidth=1.5,
            solid_capstyle="round", solid_joinstyle="round", zorder=3)
    # Etiquetas solo en el mejor punto y en el ultimo; el resto esta en la tabla.
    mejor = max(range(len(speedup)), key=lambda i: speedup[i])
    for i in sorted({mejor, len(speedup) - 1}):
        ax.annotate(f"{coma(speedup[i], 2)}×", xy=(procesos[i], speedup[i]),
                    xytext=(0, 10), textcoords="offset points", ha="center",
                    color=TEXTO, fontsize=10)
    ax.annotate("p4_ej5", xy=(pmax, speedup[-1]),
                xytext=(pmax + 0.4, speedup[-1]), color=TEXTO, fontsize=10,
                va="center", annotation_clip=False)

    ax.set_xticks(procesos)
    ax.set_xlim(0.5, pmax + 0.3)
    ax.set_ylim(0, pmax + 0.5)
    ax.set_yticks(range(0, pmax + 1, 2))
    ax.set_xlabel("número de procesos MPI (P)", labelpad=8)
    ax.set_ylabel("speedup  T(calor_sec) / T(P)  (adimensional)", labelpad=8)
    ax.grid(axis="y", color=REJILLA, lw=1)
    ax.set_axisbelow(True)
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    for lado in ("left", "bottom"):
        ax.spines[lado].set_color(REJILLA)

    fig.text(0.09, 0.95, "Ejercicio 5 · speedup de la difusión de calor con MPI",
             fontsize=13, weight="bold", color=TEXTO)
    fig.text(0.09, 0.905, "N = 4 000 000 puntos, 200 pasos. Una sola máquina "
             "(Intel Core Ultra 7 155H, WSL 2, Open MPI).",
             fontsize=10, color=TEXTO_2)
    fig.text(0.09, 0.04,
             f"Tiempos: mínimo de {reps} ejecuciones de p4_ej5 por P (MPI_Wtime, rango más lento) "
             f"y de {reps_sec} de calor_sec\nejecutado solo, en un programa aparte. "
             "Speedup = T(calor_sec) / T(P).",
             fontsize=9, color=TEXTO_2)

    ruta = carpeta / "grafica_speedup.png"
    fig.savefig(ruta, dpi=200)
    print(f"grafica guardada en {ruta}")


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--resultados", default="resultados/ejercicio5", type=Path)
    args = parser.parse_args()
    secuencial, paralelo = leer(args.resultados / "tiempos.csv")
    filas = resumir(secuencial, paralelo, args.resultados)
    dibujar(filas, args.resultados)


if __name__ == "__main__":
    main()
