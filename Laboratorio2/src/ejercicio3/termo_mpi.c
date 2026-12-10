/* TermoHPC II - Ejercicio 3: MPI, descomposicion 1D por bandas de filas.
 *
 * Reparto: las M = N-2 filas INTERIORES se reparten entre P procesos de forma
 * equilibrada (las de un proceso y otro difieren como mucho en una):
 *     base = M / P, resto = M % P
 *     nloc(r) = base + (r < resto ? 1 : 0)
 *     ini(r)  = 1 + r*base + min(r, resto)        (fila global de la primera)
 * Memoria local: nloc+2 filas. La 0 y la nloc+1 son las filas fantasma (halo):
 * copia de la ultima fila del vecino de arriba y de la primera del de abajo.
 * En el proceso 0 la fantasma de arriba es la fila global 0 (borde caliente) y
 * en el ultimo la de abajo es la fila global N-1: como su vecino es
 * MPI_PROC_NULL nunca se sobrescriben y conservan la condicion de contorno.
 *
 * Intercambio (variante 'bloqueante'): dos MPI_Sendrecv por iteracion. No
 * puede interbloquearse: cada Sendrecv empareja envio y recepcion dentro de
 * la misma llamada, y todos los procesos hacen las dos fases en el mismo orden.
 * Variante 'solape' (reto del Ejercicio 3): Irecv/Isend, calculo de las filas
 * 2..nloc-1 (no tocan el halo) mientras viajan los mensajes, Waitall y por
 * ultimo las filas 1 y nloc.
 *
 * Compilado con -fopenmp sale la version HIBRIDA (reto) del mismo fuente: las
 * filas de cada proceso se reparten ademas entre OMP_NUM_THREADS hilos.
 *
 * Compilar: mpicc -O3 -march=native -std=c11 -ffp-contract=off -Wall -Wextra
 *               -Iinclude src/ejercicio3/termo_mpi.c src/comun/termo.c
 *               -o bin/termo_mpi -lm            (+ -fopenmp -> bin/termo_hibrido)
 * Uso: mpirun -np P termo_mpi N iteraciones modo [reps=5] [calentamiento=10]
 *             [variante=bloqueante|solape] [volcado=fichero.bin]
 * Reloj: MPI_Wtime(), con barrera antes de arrancar; el tiempo publicado es el
 * MAXIMO entre procesos. t_comm es el tiempo dentro del intercambio de halos
 * (incluida la espera al vecino), promediado entre procesos.
 */
#include "termo.h"

#include <mpi.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#ifdef _OPENMP
#include <omp.h>
#endif

#ifdef USA_DOUBLE
#define MPI_REAL_T MPI_DOUBLE
#else
#define MPI_REAL_T MPI_FLOAT
#endif

typedef struct {
    int P, rank, arriba, abajo; /* vecinos: MPI_PROC_NULL en los extremos */
    int ini, nloc;              /* primera fila global propia y cuantas */
} dominio_t;

static void reparto(int M, int P, int r, int *ini, int *nloc)
{
    const int base = M / P, resto = M % P;
    *nloc = base + (r < resto ? 1 : 0);
    *ini = 1 + r * base + (r < resto ? r : resto);
}

/* Fila local li <-> fila global ini - 1 + li (li = 0 es la fantasma de arriba). */
static void inicializa(real *u, real *v, int N, const dominio_t *d)
{
    for (int li = 0; li <= d->nloc + 1; ++li) {
        heat_init_fila(u + (size_t)li * N, N, d->ini - 1 + li);
        heat_init_fila(v + (size_t)li * N, N, d->ini - 1 + li);
    }
}

/* Filas locales desde..hasta (inclusive). Es el mismo bucle que el secuencial. */
static void calcula_filas(real *v, const real *u, int N, int desde, int hasta,
                          int modo)
{
#ifdef _OPENMP
#pragma omp parallel for default(none) shared(u, v, N, desde, hasta, modo) schedule(static)
#endif
    for (int li = desde; li <= hasta; ++li)
        heat_fila(v + (size_t)li * N, u + (size_t)(li - 1) * N,
                  u + (size_t)li * N, u + (size_t)(li + 1) * N, N, modo);
}

