/* TermoHPC II - Implementacion comun (problema, firma y arnes de medida).
 *
 * Se compila con las MISMAS opciones en el secuencial, OpenMP y MPI. Como las
 * tres versiones llaman a la misma heat_fila, cualquier diferencia entre ellas
 * solo puede venir del reparto. Las opciones -std=c11 -ffp-contract=off
 * impiden que el compilador funda productos y sumas en FMA: asi el redondeo de
 * cada operacion es el que dicta el codigo fuente, igual en todas las versiones.
 */
#define _POSIX_C_SOURCE 199309L
#include "termo.h"

#include <errno.h>
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

/* --- el problema ---------------------------------------------------------- */

/* Fila 0: borde caliente entero (esquinas incluidas). Resto de filas: todo a
   20 grados (los bordes izquierdo, derecho e inferior y el interior inicial).
   Las esquinas no intervienen en la plantilla de ninguna casilla interior. */
void heat_init_fila(real *fila, int N, int gi)
{
    const real t = (gi == 0) ? T_CALIENTE : T_AMBIENTE;
    for (int j = 0; j < N; ++j)
        fila[j] = t;
}

/* restrict en la definicion (compatible con el prototipo): las cuatro filas
   no se solapan, y el compilador puede vectorizar sin comprobaciones. */
void heat_fila(real *restrict dst, const real *restrict arr,
               const real *restrict cen, const real *restrict aba,
               int N, int modo)
{
    if (modo == 0) {
        /* Media de las cuatro vecinas VIEJAS, en el orden del enunciado:
           arriba + abajo + izquierda + derecha. 0.25 es potencia de 2: el
           producto es exacto y equivale a dividir entre 4. */
        for (int j = 1; j < N - 1; ++j)
            dst[j] = (real)0.25 * (arr[j] + aba[j] + cen[j - 1] + cen[j + 1]);
    } else {
        /* Conductividad de Arrhenius k(T) = exp(-beta (T - T0)). Cada k se
           calcula UNA vez y se usa en el numerador y en el denominador:
           cuatro exponenciales por casilla, no ocho. */
        for (int j = 1; j < N - 1; ++j) {
            const real a = arr[j], b = aba[j], l = cen[j - 1], r = cen[j + 1];
            const real ka = EXP_REAL(-ARR_BETA * (a - T_AMBIENTE));
            const real kb = EXP_REAL(-ARR_BETA * (b - T_AMBIENTE));
            const real kl = EXP_REAL(-ARR_BETA * (l - T_AMBIENTE));
            const real kr = EXP_REAL(-ARR_BETA * (r - T_AMBIENTE));
            dst[j] = (ka * a + kb * b + kl * l + kr * r) / (ka + kb + kl + kr);
        }
    }
}

/* --- firma numerica --------------------------------------------------------- */

void firma_inicia(firma_t *f)
{
    f->suma = 0.0;
    f->norma2 = 0.0;
    f->maxabs = 0.0;
}

/* Acumula n valores consecutivos. Llamarla fila a fila sobre el mismo f da
   exactamente el mismo orden de suma que una sola llamada sobre el bloque. */
void firma_acumula(firma_t *f, const real *u, size_t n)
{
    double s = f->suma, q = f->norma2, m = f->maxabs;
    for (size_t k = 0; k < n; ++k) {
        const double x = (double)u[k];
        s += x;
        q += x * x;
        if (fabs(x) > m)
            m = fabs(x);
    }
    f->suma = s;
    f->norma2 = q;
    f->maxabs = m;
}

double firma_norma(firma_t f) { return sqrt(f.norma2); }

static double error_rel(double x, double ref)
{
    const double d = fabs(x - ref);
    const double escala = fabs(ref);
    return escala > 0.0 ? d / escala : d;
}

/* Mayor error relativo de las tres componentes (la norma, ya con su raiz). */
double firma_error_rel(firma_t a, firma_t ref)
{
    double e = error_rel(a.suma, ref.suma);
    const double en = error_rel(firma_norma(a), firma_norma(ref));
    const double em = error_rel(a.maxabs, ref.maxabs);
    if (en > e) e = en;
    if (em > e) e = em;
    return e;
}

/* Compatibles si las TRES componentes estan dentro de la tolerancia relativa.
   Una sola componente no basta: la suma no ve errores que se compensan, la
   norma no ve el signo y el maximo no ve nada que no sea el pico. */
int firma_ok(firma_t a, firma_t b, double tol)
{
    return error_rel(a.suma, b.suma) <= tol
        && error_rel(firma_norma(a), firma_norma(b)) <= tol
        && error_rel(a.maxabs, b.maxabs) <= tol;
}

/* --- arnes ----------------------------------------------------------------- */

