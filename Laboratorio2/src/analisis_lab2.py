#!/usr/bin/env python3
"""Laboratorio 2 · Lectura de los CSV y magnitudes derivadas.

Lo usan src/graficas_lab2.py (figuras), src/tablas_lab2.py (tablas en
Markdown) y el generador de la memoria. Solo necesita la biblioteca estándar.

Convenios del roofline (declarados en la memoria, Ejercicio 6):
  - Operaciones por casilla: modo 0 = 4 (3 sumas + 1 producto); modo 1 = 35
    (19 operaciones aritméticas + 4 exponenciales contadas como 4 cada una).
  - Bytes por casilla con las filas vecinas en caché: se lee un valor nuevo y
    se escribe uno. En la CPU la escritura trae antes la línea a la caché
    (lectura previa): 12 B en float y 24 B en double. En la GPU no hay lectura
    previa: 8 B en float.
"""

import csv
import math
from pathlib import Path

L2 = Path(__file__).resolve().parents[1]
RES = L2 / "resultados"

OPS = {0: 4, 1: 35}
BYTES_CPU = {"float": 12, "double": 24}
BYTES_CPU_MIN = {"float": 8, "double": 16}
BYTES_GPU = {"float": 8, "double": 16}


# --------------------------------------------------------------------------
# lectura
# --------------------------------------------------------------------------

def _valor(x):
    if x is None:
        return None
    x = x.strip()
    if x == "":
        return None
    try:
        return int(x)
    except ValueError:
        pass
    try:
        return float(x)
    except ValueError:
        return x


def leer(ruta):
    """Filas de un CSV (las líneas que empiezan por '#' son comentarios)."""
    ruta = Path(ruta)
    if not ruta.exists() or ruta.stat().st_size == 0:
        return []
    with open(ruta, encoding="utf-8-sig") as f:
        lineas = [l for l in f if l.strip() and not l.startswith("#")]
    return [{k: _valor(v) for k, v in fila.items()} for fila in csv.DictReader(lineas)]


def res(*partes):
    return leer(RES.joinpath(*partes))


def celdas_paso(f):
    return (f["N"] - 2) ** 2 * f["iters"]


def ns_celda(f, t="t_min_s"):
    return f[t] / celdas_paso(f) * 1e9


def gbs(f, bytes_celda, t="t_min_s"):
    return bytes_celda * celdas_paso(f) / f[t] / 1e9


def gops(f, t="t_min_s"):
    return OPS[f["modo"]] * celdas_paso(f) / f[t] / 1e9


def dispersion(f):
    """(máximo - mínimo) / mínimo de las repeticiones, en %."""
    if f.get("t_max_s") is None or not f.get("t_min_s"):
        return None
    return 100.0 * (f["t_max_s"] - f["t_min_s"]) / f["t_min_s"]


def busca(filas, **cond):
    """Primera fila que cumple todas las condiciones (None si no hay)."""
    for f in filas:
        if all(f.get(k) == v for k, v in cond.items()):
            return f
    return None


def todas(filas, **cond):
    return [f for f in filas if all(f.get(k) == v for k, v in cond.items())]


def etiqueta(f):
    v = f["version"]
    if v == "secuencial":
        return "Secuencial" + (" (double)" if f["real"] == "double" else "")
    if v == "openmp":
        return f"OpenMP {f['hilos']} hilo{'s' if f['hilos'] > 1 else ''}"
    if v == "mpi":
        sol = " solape" if f["variante"] == "solape" else ""
        return f"MPI {f['procesos']} proc.{sol}"
    if v == "hibrido":
        return f"Híbrido {f['procesos']}x{f['hilos']}"
    if v == "cuda":
        if f["variante"].startswith("exp_precisa"):
            return "GPU (exp precisa)"
        if f["variante"].startswith("exp_rapida"):
            return "GPU (exp rápida)"
        return "GPU"
    return v


# --------------------------------------------------------------------------
# firma
# --------------------------------------------------------------------------

def err_rel(x, ref):
    return abs(x - ref) / abs(ref) if ref else abs(x - ref)