/* Intercambio de halos con MPI_Sendrecv, en dos fases. */
static void intercambia(real *u, int N, const dominio_t *d)
{
    /* fase 1: mi primera fila sube; de abajo me llega mi fantasma inferior */
    MPI_Sendrecv(u + (size_t)N, N, MPI_REAL_T, d->arriba, 0,
                 u + (size_t)(d->nloc + 1) * N, N, MPI_REAL_T, d->abajo, 0,
                 MPI_COMM_WORLD, MPI_STATUS_IGNORE);
    /* fase 2: mi ultima fila baja; de arriba me llega mi fantasma superior */
    MPI_Sendrecv(u + (size_t)d->nloc * N, N, MPI_REAL_T, d->abajo, 1,
                 u, N, MPI_REAL_T, d->arriba, 1,
                 MPI_COMM_WORLD, MPI_STATUS_IGNORE);
}

/* Una repeticion: iters iteraciones. Devuelve la malla con el resultado y
   acumula en *tcomm el tiempo pasado en la comunicacion. */
static real *itera(real *u, real *v, int N, int iters, int modo, int solape,
                   const dominio_t *d, double *tcomm)
{
    const int nloc = d->nloc;
    double tc = 0.0;
    for (int t = 0; t < iters; ++t) {
        if (!solape) {
            const double c0 = MPI_Wtime();
            intercambia(u, N, d);
            tc += MPI_Wtime() - c0;
            calcula_filas(v, u, N, 1, nloc, modo);
        } else {
            MPI_Request req[4];
            double c0 = MPI_Wtime();
            MPI_Irecv(u, N, MPI_REAL_T, d->arriba, 1, MPI_COMM_WORLD, &req[0]);
            MPI_Irecv(u + (size_t)(nloc + 1) * N, N, MPI_REAL_T, d->abajo, 0,
                      MPI_COMM_WORLD, &req[1]);
            MPI_Isend(u + (size_t)N, N, MPI_REAL_T, d->arriba, 0,
                      MPI_COMM_WORLD, &req[2]);
            MPI_Isend(u + (size_t)nloc * N, N, MPI_REAL_T, d->abajo, 1,
                      MPI_COMM_WORLD, &req[3]);
            tc += MPI_Wtime() - c0;
            if (nloc > 2)          /* interior: no depende de las fantasmas */
                calcula_filas(v, u, N, 2, nloc - 1, modo);
            c0 = MPI_Wtime();
            MPI_Waitall(4, req, MPI_STATUSES_IGNORE);
            tc += MPI_Wtime() - c0;
            calcula_filas(v, u, N, 1, 1, modo);          /* frontera superior */
            if (nloc > 1)
                calcula_filas(v, u, N, nloc, nloc, modo); /* frontera inferior */
        }
        real *tmp = u;
        u = v;
        v = tmp;
    }
    *tcomm = tc;
    return u;
}

static void aborta(const char *msg, int rank)
{
    if (rank == 0)
        fprintf(stderr, "%s\n", msg);
    MPI_Finalize();
    exit(EXIT_FAILURE);
}