double reloj_monotono(void)
{
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (double)ts.tv_sec + 1e-9 * (double)ts.tv_nsec;
}

static int compara_double(const void *a, const void *b)
{
    const double x = *(const double *)a, y = *(const double *)b;
    return (x > y) - (x < y);
}

/* Minimo, mediana y maximo de n tiempos (no modifica t). */
void resume_tiempos(const double *t, int n, double *tmin, double *tmed,
                    double *tmax)
{
    double *c = malloc((size_t)n * sizeof *c);
    if (c == NULL) {
        *tmin = *tmed = *tmax = NAN;
        return;
    }
    memcpy(c, t, (size_t)n * sizeof *c);
    qsort(c, (size_t)n, sizeof *c, compara_double);
    *tmin = c[0];
    *tmax = c[n - 1];
    *tmed = (n % 2) ? c[n / 2] : 0.5 * (c[n / 2 - 1] + c[n / 2]);
    free(c);
}

int lee_entero(const char *texto, long minimo, long maximo, long *valor)
{
    char *fin;
    errno = 0;
    if (texto == NULL || texto[0] == '\0')
        return 0;
    const long v = strtol(texto, &fin, 10);
    if (errno || *fin != '\0' || v < minimo || v > maximo)
        return 0;
    *valor = v;
    return 1;
}

/* Busca "clave=valor" (devuelve valor) o la palabra "clave" sola (devuelve
   ""), a partir del argumento 'desde'. NULL si no aparece. */
const char *opcion(int argc, char **argv, int desde, const char *clave)
{
    const size_t lc = strlen(clave);
    for (int i = desde; i < argc; ++i) {
        if (strncmp(argv[i], clave, lc) == 0) {
            if (argv[i][lc] == '=')
                return argv[i] + lc + 1;
            if (argv[i][lc] == '\0')
                return "";
        }
    }
    return NULL;
}

/* --- salida CSV comun ------------------------------------------------------ */

void resultado_inicia(resultado_t *r, const char *version, const char *variante)
{
    memset(r, 0, sizeof *r);
    r->version = version;
    r->variante = variante;
    r->procesos = 1;
    r->hilos = 1;
    r->t_min = r->t_med = r->t_max = NAN;
    r->t_comm = r->frac_comm = NAN;
    r->t_subida = r->t_calculo = r->t_bajada = NAN;
    firma_inicia(&r->firma);
}

void resultado_cabecera(void)
{
    puts("version,variante,real,N,iters,modo,procesos,hilos,bx,by,reps,"
         "t_min_s,t_med_s,t_max_s,t_comm_s,frac_comm,"
         "t_subida_s,t_calculo_s,t_bajada_s,suma,norma,maxabs");
}

static void campo(double x, const char *fmt)
{
    putchar(',');
    if (!isnan(x))
        printf(fmt, x);
}

void resultado_imprime(const resultado_t *r)
{
    printf("%s,%s,%s,%d,%d,%d,%d,%d,", r->version, r->variante, NOMBRE_REAL,
           r->N, r->iters, r->modo, r->procesos, r->hilos);
    if (r->bx > 0)
        printf("%d,%d,", r->bx, r->by);
    else
        printf(",,");
    printf("%d", r->reps);
    campo(r->t_min, "%.6f");
    campo(r->t_med, "%.6f");
    campo(r->t_max, "%.6f");
    campo(r->t_comm, "%.6f");
    campo(r->frac_comm, "%.4f");
    campo(r->t_subida, "%.6f");
    campo(r->t_calculo, "%.6f");
    campo(r->t_bajada, "%.6f");
    printf(",%.17g,%.17g,%.17g\n", r->firma.suma, firma_norma(r->firma),
           r->firma.maxabs);
    fflush(stdout);
}

/* Formato: 8 bytes "TERMO2\0\0", cuatro int32 (N, iteraciones, modo, bytes
   por valor) y los N*N valores por filas. Lo lee src/ejercicio1/verifica.c. */
int volcado_escribe(const char *ruta, const real *u, int N, int iters, int modo)
{
    FILE *f = fopen(ruta, "wb");
    if (f == NULL) {
        perror(ruta);
        return 0;
    }
    const char magia[8] = "TERMO2";
    const int32_t cab[4] = {N, iters, modo, (int32_t)sizeof(real)};
    const size_t n = (size_t)N * (size_t)N;
    int ok = fwrite(magia, 1, 8, f) == 8
          && fwrite(cab, sizeof cab[0], 4, f) == 4
          && fwrite(u, sizeof(real), n, f) == n;
    ok = (fclose(f) == 0) && ok;
    if (!ok)
        fprintf(stderr, "No se pudo escribir el volcado %s\n", ruta);
    return ok;
}
