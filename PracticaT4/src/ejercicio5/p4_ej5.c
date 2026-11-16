/* p4_ej5.c - la difusion de calor de calor_sec.c repartida entre procesos MPI,
   con halos, y verificada posicion a posicion contra el secuencial.
   mpicc -O2 -Wall -Wextra -o p4_ej5 p4_ej5.c ; mpirun -np 4 ./p4_ej5
   Para probar con pocos datos: mpirun -np 2 ./p4_ej5 [pasos] [puntos]
   (con 32 puntos o menos imprime la barra entera, paralela y secuencial) */
#include <stdio.h>
#include <stdlib.h>
#include <mpi.h>

#define N     4000000   /* puntos de la barra, como en calor_sec.c */
#define PASOS 200       /* pasos de tiempo */
#define ALFA  0.2       /* difusividad, con ALFA <= 0.5 el metodo es estable */

#define ET_HACIA_IZQ 0  /* etiqueta del valor que viaja al vecino izquierdo */
#define ET_HACIA_DER 1  /* etiqueta del valor que viaja al vecino derecho */
#define MAX_IMPRIMIR 32 /* barras de este tamano o menos se imprimen enteras */

/* El trozo que le toca al rango 'yo' cuando hay 'cuantos' procesos: los
   primeros n%cuantos procesos se llevan un punto mas. Igual que en el ej. 1. */
static void reparto(long n, int yo, int cuantos, long *inicio, long *fin)
{
    long base = n / cuantos, sobran = n % cuantos;
    *inicio = yo * base + (yo < sobran ? yo : sobran);
    *fin = *inicio + base + (yo < sobran ? 1 : 0);
}

/* Un paso: cada punto interior se acerca a la media de sus vecinos. Es la
   misma funcion que en calor_sec.c, para que las cuentas sean las mismas. */
static void un_paso(const double *u, double *v, long desde, long hasta)
{
    for (long i = desde; i < hasta; i++)
        v[i] = u[i] + ALFA * (u[i - 1] - 2.0 * u[i] + u[i + 1]);
}

/* La barra empieza fria, con el extremo izquierdo caliente (secuencial). */
static void inicial(double *u, long n)
{
    for (long i = 0; i < n; i++) u[i] = 0.0;
    u[0] = 100.0;
}

/* Lo mismo para mi trozo: u[1..mios] son los puntos globales
   inicio..inicio+mios-1, y u[0] y u[mios+1] son los halos. */
static void inicial_trozo(double *u, long mios, long inicio)
{
    for (long i = 0; i < mios + 2; i++) u[i] = 0.0;
    if (inicio == 0) u[1] = 100.0;  /* el punto global 0 es mio */
}

/* La referencia: calor_sec.c tal cual, sin cronometrar. Devuelve la barra
   final; el que llama la libera. */
static double *secuencial(long n, int pasos)
{
    double *u = malloc(n * sizeof *u), *v = malloc(n * sizeof *v);
    if (!u || !v) return NULL;
    inicial(u, n);
    inicial(v, n);
    for (int p = 0; p < pasos; p++) {
        un_paso(u, v, 1, n - 1);
        double *aux = u; u = v; v = aux;
    }
    free(v);
    return u;
}

