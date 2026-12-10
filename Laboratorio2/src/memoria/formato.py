"""Laboratorio 2 · Formato de la memoria (python-docx sobre la plantilla del Lab 1).

Reproduce los formatos de LAB1_CAR.docx: títulos con los estilos de la
plantilla, párrafos justificados, viñetas de la lista 14, código con el fondo
Dracula (#282A36) línea a línea, tablas con cabecera azul (#4472C4) y filas
alternas (#EEF2FA), y pies de figura y de tabla con campos SEQ, como hace Word.

Las referencias cruzadas se escriben como {fig:clave} o {tab:clave} y se
resuelven al final, cuando ya se conoce el número de cada figura y tabla.
"""

import re
from pathlib import Path

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm

ANCHO_TEXTO_DXA = 8504          # 15 cm: A4 con márgenes de 3 cm, como la plantilla
ANCHO_FIGURA = Cm(15)

# --------------------------------------------------------------------------
# utilidades XML
# --------------------------------------------------------------------------


def el(tag, **attrs):
    e = OxmlElement(tag)
    for k, v in attrs.items():
        e.set(qn(k.replace("__", ":")), str(v))
    return e


def sub(padre, tag, **attrs):
    e = el(tag, **attrs)
    padre.append(e)
    return e


def num(x, d=2):
    """Número con coma decimal y separador de miles con espacio fino."""
    if x is None:
        return "—"
    s = f"{x:,.{d}f}"
    return s.replace(",", "\u202f").replace(".", ",")


SUP = str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹")


def sci(x, d=1):
    """3.8e-05 -> 3,8·10⁻⁵ (0 -> 0)."""
    if x is None:
        return "—"
    if x == 0:
        return "0"
    m, e = f"{x:.{d}e}".split("e")
    return f"{m.replace('.', ',')}·10{str(int(e)).translate(SUP)}"


def pct(x, d=1):
    return "—" if x is None else f"{num(x, d)} %"


# --------------------------------------------------------------------------
# resaltado de código (colores Dracula, como en la plantilla)
# --------------------------------------------------------------------------

DR = {"txt": "F8F8F2", "com": "6272A4", "kw": "FF79C6", "str": "F1FA8C", "num": "BD93F9",
      "fun": "50FA7B", "tipo": "8BE9FD", "var": "FFB86C"}

KW_C = set("""if else for while do return break continue switch case default goto sizeof
static const extern inline restrict volatile typedef struct union enum void int char short long
float double unsigned signed size_t ptrdiff_t bool true false NULL template typename
__global__ __device__ __host__ __restrict__ __shared__ __syncthreads""".split())
TIPOS_C = set("""real firma_t resultado_t MPI_Comm MPI_Request MPI_Status MPI_Datatype FILE
cudaEvent_t cudaError_t cudaDeviceProp dim3 __m256 int32_t int64_t uint64_t uint32_t
clockid_t timespec""".split())
KW_SH = set("""if then else elif fi for in do done while case esac function local export source
return set exit echo printf cd shift read""".split())
KW_PY = set("""def class return import from for in if elif else with as try except finally raise
lambda None True False and or not while yield global pass break continue is del assert""".split())

TOKEN_C = re.compile(r"""
 (?P<com>//.*$|/\*.*?(\*/|$))
|(?P<pre>^\s*\#\s*\w+)
|(?P<str>"(\\.|[^"\\])*"|'(\\.|[^'\\])*'|<[\w./]+\.h>)
|(?P<num>\b(0x[0-9a-fA-F]+|\d+\.?\d*([eE][-+]?\d+)?[fFuUlL]*)\b)
|(?P<id>[A-Za-z_]\w*)
|(?P<op>[-+*/%=<>!&|^~?:]+)
|(?P<otro>\s+|.)""", re.X)

TOKEN_SH = re.compile(r"""
 (?P<com>(?<![\w$])\#.*$)
|(?P<str>"(\\.|[^"\\])*"|'[^']*')
|(?P<var>\$\{?\w+\}?|\$\(|\$\(\()
|(?P<num>\b\d+\b)
|(?P<id>[A-Za-z_][\w-]*)
|(?P<op>[|&;<>=]+)
|(?P<otro>\s+|.)""", re.X)

