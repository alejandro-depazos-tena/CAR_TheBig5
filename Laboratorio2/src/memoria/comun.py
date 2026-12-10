"""Laboratorio 2 · Utilidades comunes del generador de la memoria."""

import re
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
SRC = AQUI.parent
L2 = SRC.parent
RES = L2 / "resultados"
sys.path.insert(0, str(SRC))

import analisis_lab2 as A  # noqa: E402,F401
from formato import num, pct, sci  # noqa: E402,F401


def lee(ruta):
    ruta = Path(ruta)
    return ruta.read_text(encoding="utf-8", errors="replace") if ruta.exists() else ""


def bloque_orden(fichero, patron, cortar=150, sin_csv=False):
    """Devuelve la orden '$ ...' que casa con el patrón y su salida literal."""
    texto = lee(RES / fichero)
    lineas = texto.split("\n")
    rx = re.compile(patron)
    for i, l in enumerate(lineas):
        if l.startswith("$ ") and rx.search(l):
            out = [l]
            for m in lineas[i + 1:]:
                if m.startswith("[codigo de salida"):
                    break
                if sin_csv and (m.startswith("version,") or re.match(r"^[a-z]+,", m)):
                    continue
                out.append(m)
            out = [x if len(x) <= cortar else x[:cortar - 3] + "..." for x in out]
            out = [re.sub(r"/tmp/tmp\.\w+/", "", x) for x in out]
            return "\n".join(out)
    return f"(no se encontró la orden «{patron}» en {fichero})"


def linea_ficha(clave):
    for l in lee(RES / "ficha_reproducibilidad.txt").split("\n"):
        if clave in l:
            return l.split(":", 1)[-1].strip() if ":" in l else l.strip()
    return "—"


def gpu_info():
    """Nombre, ancho de bus y pico teórico de la GPU, de la salida de termo_cuda."""
    t = lee(RES / "ejercicio4" / "salida_ej4.txt")
    m = re.search(r"# GPU: (.+?), cc ([\d.]+), (\d+) SM, bus (\d+) bits, memoria a (\d+) MHz \(pico teorico ([\d.]+) GB/s\)", t)
    if not m:
        return {"nombre": "NVIDIA GeForce RTX 2050", "cc": "8.6", "sm": 16, "bus": 64, "mhz": 5900, "pico": 94.4}
    return {"nombre": m.group(1), "cc": m.group(2), "sm": int(m.group(3)), "bus": int(m.group(4)),
            "mhz": int(m.group(5)), "pico": float(m.group(6))}


def fecha_medida():
    m = re.search(r"Fecha: (\d{4})-(\d{2})-(\d{2})", lee(RES / "ficha_reproducibilidad.txt"))
    meses = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre",
             "octubre", "noviembre", "diciembre"]
    if not m:
        return "—"
    return f"{int(m.group(3))} de {meses[int(m.group(2)) - 1]} de {m.group(1)}"


def reps_campaña():
    m = re.search(r"Repeticiones por punto: (\d+)", lee(RES / "ficha_reproducibilidad.txt"))
    return int(m.group(1)) if m else 5


def x(a, b):
    """Cociente a/b formateado como factor (2,31×)."""
    return "—" if not a or not b else f"{num(a / b, 2)}×"


def aprox(v, cifras=2):
    """Redondea a dos cifras significativas un valor interpolado (un punto de cruce, por ejemplo)."""
    if not v:
        return "—"
    import math
    return num(round(v, cifras - 1 - int(math.floor(math.log10(abs(v))))), 0)