def err_firma(f, ref):
    """Errores relativos (suma, norma, máximo) de la firma de f frente a ref."""
    return (err_rel(f["suma"], ref["suma"]), err_rel(f["norma"], ref["norma"]),
            err_rel(f["maxabs"], ref["maxabs"]))


# --------------------------------------------------------------------------
# Ejercicio 1
# --------------------------------------------------------------------------

def ej1_precision():
    filas = res("ejercicio1", "precision.csv")
    out = []
    for f in filas:
        if f["real"] != "float":
            continue
        d = busca(filas, real="double", N=f["N"], iters=f["iters"], modo=f["modo"])
        if d is None:
            continue
        out.append({
            "N": f["N"], "iters": f["iters"], "modo": f["modo"],
            "t_float": f["t_min_s"], "t_double": d["t_min_s"],
            "cociente": d["t_min_s"] / f["t_min_s"],
            "ns_float": ns_celda(f), "ns_double": ns_celda(d),
            "mb_float": 2 * f["N"] ** 2 * 4 / 2 ** 20,
            "mb_double": 2 * f["N"] ** 2 * 8 / 2 ** 20,
            "disp_float": dispersion(f), "disp_double": dispersion(d),
            "f": f, "d": d,
        })
    return out


def ej1_partida():
    return [dict(f, ns=ns_celda(f), disp=dispersion(f))
            for f in res("ejercicio1", "partida.csv")]


def ej1_omp_un_hilo():
    filas = res("ejercicio1", "omp_un_hilo.csv")
    out = []
    for s in todas(filas, version="secuencial"):
        o = busca(filas, version="openmp", N=s["N"], iters=s["iters"], modo=s["modo"])
        if o:
            out.append({"N": s["N"], "iters": s["iters"], "modo": s["modo"],
                        "t_seq": s["t_min_s"], "t_omp1": o["t_min_s"],
                        "sobrecarga": 100 * (o["t_min_s"] / s["t_min_s"] - 1),
                        "disp_seq": dispersion(s), "disp_omp": dispersion(o)})
    return out


# --------------------------------------------------------------------------
# Ejercicio 2
# --------------------------------------------------------------------------

def _fichero_volcado(f):
    m = f["modo"]
    v = f["version"]
    if v == "openmp":
        return f"omp{f['hilos']}_{m}.bin"
    if v == "mpi":
        return (f"mpis{f['procesos']}_{m}.bin" if f["variante"] == "solape"
                else f"mpi{f['procesos']}_{m}.bin")
    if v == "cuda":
        return f"cudap_{m}.bin" if f["variante"].startswith("exp_precisa") else f"cuda_{m}.bin"
    if v == "secuencial" and f["real"] == "double":
        return f"dbl_{m}.bin"
    return None


def ej2_tabla_firmas():
    """Por modo: filas con firma, error relativo frente a la secuencial y Delta."""
    firmas = res("ejercicio2", "firmas.csv")
    ver = res("ejercicio2", "verificacion.csv")
    mala = res("ejercicio2", "mala_comparacion.csv")
    out = {}
    for m in (0, 1):
        ref = busca(firmas, version="secuencial", real="float", modo=m, N=1024)
        if ref is None:
            continue
        tabla = []
        for f in todas(firmas, modo=m, N=1024):
            fich = _fichero_volcado(f)
            v = None
            if fich and f["real"] == "float":
                v = busca(ver, prueba=fich)
            elif fich:
                v = busca(mala, referencia=fich, tol_rel=1e-5)
            es, en, em = err_firma(f, ref)
            tabla.append({
                "etiqueta": etiqueta(f), "fila": f, "err_suma": es, "err_norma": en,
                "err_max": em, "err": max(es, en, em),
                "delta": v["delta_max"] if v else (0.0 if f is ref else None),
                "distintas": v["celdas_distintas"] if v else (0 if f is ref else None),
                "veredicto": v["veredicto"] if v else ("referencia" if f is ref else None),
            })
        out[m] = tabla
    return out


def ej2_mala():
    return res("ejercicio2", "mala_comparacion.csv")