int main(int argc, char **argv)
{
#ifdef _OPENMP
    int nivel;
    MPI_Init_thread(&argc, &argv, MPI_THREAD_FUNNELED, &nivel);
#else
    MPI_Init(&argc, &argv);
#endif
    dominio_t d;
    MPI_Comm_size(MPI_COMM_WORLD, &d.P);
    MPI_Comm_rank(MPI_COMM_WORLD, &d.rank);
#ifdef _OPENMP
    if (nivel < MPI_THREAD_FUNNELED)
        aborta("La biblioteca MPI no da MPI_THREAD_FUNNELED", d.rank);
#endif

    long N, iters, modo, reps = 5, calent = 10;
    if (argc < 4 || !lee_entero(argv[1], 3, 46340, &N)
        || !lee_entero(argv[2], 1, 100000000, &iters)
        || !lee_entero(argv[3], 0, 1, &modo))
        aborta("Uso: mpirun -np P termo_mpi N iteraciones modo(0|1) [reps=5] "
               "[calentamiento=10] [variante=bloqueante|solape] [volcado=f.bin]",
               d.rank);
    const char *o;
    if ((o = opcion(argc, argv, 4, "reps")) && !lee_entero(o, 1, 1000, &reps))
        aborta("reps fuera de rango", d.rank);
    if ((o = opcion(argc, argv, 4, "calentamiento"))
        && !lee_entero(o, 0, 100000000, &calent))
        aborta("calentamiento fuera de rango", d.rank);
    const char *var = opcion(argc, argv, 4, "variante");
    if (var == NULL)
        var = "bloqueante";
    if (strcmp(var, "bloqueante") != 0 && strcmp(var, "solape") != 0)
        aborta("variante debe ser bloqueante o solape", d.rank);
    const int solape = strcmp(var, "solape") == 0;
    const char *volcado = opcion(argc, argv, 4, "volcado");
    if (d.P > N - 2)
        aborta("Hay mas procesos que filas interiores", d.rank);

    reparto((int)N - 2, d.P, d.rank, &d.ini, &d.nloc);
    d.arriba = d.rank > 0 ? d.rank - 1 : MPI_PROC_NULL;
    d.abajo = d.rank < d.P - 1 ? d.rank + 1 : MPI_PROC_NULL;

    int hilos = 1;
#ifdef _OPENMP
    omp_set_dynamic(0);
#pragma omp parallel default(none) shared(hilos)
    {
#pragma omp single
        hilos = omp_get_num_threads();
    }
#endif

    const size_t loc = (size_t)(d.nloc + 2) * (size_t)N;
    real *u = malloc(loc * sizeof(real));
    real *v = malloc(loc * sizeof(real));
    double *t = malloc((size_t)reps * sizeof *t);
    double *tc = malloc((size_t)reps * sizeof *tc);
    double *tcmax = malloc((size_t)reps * sizeof *tcmax);
    if (!u || !v || !t || !tc || !tcmax) {
        fprintf(stderr, "Proceso %d: sin memoria\n", d.rank);
        MPI_Abort(MPI_COMM_WORLD, 1);
    }

    double basura;
    if (calent > 0) {
        inicializa(u, v, (int)N, &d);
        (void)itera(u, v, (int)N, (int)(calent < iters ? calent : iters),
                    (int)modo, solape, &d, &basura);
    }
    real *final = u;
    for (long r = 0; r < reps; ++r) {
        inicializa(u, v, (int)N, &d);
        double tcomm;
        /* barrera ANTES: si no, se cronometra tambien lo que tardaron los
           otros procesos en llegar hasta aqui, que no es tiempo de calculo */
        MPI_Barrier(MPI_COMM_WORLD);
        const double t0 = MPI_Wtime();
        final = itera(u, v, (int)N, (int)iters, (int)modo, solape, &d, &tcomm);
        const double dt = MPI_Wtime() - t0;
        double dtmax, tcsum, tcm;
        /* el tiempo del trabajo es el del proceso MAS LENTO, no el del rank 0 */
        MPI_Allreduce(&dt, &dtmax, 1, MPI_DOUBLE, MPI_MAX, MPI_COMM_WORLD);
        MPI_Allreduce(&tcomm, &tcsum, 1, MPI_DOUBLE, MPI_SUM, MPI_COMM_WORLD);
        MPI_Allreduce(&tcomm, &tcm, 1, MPI_DOUBLE, MPI_MAX, MPI_COMM_WORLD);
        t[r] = dtmax;
        tc[r] = tcsum / d.P;
        tcmax[r] = tcm;
    }

    /* Firma global: cada proceso firma SOLO sus filas propias (nunca las
       fantasma, que son copia de las del vecino y se contarian dos veces). */
    firma_t f;
    firma_inicia(&f);
    firma_acumula(&f, final + N, (size_t)d.nloc * (size_t)N);
    double sumas[2] = {f.suma, f.norma2}, sumas_g[2], max_g;
    MPI_Reduce(sumas, sumas_g, 2, MPI_DOUBLE, MPI_SUM, 0, MPI_COMM_WORLD);
    MPI_Reduce(&f.maxabs, &max_g, 1, MPI_DOUBLE, MPI_MAX, 0, MPI_COMM_WORLD);

    /* Reparto efectivo, para comprobar que esta equilibrado. */
    int *nl = NULL, *ini = NULL;
    if (d.rank == 0) {
        nl = malloc((size_t)d.P * sizeof *nl);
        ini = malloc((size_t)d.P * sizeof *ini);
    }
    MPI_Gather(&d.nloc, 1, MPI_INT, nl, 1, MPI_INT, 0, MPI_COMM_WORLD);
    MPI_Gather(&d.ini, 1, MPI_INT, ini, 1, MPI_INT, 0, MPI_COMM_WORLD);

    /* Volcado (fuera del cronometro): el proceso 0 recoge las filas propias. */
    int ok = 1;
    if (volcado != NULL) {
        real *global = NULL;
        int *cnt = NULL, *desp = NULL;
        if (d.rank == 0) {
            global = malloc((size_t)N * (size_t)N * sizeof(real));
            cnt = malloc((size_t)d.P * sizeof *cnt);
            desp = malloc((size_t)d.P * sizeof *desp);
            for (int r = 0; r < d.P; ++r) {
                cnt[r] = nl[r] * (int)N;
                desp[r] = ini[r] * (int)N;
            }
        }
        MPI_Gatherv(final + N, d.nloc * (int)N, MPI_REAL_T, global, cnt, desp,
                    MPI_REAL_T, 0, MPI_COMM_WORLD);
        if (d.rank == 0) {
            heat_init_fila(global, (int)N, 0);
            heat_init_fila(global + (size_t)(N - 1) * N, (int)N, (int)N - 1);
            ok = volcado_escribe(volcado, global, (int)N, (int)iters, (int)modo);
            free(global);
            free(cnt);
            free(desp);
        }
    }

    if (d.rank == 0) {
        resultado_t res;
#ifdef _OPENMP
        resultado_inicia(&res, "hibrido", var);
#else
        resultado_inicia(&res, "mpi", var);
#endif
        res.N = (int)N;
        res.iters = (int)iters;
        res.modo = (int)modo;
        res.procesos = d.P;
        res.hilos = hilos;
        res.reps = (int)reps;
        resume_tiempos(t, (int)reps, &res.t_min, &res.t_med, &res.t_max);
        long mejor = 0;
        for (long r = 1; r < reps; ++r)
            if (t[r] < t[mejor])
                mejor = r;
        res.t_comm = tc[mejor];
        res.frac_comm = tc[mejor] / t[mejor];
        res.firma.suma = sumas_g[0];
        res.firma.norma2 = sumas_g[1];
        res.firma.maxabs = max_g;

        int nmin = nl[0], nmax = nl[0];
        for (int r = 1; r < d.P; ++r) {
            if (nl[r] < nmin) nmin = nl[r];
            if (nl[r] > nmax) nmax = nl[r];
        }
        printf("# TermoHPC II | MPI %s, bandas de filas | real=%s | reloj=MPI_Wtime(), maximo entre procesos\n",
               var, NOMBRE_REAL);
        printf("# N=%ld iteraciones=%ld modo=%ld procesos=%d hilos_por_proceso=%d "
               "repeticiones=%ld calentamiento=%ld\n", N, iters, modo, d.P, hilos,
               reps, calent);
        printf("# reparto de las %ld filas interiores: min=%d max=%d | filas(ini)=",
               N - 2, nmin, nmax);
        for (int r = 0; r < d.P; ++r)
            printf("%s%d(%d)", r ? "," : "", nl[r], ini[r]);
        printf("\n# tiempos_s=");
        for (long r = 0; r < reps; ++r)
            printf("%s%.6f", r ? "," : "", t[r]);
        printf("\n# t_comm_medio_s=");
        for (long r = 0; r < reps; ++r)
            printf("%s%.6f", r ? "," : "", tc[r]);
        printf("\n# t_comm_max_s=");
        for (long r = 0; r < reps; ++r)
            printf("%s%.6f", r ? "," : "", tcmax[r]);
        printf("\n");
        resultado_cabecera();
        resultado_imprime(&res);
        free(nl);
        free(ini);
    }
    free(u);
    free(v);
    free(t);
    free(tc);
    free(tcmax);
    MPI_Bcast(&ok, 1, MPI_INT, 0, MPI_COMM_WORLD);
    MPI_Finalize();
    return ok ? EXIT_SUCCESS : EXIT_FAILURE;
}