TOKEN_PY = re.compile(r"""
 (?P<com>\#.*$)
|(?P<str>[rfb]?("(\\.|[^"\\])*"|'(\\.|[^'\\])*'))
|(?P<num>\b\d+\.?\d*([eE][-+]?\d+)?\b)
|(?P<id>[A-Za-z_]\w*)
|(?P<op>[-+*/%=<>!&|^~@]+)
|(?P<otro>\s+|.)""", re.X)


def _trozos_c(linea, estado):
    """Divide una línea de C/CUDA en (texto, clase). estado['com'] = dentro de /* */."""
    out = []
    pos = 0
    if estado.get("com"):
        fin = linea.find("*/")
        if fin < 0:
            return [(linea, "com")]
        out.append((linea[:fin + 2], "com"))
        pos = fin + 2
        estado["com"] = False
    resto = linea[pos:]
    toks = list(TOKEN_C.finditer(resto))
    for i, m in enumerate(toks):
        t = m.group(0)
        k = m.lastgroup
        if k == "com":
            if t.startswith("/*") and not t.endswith("*/") or t == "/*":
                estado["com"] = True
            out.append((t, "com"))
        elif k == "pre":
            out.append((t, "kw"))
        elif k == "str":
            out.append((t, "str"))
        elif k == "num":
            out.append((t, "num"))
        elif k == "id":
            sig = resto[m.end():].lstrip()[:1]
            if t in KW_C:
                out.append((t, "kw"))
            elif t in TIPOS_C or t.endswith("_t"):
                out.append((t, "tipo"))
            elif sig == "(":
                out.append((t, "fun"))
            elif t.isupper() and len(t) > 1:
                out.append((t, "num"))
            else:
                out.append((t, "txt"))
        elif k == "op":
            out.append((t, "kw"))
        else:
            out.append((t, "txt"))
    return out


def _trozos_gen(linea, estado, patron, claves):
    out = []
    if estado.get("doc"):                      # dentro de un docstring de Python
        q = estado["doc"]
        fin = linea.find(q)
        if fin < 0:
            return [(linea, "str")]
        out.append((linea[:fin + 3], "str"))
        linea = linea[fin + 3:]
        estado["doc"] = None
    if patron is TOKEN_PY:
        m = re.search(r'("""|\'\'\')', linea)
        if m and linea.count(m.group(1)) == 1 and "#" not in linea[:m.start()]:
            antes, despues = linea[:m.start()], linea[m.start():]
            estado["doc"] = m.group(1)
            return out + _trozos_gen(antes, {}, patron, claves) + [(despues, "str")]
    for m in patron.finditer(linea):
        t, k = m.group(0), m.lastgroup
        if k == "id":
            sig = linea[m.end():].lstrip()[:1]
            k = "kw" if t in claves else ("fun" if sig == "(" else "txt")
        elif k == "op":
            k = "kw"
        elif k == "otro":
            k = "txt"
        out.append((t, k))
    return out


def trozos(linea, lenguaje, estado):
    if lenguaje == "c":
        return _trozos_c(linea, estado)
    if lenguaje == "sh":
        return _trozos_gen(linea, estado, TOKEN_SH, KW_SH)
    if lenguaje == "py":
        return _trozos_gen(linea, estado, TOKEN_PY, KW_PY)
    return [(linea, "txt")]


# --------------------------------------------------------------------------
# la memoria
# --------------------------------------------------------------------------