int main(int argc, char **argv)
{
    MPI_Init(&argc, &argv);
    int yo, cuantos;
    MPI_Comm_rank(MPI_COMM_WORLD, &yo);
    MPI_Comm_size(MPI_COMM_WORLD, &cuantos);

    int pasos = argc > 1 ? atoi(argv[1]) : PASOS;
    long n = argc > 2 ? atol(argv[2]) : N;
    /* Cada rango necesita al menos un punto, o su halo no tendria de donde
       salir. */
    if (pasos < 0 || n < 3 || n < cuantos) {
        if (yo == 0)
            fprintf(stderr, "hace falta pasos >= 0 y "
                            "puntos >= max(3, procesos)\n");
        MPI_Finalize();
        return 1;
    }

    long inicio, fin;
    reparto(n, yo, cuantos, &inicio, &fin);
    long mios = fin - inicio;

    /* Vecinos: los extremos de la barra no tienen, y con MPI_PROC_NULL el
       Sendrecv correspondiente no hace nada. Asi el bucle no lleva ningun
       if. */
    int izq = yo > 0 ? yo - 1 : MPI_PROC_NULL;
    int der = yo < cuantos - 1 ? yo + 1 : MPI_PROC_NULL;

    /* mios + 2 casillas: mis puntos y un halo a cada lado. Los dos buffers
       empiezan igual, asi que el punto global 0 (100.0) y el N-1 (0.0) estan
       en ambos y no se pierden al intercambiar los punteros. */
    double *u = malloc((mios + 2) * sizeof *u);
    double *v = malloc((mios + 2) * sizeof *v);
    if (!u || !v) {
        fprintf(stderr, "rango %d: sin memoria\n", yo);
        MPI_Abort(MPI_COMM_WORLD, 1);
    }
    inicial_trozo(u, mios, inicio);
    inicial_trozo(v, mios, inicio);

    /* Que puntos calculo, en indices locales: mis puntos globales menos el 0
       y el N-1, que son frontera y no se tocan. El global g esta en
       u[g - inicio + 1]. */
    long primero_global = inicio > 1 ? inicio : 1;
    long ultimo_global = fin < n - 1 ? fin : n - 1;       /* sin incluir */
    long desde = primero_global - inicio + 1;
    long hasta = ultimo_global - inicio + 1;

    MPI_Barrier(MPI_COMM_WORLD);          /* que todos salgan a la vez */
    double t0 = MPI_Wtime();
    for (int p = 0; p < pasos; p++) {
        /* Los halos se rellenan sobre la u de este paso, justo antes de
           calcular: da igual lo que hubiera en ellos antes del intercambio
           de punteros. */
        /* Mi primer punto viaja al vecino de la izquierda y, a cambio, recibo
           del de la derecha el suyo: eso llena mi halo derecho. */
        MPI_Sendrecv(&u[1], 1, MPI_DOUBLE, izq, ET_HACIA_IZQ,
                     &u[mios + 1], 1, MPI_DOUBLE, der, ET_HACIA_IZQ,
                     MPI_COMM_WORLD, MPI_STATUS_IGNORE);
        /* Y al reves: mi ultimo punto va a la derecha y lleno el halo
           izquierdo. */
        MPI_Sendrecv(&u[mios], 1, MPI_DOUBLE, der, ET_HACIA_DER,
                     &u[0], 1, MPI_DOUBLE, izq, ET_HACIA_DER,
                     MPI_COMM_WORLD, MPI_STATUS_IGNORE);
        un_paso(u, v, desde, hasta);
        /* lo calculado pasa a ser lo actual */
        double *aux = u; u = v; v = aux;
    }
    double t_mio = MPI_Wtime() - t0;

    /* Lo que tarda el programa es lo que tarda el rango mas lento. */
    double t_max;
    MPI_Reduce(&t_mio, &t_max, 1, MPI_DOUBLE, MPI_MAX, 0, MPI_COMM_WORLD);

    /* Recogida en el rango 0: cada rango manda sus puntos, sin los halos, y el
       rango 0 los coloca en su sitio con las cuentas de reparto(). */
    double *barra = NULL;
    int *cuentas = NULL, *desplazamientos = NULL;
    if (yo == 0) {
        barra = malloc(n * sizeof *barra);
        cuentas = malloc(cuantos * sizeof *cuentas);
        desplazamientos = malloc(cuantos * sizeof *desplazamientos);
        if (!barra || !cuentas || !desplazamientos) {
            fprintf(stderr, "rango 0: sin memoria para la recogida\n");
            MPI_Abort(MPI_COMM_WORLD, 1);
        }
        for (int r = 0; r < cuantos; r++) {
            long ini_r, fin_r;
            reparto(n, r, cuantos, &ini_r, &fin_r);
            cuentas[r] = (int)(fin_r - ini_r);
            desplazamientos[r] = (int)ini_r;
        }
    }
    MPI_Gatherv(&u[1], (int)mios, MPI_DOUBLE,
                barra, cuentas, desplazamientos, MPI_DOUBLE, 0, MPI_COMM_WORLD);

    if (yo == 0) {
        double *referencia = secuencial(n, pasos);
        if (!referencia) {
            fprintf(stderr, "rango 0: sin memoria para la referencia\n");
            MPI_Abort(MPI_COMM_WORLD, 1);
        }
        /* Identico, no parecido: se compara con != y sin tolerancia. */
        long distintas = 0;
        double suma = 0.0, suma_ref = 0.0;
        for (long i = 0; i < n; i++) {
            if (barra[i] != referencia[i]) distintas++;
            suma += barra[i];
            suma_ref += referencia[i];
        }
        if (n <= MAX_IMPRIMIR) {
            for (long i = 0; i < n; i++)
                printf("  i = %2ld   paralelo %.10e   secuencial %.10e%s\n",
                       i, barra[i], referencia[i],
                       barra[i] != referencia[i] ? "   <-- distinto" : "");
        }
        printf("%2d procesos   paralelo  %.4f s   posiciones distintas %ld   "
               "suma %.10e   suma secuencial %.10e\n",
               cuantos, t_max, distintas, suma, suma_ref);
        free(referencia);
        free(barra);
        free(cuentas);
        free(desplazamientos);
    }

    free(u);
    free(v);
    MPI_Finalize();
    return 0;
}
