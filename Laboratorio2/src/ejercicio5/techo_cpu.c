/* TermoHPC II - Ejercicios 5 y 6: techos medidos del procesador.
 *
 *   calculo   : FMA vectoriales (AVX2, 8 float) sobre registros, sin tocar
 *               memoria ni sincronizar, de 1 a H hilos. Es el techo real de la
 *               maquina (Ejercicio 5) y la meseta del roofline (Ejercicio 6).
 *   escalar   : lo mismo con operaciones escalares (producto y suma sueltos,
 *               como el codigo que el compilador no vectoriza).
 *   exp       : llamadas a expf de la biblioteca sobre registros, cada una
 *               encadenada con la anterior (mide sobre todo su latencia).
 *   exp_indep : llamadas a expf independientes entre si, como las cuatro de
 *               cada casilla del modo 1 (mide su ritmo).
 *   plantilla : heat_fila sobre tres filas que caben en la cache L1/L2: el
 *               ritmo del calculo de cada modo SIN la memoria principal.
 *   ancho     : copia y triada de STREAM en float sobre vectores que no caben
 *               en cache (contraste del ancho de banda medido con el programa).
 *
 * Compilar: gcc -O3 -march=native -std=c11 -ffp-contract=off -fopenmp -Wall -Wextra
 *               -Iinclude src/ejercicio5/techo_cpu.c src/comun/termo.c
 *               -o bin/techo_cpu -lm
 * Uso: techo_cpu prueba [hilos=1,2,4,8,12] [modo=0|1]
 * Criterio: el mejor de 5 repeticiones (tras una de calentamiento). Cada hilo
 * hace el MISMO trabajo; el tiempo es el de la region completa (el del hilo
 * mas lento), igual que en un reparto static.
 */
#define _POSIX_C_SOURCE 200809L   /* strdup y strtok_r con -std=c11 */
#include "termo.h"

#include <immintrin.h>
#include <math.h>
#include <omp.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define REPS 5

static volatile float sumidero;    /* impide que se eliminen los bucles */

/* --- trabajos por hilo ----------------------------------------------------- */

#if defined(__AVX2__) && defined(__FMA__)
static double fma_vectorial(long vueltas)
{
    __m256 x[8];
    const __m256 a = _mm256_set1_ps(0.9999f), b = _mm256_set1_ps(0.0001f);
    for (int q = 0; q < 8; ++q)
        x[q] = _mm256_set1_ps(1.0f + q);
    for (long k = 0; k < vueltas; ++k) {
        x[0] = _mm256_fmadd_ps(x[0], a, b); x[1] = _mm256_fmadd_ps(x[1], a, b);
        x[2] = _mm256_fmadd_ps(x[2], a, b); x[3] = _mm256_fmadd_ps(x[3], a, b);
        x[4] = _mm256_fmadd_ps(x[4], a, b); x[5] = _mm256_fmadd_ps(x[5], a, b);
        x[6] = _mm256_fmadd_ps(x[6], a, b); x[7] = _mm256_fmadd_ps(x[7], a, b);
    }
    float t[8];
    __m256 s = _mm256_add_ps(_mm256_add_ps(x[0], x[1]), _mm256_add_ps(x[2], x[3]));
    s = _mm256_add_ps(s, _mm256_add_ps(_mm256_add_ps(x[4], x[5]), _mm256_add_ps(x[6], x[7])));
    _mm256_storeu_ps(t, s);
    sumidero = t[0] + t[7];
    return 2.0 * 8 * 8 * (double)vueltas;        /* FLOP: 8 vectores x 8 x (mul+suma) */
}
#else
#error "techo_cpu necesita AVX2 y FMA (-march=native en un x86-64 moderno)"
#endif

/* Escalar: 8 cadenas independientes de producto + suma. Se prohibe vectorizar
   para medir lo que da el codigo escalar. */
__attribute__((optimize("no-tree-vectorize")))
static double escalar(long vueltas)
{
    float x0 = 1, x1 = 2, x2 = 3, x3 = 4, x4 = 5, x5 = 6, x6 = 7, x7 = 8;
    const float a = 0.9999f, b = 0.0001f;
    for (long k = 0; k < vueltas; ++k) {
        x0 = x0 * a + b; x1 = x1 * a + b; x2 = x2 * a + b; x3 = x3 * a + b;
        x4 = x4 * a + b; x5 = x5 * a + b; x6 = x6 * a + b; x7 = x7 * a + b;
    }
    sumidero = x0 + x1 + x2 + x3 + x4 + x5 + x6 + x7;
    return 2.0 * 8 * (double)vueltas;
}