def ej2_reparto():
    """Verificaciones con N=1000/P=7 y N=1001/P=6 (en el orden del guion)."""
    ver = [v for v in res("ejercicio2", "verificacion.csv") if v["N"] in (1000, 1001)]
    filas = res("ejercicio2", "reparto_no_divide.csv")
    pruebas = [f for f in filas if f["version"] != "secuencial"]
    out = []
    for f, v in zip(pruebas, ver):
        out.append({"etiqueta": etiqueta(f), "N": f["N"], "modo": f["modo"],
                    "P": f["procesos"] if f["version"] == "mpi" else f["hilos"],
                    "delta": v["delta_max"], "distintas": v["celdas_distintas"],
                    "veredicto": v["veredicto"], "fila": f})
    return out


def ej2_repetibilidad():
    filas = res("ejercicio2", "repetibilidad.csv")
    grupos = {}
    for f in filas:
        grupos.setdefault(etiqueta(f), []).append(f)
    out = []
    for et, fs in grupos.items():
        distintas = {(f["suma"], f["norma"], f["maxabs"]) for f in fs}
        out.append({"etiqueta": et, "ejecuciones": len(fs), "firmas_distintas": len(distintas),
                    "suma": fs[0]["suma"], "norma": fs[0]["norma"], "maxabs": fs[0]["maxabs"],
                    "filas": fs})
    return out


# --------------------------------------------------------------------------
# Ejercicio 3
# --------------------------------------------------------------------------

def ej3_comunicacion():
    filas = res("ejercicio3", "comunicacion.csv")
    out = []
    for f in filas:
        base = busca(filas, N=f["N"], iters=f["iters"], modo=f["modo"],
                     variante=f["variante"], procesos=1)
        out.append(dict(f, t_calc=f["t_min_s"] - f["t_comm_s"],
                        speedup=base["t_min_s"] / f["t_min_s"] if base else None,
                        t_comm_iter_us=f["t_comm_s"] / f["iters"] * 1e6,
                        t_iter_us=f["t_min_s"] / f["iters"] * 1e6))
    return out


def ej3_pingpong():
    filas = res("ejercicio3", "pingpong.csv")
    if not filas:
        return None
    alfa = min(f["t_ida_us"] for f in filas if f["bytes"] <= 64)
    grandes = [f for f in filas if f["bytes"] >= 262144]
    bw = max(f["GB_s"] for f in grandes) if grandes else max(f["GB_s"] for f in filas)
    return {"filas": filas, "alfa_us": alfa, "bw_GBs": bw}


def t_mensaje_us(bytes_, pp):
    """Tiempo de un mensaje interpolado (log-log) en la tabla del ping-pong."""
    filas = pp["filas"]
    for a, b in zip(filas, filas[1:]):
        if a["bytes"] <= bytes_ <= b["bytes"]:
            x = (math.log(bytes_) - math.log(a["bytes"])) / (math.log(b["bytes"]) - math.log(a["bytes"]))
            return math.exp(math.log(a["t_ida_us"]) + x * (math.log(b["t_ida_us"]) - math.log(a["t_ida_us"])))
    return pp["alfa_us"] + bytes_ / (pp["bw_GBs"] * 1e3)


def ej3_modelo_1d_2d(N, pp, tam=4):
    """Volumen y tiempo de comunicación por proceso e iteración, 1D frente a 2D."""
    out = []
    for P in (2, 4, 8, 12, 16, 32, 64, 128, 256):
        v1 = 2 * N
        v2 = 4 * N / math.sqrt(P)
        t1 = 2 * t_mensaje_us(N * tam, pp)
        t2 = 4 * t_mensaje_us(N / math.sqrt(P) * tam, pp)
        out.append({"P": P, "vol_1d": v1, "vol_2d": v2, "t_1d_us": t1, "t_2d_us": t2})
    return out


# --------------------------------------------------------------------------
# Ejercicio 4
# --------------------------------------------------------------------------

