#!/usr/bin/env python3
"""Laboratorio 2 · Genera la memoria en Word a partir de la plantilla del Lab 1 y de los CSV.

Uso:
    python src/memoria/generar.py PLANTILLA.docx SALIDA.docx

Necesita python-docx (pip install python-docx). Conserva de la plantilla la portada,
los estilos, el encabezado, el pie y el índice; sustituye el cuerpo por el del
Laboratorio 2. El índice y los números de figura se actualizan después en Word
(scripts/memoria_pdf.ps1 lo hace y exporta el PDF).
"""

import copy
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from docx.oxml.ns import qn  # noqa: E402

from formato import Memoria, el  # noqa: E402
from comun import fecha_medida, gpu_info  # noqa: E402
import sec_intro  # noqa: E402
import sec_ej12  # noqa: E402
import sec_ej34  # noqa: E402
import sec_ej56  # noqa: E402
import sec_ej7_final  # noqa: E402

GRUPO = "The Big 5"
INTEGRANTES = ["Mario Hernández Santos", "Gonzalo de Lorenzo Vaquero", "Alejandro de Pazos Tena",
               "Nicolás Sanchidrián Infante", "Jesús de Andrés de las Heras"]

# Reparto por ejercicio (portada) y detalle (conclusiones). PROVISIONAL: revisar con el grupo.
REPARTO_EJ = [
    ("1", "Gonzalo de Lorenzo Vaquero", "gcc 13.3.0"),
    ("2", "Alejandro de Pazos Tena", "gcc 13.3.0, mpicc (Open MPI 4.1.6) y nvcc 12.6"),
    ("3", "Jesús de Andrés de las Heras", "mpicc (Open MPI 4.1.6) sobre gcc 13.3.0"),
    ("4", "Mario Hernández Santos", "nvcc 12.6"),
    ("5", "Nicolás Sanchidrián Infante", "gcc 13.3.0 y mpicc (Open MPI 4.1.6)"),
    ("6", "Gonzalo de Lorenzo Vaquero", "gcc 13.3.0 y nvcc 12.6"),
    ("7", "Todo el grupo", "ídem"),
    ("Reto", "Alejandro de Pazos Tena", "mpicc (Open MPI 4.1.6) con OpenMP"),
]
REPARTO_DETALLE = [
    ["Ejercicio 1", "Gonzalo de Lorenzo Vaquero", "Cabecera común, referencia secuencial en float/double, firma, "
                                                   "comparador y caso trivial"],
    ["Ejercicio 2", "Alejandro de Pazos Tena", "Versión OpenMP revisada, tolerancia, tabla de firmas y casos límite"],
    ["Ejercicio 3", "Jesús de Andrés de las Heras", "Versión MPI: reparto, halos, firma global, variante con "
                                                    "solape, ping-pong y medidas de comunicación"],
    ["Ejercicio 4", "Mario Hernández Santos", "Versión CUDA: kernel, eventos, barrido de bloques, lanzamiento y "
                                              "punto de cruce"],
    ["Ejercicio 5", "Nicolás Sanchidrián Infante", "Techo real, escalabilidad fuerte y débil"],
    ["Ejercicio 6", "Gonzalo de Lorenzo Vaquero", "Cuenta de intensidad, techos de CPU y GPU y roofline"],
    ["Ejercicio 7", "Todo el grupo", "Barrido final, recomendación, autocrítica y afirmación de portada"],
    ["Reto", "Alejandro de Pazos Tena", "Versión híbrida MPI + OpenMP y barrido de repartos"],
    ["Campaña y memoria", "Todo el grupo", "Scripts de medida, ficha de reproducibilidad, gráficas y redacción"],
]


