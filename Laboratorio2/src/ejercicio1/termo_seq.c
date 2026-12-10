/* TermoHPC II - Ejercicio 1: referencia secuencial (Jacobi, dos modos).
 *
 * Es la version contra la que se verifica TODO el laboratorio. Sin trucos de
 * velocidad: dos mallas, bordes fijos y la misma heat_fila que OpenMP y MPI.
 * Parte del p1_ej1.c del Laboratorio 1, pasado a 'real' (float por defecto).
 *
 * Compilar (float):  gcc -O3 -march=native -std=c11 -ffp-contract=off -Wall -Wextra
 *                        -Iinclude src/ejercicio1/termo_seq.c src/comun/termo.c
 *                        -o bin/termo_seq -lm
 * Compilar (double): lo mismo con -DUSA_DOUBLE y -o bin/termo_seq_double
 *
 * Uso: termo_seq N iteraciones modo [reps=5] [calentamiento=10]
 *                [volcado=fichero.bin] [imprime]
 *   modo 0 = media lisa, modo 1 = conductividad variable.
 *   calentamiento: iteraciones de una ejecucion previa que se descarta.
 *   Cada repeticion vuelve a partir de la condicion inicial.
 *   Reloj: clock_gettime(CLOCK_MONOTONIC), solo alrededor de las iteraciones.
 */
#include "termo.h"

#include <stdio.h>
#include <stdlib.h>

static void inicializa(real *u, real *v, int N)
{
    for (int gi = 0; gi < N; ++gi) {
        heat_init_fila(u + (size_t)gi * N, N, gi);
        heat_init_fila(v + (size_t)gi * N, N, gi);
    }
}

/* T iteraciones de Jacobi con intercambio de punteros; devuelve la malla
   que contiene el ultimo resultado (vale tambien con T impar). */
static real *itera(real *u, real *v, int N, int iters, int modo)
{
    for (int t = 0; t < iters; ++t) {
        for (int i = 1; i < N - 1; ++i)
            heat_fila(v + (size_t)i * N, u + (size_t)(i - 1) * N,
                      u + (size_t)i * N, u + (size_t)(i + 1) * N, N, modo);
        real *tmp = u;
        u = v;
        v = tmp;
    }
    return u;
}

static void imprime_campo(const real *u, int N)
{
    printf("# campo final (fila i, columnas 0..N-1):\n");
    for (int i = 0; i < N; ++i) {
        printf("# i=%d:", i);
        for (int j = 0; j < N; ++j)
            printf(" %10.6f", (double)u[(size_t)i * N + j]);
        printf("\n");
    }
}

int main(int argc, char **argv)
{
    long N, iters, modo, reps = 5, calent = 10;
    if (argc < 4 || !lee_entero(argv[1], 3, 46340, &N)
        || !lee_entero(argv[2], 1, 100000000, &iters)
        || !lee_entero(argv[3], 0, 1, &modo)) {
        fprintf(stderr, "Uso: %s N(>=3) iteraciones modo(0|1) [reps=5] "
                        "[calentamiento=10] [volcado=f.bin] [imprime]\n", argv[0]);
        return EXIT_FAILURE;
    }
    const char *o;
    if ((o = opcion(argc, argv, 4, "reps")) && !lee_entero(o, 1, 1000, &reps)) {
        fprintf(stderr, "reps debe estar entre 1 y 1000\n");
        return EXIT_FAILURE;
    }
    if ((o = opcion(argc, argv, 4, "calentamiento"))
        && !lee_entero(o, 0, 100000000, &calent)) {
        fprintf(stderr, "calentamiento debe ser >= 0\n");
        return EXIT_FAILURE;
    }
    const char *volcado = opcion(argc, argv, 4, "volcado");
    const int imprime = opcion(argc, argv, 4, "imprime") != NULL;

    const size_t celdas = (size_t)N * (size_t)N;
    real *u = malloc(celdas * sizeof(real));
    real *v = malloc(celdas * sizeof(real));
    double *t = malloc((size_t)reps * sizeof *t);
    if (!u || !v || !t) {
        fprintf(stderr, "No hay memoria para las dos mallas de %ld x %ld\n", N, N);
        return EXIT_FAILURE;
    }

    /* Calentamiento: primeras paginas tocadas, frecuencia y caches. */
    if (calent > 0) {
        inicializa(u, v, (int)N);
        (void)itera(u, v, (int)N, (int)(calent < iters ? calent : iters), (int)modo);
    }

    real *final = u;
    for (long r = 0; r < reps; ++r) {
        inicializa(u, v, (int)N);   /* cada repeticion desde la condicion inicial */
        const double t0 = reloj_monotono();
        final = itera(u, v, (int)N, (int)iters, (int)modo);
        t[r] = reloj_monotono() - t0;
    }

    resultado_t res;
    resultado_inicia(&res, "secuencial", "referencia");
    res.N = (int)N;
    res.iters = (int)iters;
    res.modo = (int)modo;
    res.reps = (int)reps;
    resume_tiempos(t, (int)reps, &res.t_min, &res.t_med, &res.t_max);
    /* Firma de las N-2 filas interiores completas (las que se calculan). */
    firma_acumula(&res.firma, final + N, (size_t)(N - 2) * (size_t)N);

    printf("# TermoHPC II | referencia secuencial | real=%s | reloj=clock_gettime(CLOCK_MONOTONIC)\n",
           NOMBRE_REAL);
    printf("# N=%ld iteraciones=%ld modo=%ld repeticiones=%ld calentamiento=%ld iteraciones (descartadas)\n",
           N, iters, modo, reps, calent);
    printf("# tiempos_s=");
    for (long r = 0; r < reps; ++r)
        printf("%s%.6f", r ? "," : "", t[r]);
    printf("\n");
    if (imprime)
        imprime_campo(final, (int)N);
    resultado_cabecera();
    resultado_imprime(&res);

    int ok = 1;
    if (volcado != NULL)
        ok = volcado_escribe(volcado, final, (int)N, (int)iters, (int)modo);
    free(u);
    free(v);
    free(t);
    return ok ? EXIT_SUCCESS : EXIT_FAILURE;
}