def ej4_fases(variante="media", modo=0):
    filas = [f for f in res("ejercicio4", "fases.csv")
             if f["modo"] == modo and f["variante"] == variante]
    out = []
    for f in filas:
        tot = f["t_subida_s"] + f["t_calculo_s"] + f["t_bajada_s"]
        out.append(dict(f, total=tot, pct_transf=100 * (f["t_subida_s"] + f["t_bajada_s"]) / tot,
                        us_iter=f["t_calculo_s"] / f["iters"] * 1e6,
                        gbs_kernel=BYTES_GPU[f["real"]] * celdas_paso(f) / f["t_calculo_s"] / 1e9,
                        gbs_subida=f["N"] ** 2 * 4 / f["t_subida_s"] / 1e9,
                        gbs_bajada=f["N"] ** 2 * 4 / f["t_bajada_s"] / 1e9))
    return sorted(out, key=lambda f: f["N"])


def ej4_lanzamiento():
    filas = res("ejercicio4", "gpu_lanzamiento_bus.csv")
    return {f"{f['medida']}_{f['variante']}": f["valor"] for f in filas}


def ej4_bloques():
    filas = res("ejercicio4", "bloques.csv")
    out = []
    for m in (0, 1):
        fs = todas(filas, modo=m)
        ref = busca(fs, bx=32, by=8)
        for f in fs:
            out.append(dict(f, us_iter=f["t_calculo_s"] / f["iters"] * 1e6,
                            gbs=BYTES_GPU[f["real"]] * celdas_paso(f) / f["t_calculo_s"] / 1e9,
                            rel=f["t_calculo_s"] / ref["t_calculo_s"] if ref else None))
    return out


def cruce(xs, ya, yb):
    """x (interpolado en log-log) a partir del cual yb < ya en todos los tamaños medidos mayores.

    Devuelve xs[0] si yb gana ya en el primero y None si no gana en el último. Si las curvas se
    cruzan varias veces, cuenta el último cruce: es el que permite decir «desde N ≈ x».
    """
    if not xs:
        return None
    pierde = [k for k in range(len(xs)) if yb[k] >= ya[k]]
    if not pierde:
        return xs[0]
    k = pierde[-1]
    if k == len(xs) - 1:
        return None
    d0 = math.log(yb[k]) - math.log(ya[k])
    d1 = math.log(yb[k + 1]) - math.log(ya[k + 1])
    x = d0 / (d0 - d1)
    return math.exp(math.log(xs[k]) + x * (math.log(xs[k + 1]) - math.log(xs[k])))


# --------------------------------------------------------------------------
# Ejercicio 5
# --------------------------------------------------------------------------

def ej5_techo():
    return res("ejercicio5", "techo_calculo.csv")


def techo_speedup(p, techo):
    """Speedup del techo de cálculo para p trabajadores (interpolado)."""
    pts = sorted((f["hilos"], f["aceleracion"]) for f in techo)
    for (a, sa), (b, sb) in zip(pts, pts[1:]):
        if a <= p <= b:
            return sa + (sb - sa) * (p - a) / (b - a)
    return pts[-1][1] if p > pts[-1][0] else None


def ej5_fuerte():
    filas = res("ejercicio5", "fuerte.csv")
    out = {}
    for m in (0, 1):
        seq = busca(filas, version="secuencial", modo=m)
        if seq is None:
            continue
        for v in ("openmp", "mpi"):
            serie = []
            for f in todas(filas, version=v, modo=m):
                p = f["hilos"] if v == "openmp" else f["procesos"]
                s = seq["t_min_s"] / f["t_min_s"]
                serie.append({"p": p, "t": f["t_min_s"], "S": s, "E": s / p,
                              "disp": dispersion(f), "fila": f,
                              "kf": ((1 / s - 1 / p) / (1 - 1 / p)) if p > 1 else None})
            out[(v, m)] = sorted(serie, key=lambda x: x["p"])
        out[("seq", m)] = seq
    return out


def ej5_techo_memoria(fuerte, t6):
    """Techo de memoria del speedup en el modo 0: ancho de banda STREAM (triada) de la máquina entre el
    ancho de banda que ya mueve la secuencial con la misma malla del experimento fuerte."""
    seq = fuerte.get(("seq", 0))
    st = t6.get("cpu_stream_triada")
    if not seq or not st:
        return None
    bw1 = BYTES_CPU[seq["real"]] * celdas_paso(seq) / seq["t_min_s"] / 1e9
    return {"stream": st, "bw1": bw1, "techo": st / bw1, "N": seq["N"]}