def _pon_texto(parrafo_el, texto):
    """Deja en el párrafo una sola ejecución con el formato de la primera y el texto dado."""
    runs = parrafo_el.findall(qn("w:r"))
    if not runs:
        r = el("w:r")
        parrafo_el.append(r)
        runs = [r]
    for r in runs[1:]:
        parrafo_el.remove(r)
    r = runs[0]
    for t in r.findall(qn("w:t")):
        r.remove(t)
    for b in r.findall(qn("w:lastRenderedPageBreak")):
        r.remove(b)
    t = el("w:t")
    t.text = texto
    t.set(qn("xml:space"), "preserve")
    r.append(t)


def _tam(parrafo_el, medio_puntos, negrita=None, cursiva=False):
    for rpr in parrafo_el.iter(qn("w:rPr")):
        for tag in ("w:sz", "w:szCs"):
            e = rpr.find(qn(tag))
            if e is not None:
                e.set(qn("w:val"), str(medio_puntos))
        if negrita is False:
            for tag in ("w:b", "w:bCs"):
                e = rpr.find(qn(tag))
                if e is not None:
                    rpr.remove(e)
        if cursiva and rpr.getparent().tag == qn("w:r"):
            if rpr.find(qn("w:i")) is None:
                i = el("w:i")
                b = rpr.find(qn("w:bCs"))
                (b.addnext(i) if b is not None else rpr.insert(1, i))


def portada(m, frase):
    body = list(m.body.iterchildren())
    p_lab = next(e for e in body if e.tag == qn("w:p") and "LABORATORIO 1" in "".join(e.itertext()))
    p_asig = next(e for e in body if e.tag == qn("w:p") and "Computación de Alto Rendimiento" in "".join(e.itertext()))
    p_nombre = next(e for e in body if e.tag == qn("w:p") and INTEGRANTES[0] in "".join(e.itertext()))
    _pon_texto(p_lab, "LABORATORIO 2")
    # subtítulo
    sub = copy.deepcopy(p_asig)
    _pon_texto(sub, "TermoHPC II · Proyecto final: de MPI a la GPU")
    _tam(sub, 30, negrita=False)
    p_lab.addnext(sub)
    # grupo, antes de los nombres
    grupo = copy.deepcopy(p_asig)
    _pon_texto(grupo, f"Grupo {GRUPO}")
    _tam(grupo, 32)
    p_nombre.addprevious(grupo)
    # fecha y afirmación, tras el último nombre
    ultimo = next(e for e in m.body.iterchildren() if e.tag == qn("w:p") and INTEGRANTES[-1] in "".join(e.itertext()))
    fecha = copy.deepcopy(p_nombre)
    meses = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
             "noviembre", "diciembre"]
    hoy = date.today()
    _pon_texto(fecha, f"{hoy.day} de {meses[hoy.month - 1]} de {hoy.year}")
    _tam(fecha, 28)
    ultimo.addnext(fecha)
    if frase:
        af = copy.deepcopy(p_nombre)
        _pon_texto(af, frase)
        _tam(af, 21, cursiva=True)
        ppr = af.find(qn("w:pPr"))
        jc = ppr.find(qn("w:jc"))
        if jc is None:
            jc = el("w:jc")
            rpr = ppr.find(qn("w:rPr"))
            (rpr.addprevious(jc) if rpr is not None else ppr.append(jc))
        jc.set(qn("w:val"), "both")
        for tag in ("w:spacing", "w:ind"):
            e = ppr.find(qn(tag))
            if e is not None:
                ppr.remove(e)
        jc.addprevious(el("w:spacing", w__before=360, w__after=0))
        jc.addprevious(el("w:ind", w__left=567, w__right=567))
        fecha.addnext(af)
    # quita párrafos vacíos para que la portada, que ahora tiene más líneas, siga en una sola página:
    # dos del principio, uno de los que siguen al logotipo y el que precede al salto de página
    def vacio(e):
        return e.tag == qn("w:p") and not "".join(e.itertext()).strip() and e.find(".//" + qn("w:drawing")) is None \
            and not any(b.get(qn("w:type")) == "page" for b in e.iter(qn("w:br")))
    hijos = list(m.body.iterchildren())
    for e in [e for e in hijos[:3] if vacio(e)][:2]:
        m.body.remove(e)
    logo = next(e for e in m.body.iterchildren() if e.find(".//" + qn("w:drawing")) is not None)
    if vacio(logo.getnext()) and vacio(logo.getnext().getnext()):
        m.body.remove(logo.getnext())
    salto = next(e for e in m.body.iterchildren()
                 if any(b.get(qn("w:type")) == "page" for b in e.iter(qn("w:br"))))
    if vacio(salto.getprevious()):
        m.body.remove(salto.getprevious())


