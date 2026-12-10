/* TermoHPC II - Ejercicio 1/2: comparador de campos (arnes de verificacion).
 *
 * Lee dos volcados (el de la referencia y el de otra version), con el formato
 * de volcado_escribe(), y decide si son compatibles:
 *   - campo:  Delta = max |u_prueba - u_ref| <= tol_campo (grados)
 *   - firma:  error relativo de suma, norma euclidea y maximo <= tol_rel
 * Acepta volcados en float y en double (para la comparacion "mal hecha" del
 * Ejercicio 2: float contra una referencia en double).
 *
 * Compilar: gcc -O3 -march=native -std=c11 -Wall -Wextra src/ejercicio1/verifica.c
 *               -o bin/verifica -lm
 * Uso: verifica ref.bin prueba.bin [tol_campo=1e-3] [tol_rel=1e-5]
 * Siempre termina con codigo 0 si ha podido leer los ficheros; el veredicto
 * va en la columna 'veredicto' (PASA / NO_PASA).
 */
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    int32_t N, iters, modo, tam;
    double *u;                 /* el campo convertido a double */
} volcado_t;

static int lee_volcado(const char *ruta, volcado_t *v)
{
    FILE *f = fopen(ruta, "rb");
    if (f == NULL) {
        perror(ruta);
        return 0;
    }
    char magia[8];
    int32_t cab[4];
    if (fread(magia, 1, 8, f) != 8 || memcmp(magia, "TERMO2", 6) != 0
        || fread(cab, sizeof cab[0], 4, f) != 4
        || (cab[3] != 4 && cab[3] != 8) || cab[0] < 3) {
        fprintf(stderr, "%s no es un volcado de TermoHPC II\n", ruta);
        fclose(f);
        return 0;
    }
    v->N = cab[0];
    v->iters = cab[1];
    v->modo = cab[2];
    v->tam = cab[3];
    const size_t n = (size_t)v->N * (size_t)v->N;
    v->u = malloc(n * sizeof(double));
    void *bruto = malloc(n * (size_t)v->tam);
    int ok = v->u && bruto && fread(bruto, (size_t)v->tam, n, f) == n;
    if (ok) {
        if (v->tam == 4) {
            const float *p = bruto;
            for (size_t k = 0; k < n; ++k)
                v->u[k] = (double)p[k];
        } else {
            memcpy(v->u, bruto, n * sizeof(double));
        }
    } else {
        fprintf(stderr, "%s: volcado incompleto\n", ruta);
    }
    free(bruto);
    fclose(f);
    return ok;
}

/* Misma firma que firma_acumula(): filas 1..N-2 completas, en orden. */
static void firma(const volcado_t *v, double *s, double *norma, double *m)
{
    double ss = 0.0, q = 0.0, mm = 0.0;
    const size_t ini = (size_t)v->N, fin = (size_t)(v->N - 1) * (size_t)v->N;
    for (size_t k = ini; k < fin; ++k) {
        const double x = v->u[k];
        ss += x;
        q += x * x;
        if (fabs(x) > mm)
            mm = fabs(x);
    }
    *s = ss;
    *norma = sqrt(q);
    *m = mm;
}

static double erel(double x, double ref)
{
    return ref != 0.0 ? fabs(x - ref) / fabs(ref) : fabs(x - ref);
}

static const char *base(const char *ruta)
{
    const char *b = strrchr(ruta, '/');
    return b ? b + 1 : ruta;
}

static double opcion_double(int argc, char **argv, const char *clave, double def)
{
    const size_t lc = strlen(clave);
    for (int i = 3; i < argc; ++i)
        if (strncmp(argv[i], clave, lc) == 0 && argv[i][lc] == '=')
            return strtod(argv[i] + lc + 1, NULL);
    return def;
}

int main(int argc, char **argv)
{
    if (argc < 3) {
        fprintf(stderr, "Uso: %s ref.bin prueba.bin [tol_campo=1e-3] [tol_rel=1e-5]\n",
                argv[0]);
        return EXIT_FAILURE;
    }
    const double tol_campo = opcion_double(argc, argv, "tol_campo", 1e-3);
    const double tol_rel = opcion_double(argc, argv, "tol_rel", 1e-5);
    volcado_t a, b;
    if (!lee_volcado(argv[1], &a) || !lee_volcado(argv[2], &b))
        return EXIT_FAILURE;
    if (a.N != b.N || a.iters != b.iters || a.modo != b.modo) {
        fprintf(stderr, "Los volcados no son del mismo problema (N, iteraciones o modo)\n");
        return EXIT_FAILURE;
    }

    const size_t n = (size_t)a.N * (size_t)a.N;
    double delta = 0.0;
    size_t distintas = 0, kmax = 0;
    for (size_t k = 0; k < n; ++k) {
        const double d = fabs(b.u[k] - a.u[k]);
        if (b.u[k] != a.u[k])
            ++distintas;
        if (d > delta) {
            delta = d;
            kmax = k;
        }
    }
    double sa, na, ma, sb, nb, mb;
    firma(&a, &sa, &na, &ma);
    firma(&b, &sb, &nb, &mb);
    const double es = erel(sb, sa), en = erel(nb, na), em = erel(mb, ma);
    const int pasa = delta <= tol_campo && es <= tol_rel && en <= tol_rel
                  && em <= tol_rel;

    printf("# verifica: referencia=%s (%s) prueba=%s (%s) N=%d iteraciones=%d modo=%d\n",
           base(argv[1]), a.tam == 4 ? "float" : "double", base(argv[2]),
           b.tam == 4 ? "float" : "double", a.N, a.iters, a.modo);
    printf("# mayor diferencia en la casilla (i=%zu, j=%zu): ref=%.9g prueba=%.9g\n",
           kmax / (size_t)a.N, kmax % (size_t)a.N, a.u[kmax], b.u[kmax]);
    printf("referencia,prueba,real_ref,real_prueba,N,iters,modo,delta_max,"
           "celdas_distintas,err_rel_suma,err_rel_norma,err_rel_maxabs,"
           "tol_campo,tol_rel,veredicto\n");
    printf("%s,%s,%s,%s,%d,%d,%d,%.6e,%zu,%.3e,%.3e,%.3e,%.1e,%.1e,%s\n",
           base(argv[1]), base(argv[2]), a.tam == 4 ? "float" : "double",
           b.tam == 4 ? "float" : "double", a.N, a.iters, a.modo, delta,
           distintas, es, en, em, tol_campo, tol_rel, pasa ? "PASA" : "NO_PASA");
    free(a.u);
    free(b.u);
    return EXIT_SUCCESS;
}