def ej5_hueco(fuerte, techo, p=12):
    out = []
    for (v, m), serie in fuerte.items():
        if v == "seq":
            continue
        pt = next((x for x in serie if x["p"] == p), None)
        if pt is None:
            continue
        tp = techo_speedup(p, techo)
        hueco = p - pt["S"]
        out.append({"version": v, "modo": m, "p": p, "S": pt["S"], "techo": tp,
                    "hueco": hueco, "hardware": p - tp, "programa": tp - pt["S"],
                    "pct_hw": 100 * (p - tp) / hueco, "pct_prog": 100 * (tp - pt["S"]) / hueco})
    return out


def ej5_debil():
    filas = res("ejercicio5", "debil.csv")
    seqs = {(f["modo"], f["N"]): f for f in filas if f["version"] == "secuencial"}
    series = {}
    for f in filas:
        if f["version"] == "secuencial":
            continue
        p = f["hilos"] if f["version"] == "openmp" else f["procesos"]
        n1 = int(round(f["N"] / math.sqrt(p) / 512.0)) * 512
        s = seqs.get((f["modo"], f["N"]))
        series.setdefault((f["version"], f["modo"], n1), []).append({
            "p": p, "N": f["N"], "t": f["t_min_s"], "fila": f,
            "t_seq": s["t_min_s"] if s else None,
            "ns_seq": ns_celda(s) if s else None,
            "E_par": (s["t_min_s"] / (p * f["t_min_s"])) if s else None,
        })
    for k, serie in series.items():
        serie.sort(key=lambda x: x["p"])
        t1 = serie[0]["t"]
        for x in serie:
            x["E_debil"] = t1 / x["t"]
    return series


# --------------------------------------------------------------------------
# Ejercicio 6
# --------------------------------------------------------------------------

def ej6_techos():
    cpu = res("ejercicio6", "techos_cpu.csv")
    stream = res("ejercicio6", "stream_cpu.csv")
    gpu = res("ejercicio6", "techos_gpu.csv")
    puntos = res("ejercicio6", "puntos.csv")
    t = {}
    fma = [f for f in cpu if f["prueba"] == "fma_avx2"]
    t["cpu_calculo"] = max((f["ritmo"] for f in fma), default=None)
    t["cpu_calculo_1"] = next((f["ritmo"] for f in fma if f["hilos"] == 1), None)
    esc = [f for f in cpu if f["prueba"] == "escalar"]
    t["cpu_escalar"] = max((f["ritmo"] for f in esc), default=None)
    t["cpu_escalar_1"] = next((f["ritmo"] for f in esc if f["hilos"] == 1), None)
    ex = [f for f in cpu if f["prueba"] == "expf"]
    t["cpu_exp"] = max((f["ritmo"] for f in ex), default=None)
    t["cpu_exp_1"] = next((f["ritmo"] for f in ex if f["hilos"] == 1), None)
    for m in (0, 1):
        pl = [f for f in cpu if f["prueba"] == f"plantilla_modo{m}"]
        t[f"cpu_plantilla{m}"] = max((f["ritmo"] for f in pl), default=None)
        t[f"cpu_plantilla{m}_1"] = next((f["ritmo"] for f in pl if f["hilos"] == 1), None)
    # ancho de banda con el propio programa (N=8192, modo 0)
    prog = [f for f in puntos if f["N"] == 8192 and f["modo"] == 0 and f["version"] in ("secuencial", "openmp")]
    t["cpu_bw_programa"] = max((gbs(f, BYTES_CPU[f["real"]]) for f in prog), default=None)
    t["cpu_bw_programa_1"] = next((gbs(f, BYTES_CPU[f["real"]]) for f in prog if f["version"] == "secuencial"), None)
    t["cpu_bw_programa_hilos"] = max(prog, key=lambda f: gbs(f, 12))["hilos"] if prog else None
    tri = [f for f in stream if f["prueba"] == "ancho_triada"]
    cop = [f for f in stream if f["prueba"] == "ancho_copia"]
    t["cpu_stream_triada"] = max((f["GB_s_con_lectura_previa"] for f in tri), default=None)
    t["cpu_stream_copia"] = max((f["GB_s_con_lectura_previa"] for f in cop), default=None)
    t["cpu_stream_triada_1"] = next((f["GB_s_con_lectura_previa"] for f in tri if f["hilos"] == 1), None)
    t["cpu_bw"] = t["cpu_bw_programa"]
    g = {f"{f['medida']}_{f['variante']}": f["valor"] for f in gpu}
    t["gpu_copia"] = g.get("ancho_copia_256MiB")
    t["gpu_calculo"] = g.get("calculo_fma_float")
    t["gpu_expf_rapida"] = g.get("exp___expf")
    t["gpu_expf_precisa"] = g.get("exp_expf")
    gp = [f for f in puntos if f["version"] == "cuda" and f["N"] == 8192 and f["modo"] == 0]
    t["gpu_bw_programa"] = (BYTES_GPU["float"] * celdas_paso(gp[0]) / gp[0]["t_calculo_s"] / 1e9) if gp else None
    t["gpu_bw"] = max(x for x in (t["gpu_copia"], t["gpu_bw_programa"]) if x is not None) if (t["gpu_copia"] or t["gpu_bw_programa"]) else None
    # comprobacion posterior: ritmo de expf con llamadas independientes (limite del modo 1 en la CPU)
    c = comprobaciones()
    t["cpu_exp_indep"] = c["expf"].get(("expf_indep", 12))
    t["cpu_exp_indep_1"] = c["expf"].get(("expf_indep", 1))
    return t