def tabla_integrantes(m):
    tbl = next(e for e in m.body.iterchildren() if e.tag == qn("w:tbl"))
    filas = tbl.findall(qn("w:tr"))
    datos = filas[1:]
    while len(datos) < len(REPARTO_EJ):
        nueva = copy.deepcopy(datos[-1])
        datos[-1].addnext(nueva)
        datos.append(nueva)
    g = gpu_info()
    for i, (tr, (ej, quien, comp)) in enumerate(zip(datos, REPARTO_EJ)):
        celdas = tr.findall(qn("w:tc"))
        textos = [ej, quien,
                  f"Intel Core i7-1355U (10 núcleos y 12 procesadores lógicos) y {g['nombre']}" if i == 0 else "ídem",
                  "Ubuntu 24.04.4 LTS sobre WSL 2 en Windows 11" if i == 0 else "ídem", comp]
        for tc, txt in zip(celdas, textos):
            _pon_texto(tc.find(qn("w:p")), txt)
    # el párrafo que sigue a la tabla
    for e in m.body.iterchildren():
        if e.tag == qn("w:p") and "Para que" in "".join(e.itertext()):
            _pon_texto(e, "Para que todo se pueda comparar entre sí, todas las medidas publicadas se tomaron en el "
                          f"mismo equipo (Intel Core i7-1355U con una {g['nombre']}) y en una sola sesión, el "
                          f"{fecha_medida()}, con el script scripts/ejecutar_todo.sh. La tabla indica quién se "
                          "encargó de cada ejercicio; el detalle del reparto está al final de la memoria.")
            break


def pie_de_pagina(m):
    for s in m.doc.sections:
        for f in (s.footer, s.first_page_footer, s.even_page_footer):
            for t in f._element.iter(qn("w:t")):
                if t.text and "HPC 1" in t.text:
                    t.text = t.text.replace("HPC 1", "HPC 2")
                elif t.text and t.text.strip() == "1":
                    prev = "".join(x.text or "" for x in f._element.iter(qn("w:t")))
                    if "Lab HPC 1" in prev:
                        t.text = t.text.replace("1", "2")
    m.doc.core_properties.title = "Laboratorio 2 · TermoHPC II · Grupo " + GRUPO
    m.doc.core_properties.subject = "Computación de Alto Rendimiento"


def main():
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    plantilla, salida = sys.argv[1], sys.argv[2]
    m = Memoria(plantilla)
    m.recorta_tras_indice()
    portada(m, sec_ej7_final.afirmacion())
    tabla_integrantes(m)
    pie_de_pagina(m)
    sec_intro.introduccion(m)
    sec_intro.metodologia(m)
    sec_ej12.ejercicio1(m)
    sec_ej12.ejercicio2(m)
    sec_ej34.ejercicio3(m)
    sec_ej34.ejercicio4(m)
    sec_ej56.ejercicio5(m)
    sec_ej56.ejercicio6(m)
    sec_ej7_final.ejercicio7(m)
    sec_ej7_final.reto(m)
    sec_ej7_final.conclusiones_finales(m, REPARTO_DETALLE)
    sec_ej7_final.bibliografia(m)
    sec_ej7_final.anexo(m)
    m.guarda(salida)
    print(f"Memoria escrita en {salida}: {m.nfig} figuras y {m.ntab} tablas.")


if __name__ == "__main__":
    main()
