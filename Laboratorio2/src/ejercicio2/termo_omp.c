/* TermoHPC II - Version OpenMP (la del Laboratorio 1, revisada).
 *
 * Cambios respecto al p1_ej2.c del Laboratorio 1: el tipo es 'real' (float),
 * el problema es el del Laboratorio 2 (bordes a 100/20 y dos modos) y cada
 * fila se calcula con la MISMA heat_fila que el secuencial y MPI. Se reparte
 * el bucle de filas con schedule(static): cada hilo, un bloque contiguo.
 *
 * Compilar: gcc -O3 -march=native -std=c11 -ffp-contract=off -fopenmp -Wall -Wextra
 *               -Iinclude src/ejercicio2/termo_omp.c src/comun/termo.c
 *               -o bin/termo_omp -lm
 * Uso: termo_omp N iteraciones modo hilos [reps=5] [calentamiento=10]
 *                [volcado=fichero.bin]
 * Reloj: omp_get_wtime(), FUERA de la region paralela.
 */
#include "termo.h"

#include <omp.h>
#include <stdio.h>
#include <stdlib.h>

/* Primera escritura con el mismo reparto que el calculo. */
static void inicializa(real *u, real *v, int N)
{
#pragma omp parallel for default(none) shared(u, v, N) schedule(static)
    for (int gi = 0; gi < N; ++gi) {
        heat_init_fila(u + (size_t)gi * N, N, gi);
        heat_init_fila(v + (size_t)gi * N, N, gi);
    }
}

/* u, v, N, modo: compartidas (solo se lee u; cada hilo escribe filas
   distintas de v). i: privada por ser la variable del bucle. La barrera
   implicita al final del for separa una iteracion de la siguiente. */
static real *itera(real *u, real *v, int N, int iters, int modo)
{
    for (int t = 0; t < iters; ++t) {
#pragma omp parallel for default(none) shared(u, v, N, modo) schedule(static)
        for (int i = 1; i < N - 1; ++i)
            heat_fila(v + (size_t)i * N, u + (size_t)(i - 1) * N,
                      u + (size_t)i * N, u + (size_t)(i + 1) * N, N, modo);
        real *tmp = u;
        u = v;
        v = tmp;
    }
    return u;
}

/* Firma en paralelo: cada hilo acumula su bloque contiguo de filas en una
   firma privada (en double) y las parciales se combinan con reduction. Con
   un hilo el orden de suma es el del secuencial; con varios, no. */
static firma_t firma_paralela(const real *u, int N)
{
    double s = 0.0, q = 0.0, m = 0.0;
#pragma omp parallel default(none) shared(u, N) reduction(+ : s, q) reduction(max : m)
    {
        firma_t f;
        firma_inicia(&f);
#pragma omp for schedule(static)
        for (int i = 1; i < N - 1; ++i)
            firma_acumula(&f, u + (size_t)i * N, (size_t)N);
        s += f.suma;
        q += f.norma2;
        if (f.maxabs > m)
            m = f.maxabs;
    }
    firma_t r = {s, q, m};
    return r;
}

int main(int argc, char **argv)
{
    long N, iters, modo, hilos, reps = 5, calent = 10;
    if (argc < 5 || !lee_entero(argv[1], 3, 46340, &N)
        || !lee_entero(argv[2], 1, 100000000, &iters)
        || !lee_entero(argv[3], 0, 1, &modo)
        || !lee_entero(argv[4], 1, 1024, &hilos)) {
        fprintf(stderr, "Uso: %s N iteraciones modo(0|1) hilos [reps=5] "
                        "[calentamiento=10] [volcado=f.bin]\n", argv[0]);
        return EXIT_FAILURE;
    }
    const char *o;
    if ((o = opcion(argc, argv, 5, "reps")) && !lee_entero(o, 1, 1000, &reps))
        return EXIT_FAILURE;
    if ((o = opcion(argc, argv, 5, "calentamiento"))
        && !lee_entero(o, 0, 100000000, &calent))
        return EXIT_FAILURE;
    const char *volcado = opcion(argc, argv, 5, "volcado");

    omp_set_dynamic(0);
    omp_set_num_threads((int)hilos);
    int reales = 0;
#pragma omp parallel default(none) shared(reales)
    {
#pragma omp single
        reales = omp_get_num_threads();
    }
    if (reales != hilos) {
        fprintf(stderr, "ERROR: se pidieron %ld hilos y OpenMP da %d\n", hilos, reales);
        return EXIT_FAILURE;
    }

    const size_t celdas = (size_t)N * (size_t)N;
    real *u = malloc(celdas * sizeof(real));
    real *v = malloc(celdas * sizeof(real));
    double *t = malloc((size_t)reps * sizeof *t);
    if (!u || !v || !t) {
        fprintf(stderr, "No hay memoria para las dos mallas\n");
        return EXIT_FAILURE;
    }

    if (calent > 0) {
        inicializa(u, v, (int)N);
        (void)itera(u, v, (int)N, (int)(calent < iters ? calent : iters), (int)modo);
    }
    real *final = u;
    for (long r = 0; r < reps; ++r) {
        inicializa(u, v, (int)N);
        const double t0 = omp_get_wtime();
        final = itera(u, v, (int)N, (int)iters, (int)modo);
        t[r] = omp_get_wtime() - t0;
    }

    resultado_t res;
    resultado_inicia(&res, "openmp", "static");
    res.N = (int)N;
    res.iters = (int)iters;
    res.modo = (int)modo;
    res.hilos = reales;
    res.reps = (int)reps;
    resume_tiempos(t, (int)reps, &res.t_min, &res.t_med, &res.t_max);
    res.firma = firma_paralela(final, (int)N);

    printf("# TermoHPC II | OpenMP schedule(static) | real=%s | reloj=omp_get_wtime()\n",
           NOMBRE_REAL);
    printf("# N=%ld iteraciones=%ld modo=%ld hilos_pedidos=%ld hilos_reales=%d "
           "repeticiones=%ld calentamiento=%ld\n", N, iters, modo, hilos, reales,
           reps, calent);
    printf("# tiempos_s=");
    for (long r = 0; r < reps; ++r)
        printf("%s%.6f", r ? "," : "", t[r]);
    printf("\n");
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