def comprobaciones():
    """Bloque de comprobaciones posteriores a la campaña (scripts/ejecutar_comprobaciones.sh).

    expf: {(prueba, hilos): ritmo} con expf, expf_indep y plantilla_modo1, medidos seguidos.
    puntos: los puntos de la CPU en el modo 1 medidos justo despues (GOP/s y Gcasillas/s).
    omp_hibrido: las ejecuciones alternadas de OpenMP 12 hilos y del hibrido 1 x 12.
    """
    ex = res("comprobaciones", "expf.csv")
    pts = res("comprobaciones", "puntos_modo1.csv")
    oh = res("comprobaciones", "omp_hibrido.csv")
    puntos = []
    for f in pts:
        gc = celdas_paso(f) / f["t_min_s"] / 1e9
        puntos.append({"version": f["version"], "N": f["N"], "hilos": f["hilos"], "t": f["t_min_s"],
                       "Gcasillas": gc, "GOPs": gc * OPS[f["modo"]]})
    return {"expf": {(f["prueba"], f["hilos"]): f["ritmo"] for f in ex}, "puntos": puntos,
            "omp_hibrido": [{"version": f["version"], "t": f["t_min_s"], "t_med": f["t_med_s"]} for f in oh]}


def ej6_puntos():
    puntos = res("ejercicio6", "puntos.csv")
    t = ej6_techos()
    out = []

    def añade(nombre, f, plataforma, bytes_celda, tiempo):
        if f is None:
            return
        i = OPS[f["modo"]] / bytes_celda
        rend = OPS[f["modo"]] * celdas_paso(f) / tiempo / 1e9
        if plataforma == "cpu":
            bw, pico = t["cpu_bw"], t["cpu_calculo"]
        elif plataforma == "cpu1":
            bw, pico = t["cpu_bw_programa_1"], t["cpu_calculo_1"]
        else:
            bw, pico = t["gpu_bw"], t["gpu_calculo"]
        alcanzable = min(pico, bw * i)
        out.append({"nombre": nombre, "plataforma": plataforma, "modo": f["modo"], "real": f["real"],
                    "I": i, "GOPs": rend, "alcanzable": alcanzable, "pct": 100 * rend / alcanzable,
                    "codo": pico / bw, "GBs": rend / i, "fila": f, "t": tiempo})

    for m, it in ((0, 200), (1, 20)):
        cands = [f for f in puntos if f["version"] == "openmp" and f["N"] == 4096 and f["modo"] == m]
        if cands:
            f = min(cands, key=lambda x: x["t_min_s"])
            añade(f"CPU modo {m} ({f['hilos']} hilos)", f, "cpu", BYTES_CPU["float"], f["t_min_s"])
    for m, var in ((0, "media"), (1, "exp_rapida"), (1, "exp_precisa")):
        f = busca(puntos, version="cuda", N=4096, modo=m, variante=var)
        if f:
            nom = f"GPU modo {m}" + ("" if m == 0 else (" (exp rápida)" if var == "exp_rapida" else " (exp precisa)"))
            añade(nom, f, "gpu", BYTES_GPU["float"], f["t_calculo_s"])
    for real in ("float", "double"):
        f = busca(puntos, version="secuencial", N=4096, modo=0, real=real)
        añade(f"1 núcleo, modo 0, {real}", f, "cpu1", BYTES_CPU[real], f["t_min_s"] if f else None)
        f = busca(puntos, version="secuencial", N=1024, modo=1, real=real)
        añade(f"1 núcleo, modo 1, {real}", f, "cpu1", BYTES_CPU[real], f["t_min_s"] if f else None)
    return out, t