class Memoria:
    def __init__(self, plantilla):
        self.doc = Document(plantilla)
        self.body = self.doc.element.body
        self.nfig = 0
        self.ntab = 0
        self.etiquetas = {}

    # ----- estructura -------------------------------------------------------

    def recorta_tras_indice(self):
        """Quita el cuerpo del Lab 1: todo lo que va detrás del índice (SDT)."""
        hijos = list(self.body.iterchildren())
        i_sdt = next(i for i, e in enumerate(hijos) if e.tag == qn("w:sdt"))
        for e in hijos[i_sdt + 1:]:
            if e.tag != qn("w:sectPr"):
                self.body.remove(e)

    def limpia_imagenes(self):
        """Elimina del paquete las imágenes del Lab 1 que ya no se usan."""
        xml = self.body.xml
        usados = set(re.findall(r'r:(?:embed|id|link)="(rId\d+)"', xml))
        for rid, rel in list(self.doc.part.rels.items()):
            if rel.reltype.endswith("/image") and rid not in usados:
                del self.doc.part.rels[rid]

    def _p(self, estilo=None):
        p = self.doc.add_paragraph()
        if estilo:
            p.style = self.doc.styles[estilo]
        return p

    @staticmethod
    def _ppr(p):
        return p._p.get_or_add_pPr()

    @staticmethod
    def _jc(p, val="both"):
        ppr = p._p.get_or_add_pPr()
        for v in ppr.findall(qn("w:jc")):
            ppr.remove(v)
        ppr.append(el("w:jc", w__val=val))

    def salto(self):
        p = self._p()
        r = p.add_run()
        r._r.append(el("w:br", w__type="page"))

    def h1(self, texto, salto=True):
        # «salto de página anterior» en el propio título: un párrafo con un salto suelto deja una página
        # en blanco cuando cae justo al principio de una página
        p = self._p("Heading 1")
        if salto:
            p.paragraph_format.page_break_before = True
        p.paragraph_format.keep_with_next = True   # un título nunca se queda solo al pie de una página
        p.add_run(texto)
        return p

    def h2(self, texto):
        p = self._p("Heading 2")
        ppr = self._ppr(p)
        ppr.append(el("w:spacing", w__before=100, w__beforeAutospacing=1, w__after=100, w__afterAutospacing=1))
        self._jc(p)
        p.paragraph_format.keep_with_next = True
        p.add_run(texto)
        return p

    def h3(self, texto):
        p = self._p("Heading 3")
        p.paragraph_format.keep_with_next = True
        r = p.add_run(texto)
        r.bold = True
        r.font.size = 177800  # 14 pt, como la plantilla (sz 28)
        return p

    # ----- texto ------------------------------------------------------------

    MARCAS = re.compile(r"(\*\*.+?\*\*|(?<!\w)\*[^*\s][^*]*?\*(?!\w)|`[^`]+`)")

    def _runs(self, p, texto):
        for trozo in self.MARCAS.split(texto):
            if not trozo:
                continue
            if trozo.startswith("**") and trozo.endswith("**"):
                # negrita que puede llevar código dentro: **`heat_fila` actualiza...**
                for parte in re.split(r"(`[^`]+`)", trozo[2:-2]):
                    if not parte:
                        continue
                    codigo = len(parte) > 2 and parte.startswith("`") and parte.endswith("`")
                    r = p.add_run(parte[1:-1] if codigo else parte)
                    r.bold = True
                    if codigo:
                        r.font.name = "Consolas"
                        r._r.get_or_add_rPr().get_or_add_rFonts().set(qn("w:hAnsi"), "Consolas")
                        r.font.size = 120650  # 9,5 pt
            elif trozo.startswith("`") and trozo.endswith("`"):
                r = p.add_run(trozo[1:-1])
                r.font.name = "Consolas"
                r._r.get_or_add_rPr().get_or_add_rFonts().set(qn("w:hAnsi"), "Consolas")
                r.font.size = 120650  # 9,5 pt
            elif trozo.startswith("*") and trozo.endswith("*") and len(trozo) > 2:
                p.add_run(trozo[1:-1]).italic = True
            else:
                p.add_run(trozo)

    def p(self, texto, jc="both"):
        p = self._p()
        self._jc(p, jc)
        self._runs(p, texto)
        return p

    def lista(self, elementos):
        for t in elementos:
            p = self._p("List Paragraph")
            ppr = self._ppr(p)
            numpr = sub(ppr, "w:numPr")
            sub(numpr, "w:ilvl", w__val=0)
            sub(numpr, "w:numId", w__val=14)
            self._jc(p)
            self._runs(p, t)

    # ----- código y salidas -------------------------------------------------

    def _bloque(self, lineas, fondo, color_def, sz, lenguaje=None, linea_alto=None):
        estado = {}
        for i, linea in enumerate(lineas):
            linea = linea.rstrip("\n").replace("\t", "    ")
            p = self._p()
            ppr = self._ppr(p)
            if i < len(lineas) - 1 and len(lineas) <= 12:
                sub(ppr, "w:keepNext")
            sub(ppr, "w:shd", w__val="clear", w__color="auto", w__fill=fondo)
            sub(ppr, "w:spacing", w__after=0, w__line=linea_alto or int(sz * 11.6), w__lineRule="atLeast")
            ppr.append(el("w:jc", w__val="left"))
            trozos_ = trozos(linea, lenguaje, estado) if lenguaje else [(linea, "txt")]
            if not linea:
                trozos_ = [(" ", "txt")]
            for texto, clase in trozos_:
                r = p.add_run(texto)
                rpr = r._r.get_or_add_rPr()
                f = rpr.get_or_add_rFonts()
                for a in ("w:ascii", "w:hAnsi", "w:cs"):
                    f.set(qn(a), "Consolas")
                if clase == "tipo":
                    sub(rpr, "w:i")
                sub(rpr, "w:color", w__val=DR.get(clase, color_def) if lenguaje else color_def)
                sub(rpr, "w:sz", w__val=sz)
                sub(rpr, "w:szCs", w__val=sz)
                sub(rpr, "w:lang", w__val="en-GB")
        # párrafo vacío de separación tras el bloque
        sep = self._p()
        self._ppr(sep).append(el("w:spacing", w__after=60))

    def codigo(self, ruta_o_texto, lenguaje=None, desde=None, hasta=None):
        """Pega un fichero de código (o un texto) con los colores de la plantilla."""
        ruta = Path(ruta_o_texto) if not isinstance(ruta_o_texto, str) or "\n" not in ruta_o_texto else None
        if ruta is not None and ruta.exists():
            texto = ruta.read_text(encoding="utf-8")
            if lenguaje is None:
                lenguaje = {".c": "c", ".h": "c", ".cu": "c", ".sh": "sh", ".py": "py"}.get(ruta.suffix, None)
        else:
            texto = str(ruta_o_texto)
        lineas = texto.rstrip("\n").split("\n")
        if desde is not None or hasta is not None:
            lineas = lineas[desde:hasta]
        self._bloque(lineas, "282A36", DR["txt"], 17, lenguaje, linea_alto=215)
        return len(lineas)

    def salida(self, texto, pie=None, clave=None, max_lineas=None):
        """Salida de terminal como texto seleccionable (fondo negro), con su pie de figura."""
        lineas = texto.rstrip("\n").split("\n")
        if max_lineas and len(lineas) > max_lineas:
            lineas = lineas[:max_lineas] + ["[...]"]
        self._bloque(lineas, "0C0C0C", "D4D4D4", 15, None, linea_alto=190)
        if pie:
            self.pie("Figura", pie, clave)

    # ----- pies, figuras y tablas ------------------------------------------

    def pie(self, tipo, texto, clave=None):
        if tipo == "Figura":
            self.nfig += 1
            n = self.nfig
        else:
            self.ntab += 1
            n = self.ntab
        if clave:
            self.etiquetas[f"{'fig' if tipo == 'Figura' else 'tab'}:{clave}"] = n
        p = self._p("Caption")
        self._jc(p, "center")
        p.add_run(f"{tipo} ")
        r = p.add_run()
        r._r.append(el("w:fldChar", w__fldCharType="begin"))
        r = p.add_run()
        it = sub(r._r, "w:instrText")
        it.set(qn("xml:space"), "preserve")
        it.text = f" SEQ {tipo} \\* ARABIC "
        r = p.add_run()
        r._r.append(el("w:fldChar", w__fldCharType="separate"))
        r = p.add_run(str(n))
        sub(r._r.get_or_add_rPr(), "w:noProof")
        r = p.add_run()
        r._r.append(el("w:fldChar", w__fldCharType="end"))
        self._runs(p, f": {texto}")
        return n

    def figura(self, png, pie, clave=None, ancho=ANCHO_FIGURA):
        png = Path(png)
        if not png.exists():
            self.p(f"[Falta la figura {png.name}: ejecutad src/graficas_lab2.py]")
            return
        p = self._p()
        ppr = self._ppr(p)
        sub(ppr, "w:keepNext")
        self._jc(p, "center")
        p.add_run().add_picture(str(png), width=ancho)
        self.pie("Figura", pie, clave)

    def tabla(self, cab, filas, pie=None, clave=None, anchos=None, alin=None, tam=18):
        """Tabla con el formato de las del Lab 1. alin: cadena con l/c/r por columna."""
        n = len(cab)
        if anchos is None:
            primera = min(3200, int(ANCHO_TEXTO_DXA * 0.34)) if n > 2 else ANCHO_TEXTO_DXA // 2
            resto = (ANCHO_TEXTO_DXA - primera) // max(1, n - 1)
            anchos = [primera] + [resto] * (n - 1)
        else:
            tot = sum(anchos)
            anchos = [int(a * ANCHO_TEXTO_DXA / tot) for a in anchos]
        if alin is None:
            alin = "l" + "r" * (n - 1)
        t = self.doc.add_table(rows=0, cols=n)
        tbl = t._tbl
        tblpr = tbl.tblPr
        for e in list(tblpr):
            tblpr.remove(e)
        sub(tblpr, "w:tblW", w__w=sum(anchos), w__type="dxa")
        sub(tblpr, "w:jc", w__val="center")
        bordes = sub(tblpr, "w:tblBorders")
        for b in ("top", "left", "bottom", "right", "insideH", "insideV"):
            sub(bordes, f"w:{b}", w__val="single", w__sz=4, w__space=0, w__color="8EAADB")
        mar = sub(tblpr, "w:tblCellMar")
        sub(mar, "w:left", w__w=10, w__type="dxa")
        sub(mar, "w:right", w__w=10, w__type="dxa")
        sub(tblpr, "w:tblLook", w__val="0000", w__firstRow=0, w__lastRow=0, w__firstColumn=0,
            w__lastColumn=0, w__noHBand=0, w__noVBand=0)
        grid = tbl.tblGrid
        for gc, a in zip(grid.findall(qn("w:gridCol")), anchos):
            gc.set(qn("w:w"), str(a))

        junta = len(filas) <= 20   # las tablas cortas no se parten y se quedan con su pie

        def fila(valores, cabecera=False, sombra=False):
            row = t.add_row()
            trpr = row._tr.get_or_add_trPr()
            sub(trpr, "w:tblHeader" if cabecera else "w:cantSplit")
            for j, (cel, v) in enumerate(zip(row.cells, valores)):
                tcpr = cel._tc.get_or_add_tcPr()
                for e in list(tcpr):
                    tcpr.remove(e)
                sub(tcpr, "w:tcW", w__w=anchos[j], w__type="dxa")
                tb = sub(tcpr, "w:tcBorders")
                for b in ("top", "left", "bottom", "right"):
                    sub(tb, f"w:{b}", w__val="single", w__sz=4, w__space=0, w__color="8EAADB")
                if cabecera or sombra:
                    sub(tcpr, "w:shd", w__val="clear", w__color="auto",
                        w__fill="4472C4" if cabecera else "EEF2FA")
                tm = sub(tcpr, "w:tcMar")
                for b, w in (("top", 40), ("left", 70), ("bottom", 40), ("right", 70)):
                    sub(tm, f"w:{b}", w__w=w, w__type="dxa")
                sub(tcpr, "w:vAlign", w__val="center")
                par = cel.paragraphs[0]
                ppr = par._p.get_or_add_pPr()
                if junta:
                    estilo = ppr.find(qn("w:pStyle"))
                    (estilo.addnext(el("w:keepNext")) if estilo is not None else ppr.insert(0, el("w:keepNext")))
                sub(ppr, "w:spacing", w__after=0, w__line=240, w__lineRule="auto")
                a = "center" if cabecera else {"l": "left", "c": "center", "r": "right"}[alin[j]]
                ppr.append(el("w:jc", w__val=a))
                texto = "" if v is None else str(v)
                negrita = texto.startswith("**") and texto.endswith("**")
                if negrita:
                    texto = texto[2:-2]
                r = par.add_run(texto)
                rpr = r._r.get_or_add_rPr()
                if cabecera or negrita:
                    sub(rpr, "w:b")
                    sub(rpr, "w:bCs")
                if cabecera:
                    sub(rpr, "w:color", w__val="FFFFFF")
                sub(rpr, "w:sz", w__val=tam)
                sub(rpr, "w:szCs", w__val=tam)

        fila(cab, cabecera=True)
        for i, f in enumerate(filas):
            fila(f, sombra=(i % 2 == 1))
        if pie:
            self.pie("Tabla", pie, clave)
        else:
            self.p("")
        return t

    # ----- final -------------------------------------------------------------

    def resuelve_referencias(self):
        patron = re.compile(r"\{(fig|tab):([\w-]+)\}")
        for t in self.body.iter(qn("w:t")):
            if t.text and "{" in t.text:
                t.text = patron.sub(lambda m: str(self.etiquetas.get(f"{m.group(1)}:{m.group(2)}", "??")), t.text)

    def actualizar_campos_al_abrir(self):
        s = self.doc.settings.element
        for e in s.findall(qn("w:updateFields")):
            s.remove(e)
        s.append(el("w:updateFields", w__val="true"))

    def guarda(self, ruta):
        self.resuelve_referencias()
        self.limpia_imagenes()
        self.doc.save(ruta)