/* expf de la biblioteca, 4 cadenas independientes, con el mismo argumento que
   en el modo 1 (-beta*(T - T0)). Devuelve numero de exponenciales. */
static double exponencial(long vueltas)
{
    float x0 = 21, x1 = 40, x2 = 60, x3 = 99;
    for (long k = 0; k < vueltas; ++k) {
        x0 = 20.0f + 80.0f * expf(-0.004f * (x0 - 20.0f));
        x1 = 20.0f + 80.0f * expf(-0.004f * (x1 - 20.0f));
        x2 = 20.0f + 80.0f * expf(-0.004f * (x2 - 20.0f));
        x3 = 20.0f + 80.0f * expf(-0.004f * (x3 - 20.0f));
    }
    sumidero = x0 + x1 + x2 + x3;
    return 4.0 * (double)vueltas;
}

/* expf de la biblioteca con llamadas INDEPENDIENTES entre si, como las cuatro
   de cada casilla del modo 1: mide el ritmo de expf. La variante anterior
   encadena cada llamada con el resultado de la anterior y por eso mide, sobre
   todo, su latencia (se conserva porque es la que se midio en la campaña).
   Devuelve numero de exponenciales. */
static double exponencial_indep(long vueltas)
{
    float t = 20.0f, s0 = 0, s1 = 0, s2 = 0, s3 = 0;
    for (long k = 0; k < vueltas; ++k) {
        s0 += expf(-0.004f * (t - 20.0f));
        s1 += expf(-0.004f * (t - 10.0f));
        s2 += expf(-0.004f * (t + 0.0f));
        s3 += expf(-0.004f * (t + 10.0f));
        t += 0.001f;
        if (t > 100.0f)
            t = 20.0f;
    }
    sumidero = s0 + s1 + s2 + s3;
    return 4.0 * (double)vueltas;
}

/* heat_fila sobre filas que caben en cache. Devuelve casillas calculadas. */
static double plantilla(long vueltas, int modo)
{
    const int N = 1024;
    real *f = malloc(4 * (size_t)N * sizeof(real));
    for (int q = 0; q < 4; ++q)
        for (int j = 0; j < N; ++j)
            f[(size_t)q * N + j] = (real)(20.0 + 80.0 * ((q * 7 + j) % 13) / 13.0);
    for (long k = 0; k < vueltas; ++k)
        heat_fila(f + 3 * (size_t)N, f, f + N, f + 2 * (size_t)N, N, modo);
    sumidero = (float)f[3 * (size_t)N + N / 2];
    free(f);
    return (double)vueltas * (N - 2);
}

/* --- arnes comun: mismo trabajo en cada hilo, tiempo de la region ---------- */

typedef double (*trabajo_t)(long);
static int modo_plantilla = 0;
static double plantilla_modo(long v) { return plantilla(v, modo_plantilla); }

static double mide(trabajo_t f, long vueltas, int hilos, double *cantidad)
{
    double mejor = 1e30, total = 0.0;
    omp_set_num_threads(hilos);
    for (int r = 0; r <= REPS; ++r) {
        double c = 0.0;
        const double t0 = omp_get_wtime();
#pragma omp parallel default(none) shared(f, vueltas) reduction(+ : c)
        c += f(vueltas);
        const double t = omp_get_wtime() - t0;
        if (r > 0 && t < mejor) {
            mejor = t;
            total = c;
        }
    }
    *cantidad = total;
    return mejor;
}

static void barrido(const char *nombre, const char *unidad, trabajo_t f,
                    long vueltas, const int *hilos, int nh)
{
    double base = 0.0;
    for (int q = 0; q < nh; ++q) {
        double c;
        const double t = mide(f, vueltas, hilos[q], &c);
        const double ritmo = c / t / 1e9;
        if (q == 0)
            base = ritmo / hilos[0];
        printf("%s,%d,%.0f,%.6f,%.3f,%s,%.3f\n", nombre, hilos[q], c, t, ritmo,
               unidad, ritmo / base);
        fflush(stdout);
    }
}

/* STREAM en float: copia (a = b, 8 B por elemento + 4 de la lectura previa
   de la linea escrita) y triada (a = b + s c, 12 B + 4). */