# --------------------------------------------------------------------------
# Ejercicio 7 y reto
# --------------------------------------------------------------------------

def mejor_config(fuerte, version, modo, opciones=(8, 12)):
    serie = fuerte.get((version, modo), [])
    cands = [x for x in serie if x["p"] in opciones]
    return min(cands, key=lambda x: x["t"])["p"] if cands else opciones[-1]


def ej7_barrido():
    barrido = res("ejercicio7", "barrido.csv")
    fases = res("ejercicio4", "fases.csv")
    fuerte = ej5_fuerte()
    out = {}
    for m in (0, 1):
        h = mejor_config(fuerte, "openmp", m)
        p = mejor_config(fuerte, "mpi", m)
        Ns = sorted({f["N"] for f in barrido if f["modo"] == m})
        filas = []
        for N in Ns:
            s = busca(barrido, version="secuencial", modo=m, N=N)
            o = busca(barrido, version="openmp", modo=m, N=N, hilos=h)
            mp = busca(barrido, version="mpi", modo=m, N=N, procesos=p)
            var = "media" if m == 0 else "exp_rapida"
            g = busca(fases, version="cuda", modo=m, N=N, variante=var)
            gp = busca(fases, version="cuda", modo=m, N=N, variante="exp_precisa") if m == 1 else None
            filas.append({"N": N, "seq": s["t_min_s"] if s else None,
                          "omp": o["t_min_s"] if o else None,
                          "mpi": mp["t_min_s"] if mp else None,
                          "gpu": g["t_min_s"] if g else None,
                          "gpu_kernel": g["t_calculo_s"] if g else None,
                          "gpu_precisa": gp["t_min_s"] if gp else None,
                          "omp8": (busca(barrido, version="openmp", modo=m, N=N, hilos=8) or {}).get("t_min_s"),
                          "omp12": (busca(barrido, version="openmp", modo=m, N=N, hilos=12) or {}).get("t_min_s"),
                          "mpi8": (busca(barrido, version="mpi", modo=m, N=N, procesos=8) or {}).get("t_min_s"),
                          "mpi12": (busca(barrido, version="mpi", modo=m, N=N, procesos=12) or {}).get("t_min_s")})
        out[m] = {"hilos": h, "procesos": p, "filas": filas,
                  "iters": 200 if m == 0 else 50}
    return out


def ej_reto():
    filas = res("reto", "hibrido.csv")
    fuerte = res("ejercicio5", "fuerte.csv")
    out = []
    for f in filas:
        seq = busca(fuerte, version="secuencial", modo=f["modo"], N=f["N"], iters=f["iters"])
        out.append(dict(f, total=f["procesos"] * f["hilos"],
                        S=seq["t_min_s"] / f["t_min_s"] if seq else None,
                        disp=dispersion(f)))
    return out


if __name__ == "__main__":
    import pprint
    pprint.pprint(ej6_techos())