static void ancho(const int *hilos, int nh)
{
    const size_t n = (size_t)64 << 20;          /* 64 Mi elementos: 256 MiB por vector */
    float *a = malloc(n * sizeof(float)), *b = malloc(n * sizeof(float)),
          *c = malloc(n * sizeof(float));
    if (!a || !b || !c) {
        fprintf(stderr, "Sin memoria para STREAM\n");
        exit(EXIT_FAILURE);
    }
    for (int q = 0; q < nh; ++q) {
        omp_set_num_threads(hilos[q]);
#pragma omp parallel for default(none) shared(a, b, c, n) schedule(static)
        for (size_t i = 0; i < n; ++i) {
            a[i] = 0.0f;
            b[i] = 1.0f;
            c[i] = 2.0f;
        }
        double mcopia = 1e30, mtriada = 1e30;
        for (int r = 0; r <= REPS; ++r) {
            double t0 = omp_get_wtime();
#pragma omp parallel for default(none) shared(a, b, n) schedule(static)
            for (size_t i = 0; i < n; ++i)
                a[i] = b[i];
            double t = omp_get_wtime() - t0;
            if (r > 0 && t < mcopia) mcopia = t;
            t0 = omp_get_wtime();
#pragma omp parallel for default(none) shared(a, b, c, n) schedule(static)
            for (size_t i = 0; i < n; ++i)
                a[i] = b[i] + 3.0f * c[i];
            t = omp_get_wtime() - t0;
            if (r > 0 && t < mtriada) mtriada = t;
        }
        sumidero = a[n / 2];
        printf("ancho_copia,%d,%zu,%.6f,%.3f,GB_s_8B,%.3f\n", hilos[q], n, mcopia,
               8.0 * n / mcopia / 1e9, 12.0 * n / mcopia / 1e9);
        printf("ancho_triada,%d,%zu,%.6f,%.3f,GB_s_12B,%.3f\n", hilos[q], n, mtriada,
               12.0 * n / mtriada / 1e9, 16.0 * n / mtriada / 1e9);
        fflush(stdout);
    }
    free(a);
    free(b);
    free(c);
}

static int lee_hilos(const char *s, int *h, int max)
{
    int n = 0;
    char *copia = strdup(s), *ctx = NULL;
    for (char *t = strtok_r(copia, ",", &ctx); t && n < max; t = strtok_r(NULL, ",", &ctx))
        h[n++] = atoi(t);
    free(copia);
    return n;
}

int main(int argc, char **argv)
{
    if (argc < 2) {
        fprintf(stderr, "Uso: %s calculo|escalar|exp|exp_indep|plantilla|ancho [hilos=1,2,4] [modo=0|1]\n",
                argv[0]);
        return EXIT_FAILURE;
    }
    int hilos[64], nh;
    const char *h = opcion(argc, argv, 2, "hilos");
    nh = lee_hilos(h ? h : "1,2,3,4,6,8,10,12", hilos, 64);
    const char *m = opcion(argc, argv, 2, "modo");
    modo_plantilla = m ? atoi(m) : 0;
    omp_set_dynamic(0);

    printf("# techo_cpu %s | real=%s | %d repeticiones + 1 de calentamiento, criterio: minimo\n",
           argv[1], NOMBRE_REAL, REPS);
    if (strcmp(argv[1], "ancho") == 0) {
        printf("prueba,hilos,elementos,tiempo_s,GB_s,modelo,GB_s_con_lectura_previa\n");
        ancho(hilos, nh);
        return EXIT_SUCCESS;
    }
    printf("prueba,hilos,cantidad,tiempo_s,ritmo,unidad,aceleracion\n");
    if (strcmp(argv[1], "calculo") == 0)
        barrido("fma_avx2", "GFLOP_s", fma_vectorial, 100000000L, hilos, nh);
    else if (strcmp(argv[1], "escalar") == 0)
        barrido("escalar", "GFLOP_s", escalar, 100000000L, hilos, nh);
    else if (strcmp(argv[1], "exp") == 0)
        barrido("expf", "Gexp_s", exponencial, 20000000L, hilos, nh);
    else if (strcmp(argv[1], "exp_indep") == 0)
        barrido("expf_indep", "Gexp_s", exponencial_indep, 20000000L, hilos, nh);
    else if (strcmp(argv[1], "plantilla") == 0)
        barrido(modo_plantilla ? "plantilla_modo1" : "plantilla_modo0", "Gcasillas_s",
                plantilla_modo, modo_plantilla ? 20000L : 200000L, hilos, nh);
    else {
        fprintf(stderr, "Prueba desconocida: %s\n", argv[1]);
        return EXIT_FAILURE;
    }
    return EXIT_SUCCESS;
}
