/* TermoHPC II - Ejercicio 3: latencia y ancho de banda de un mensaje MPI.
 *
 * Ping-pong entre dos procesos (adaptado del p4_ej4.c de la Practica 4). Da
 * el coste de mover UNA fila de halo, para separar en el intercambio lo que
 * es transferencia de lo que es espera, y para el modelo alfa + beta*bytes
 * con el que se comparan las descomposiciones 1D y 2D.
 *
 * Compilar: mpicc -O3 -march=native -std=c11 -Wall -Wextra
 *               src/ejercicio3/pingpong.c -o bin/pingpong
 * Uso: mpirun -np 2 pingpong
 */
#include <mpi.h>
#include <stdio.h>
#include <stdlib.h>

static int repeticiones(size_t bytes)
{
    if (bytes <= 4096U) return 20000;
    if (bytes <= 65536U) return 5000;
    if (bytes <= 1048576U) return 500;
    return 100;
}

static double ping_pong(char *buf, size_t bytes, int rep, int yo)
{
    const int otro = 1 - yo;
    MPI_Barrier(MPI_COMM_WORLD);
    const double t0 = MPI_Wtime();
    for (int r = 0; r < rep; ++r) {
        if (yo == 0) {
            MPI_Send(buf, (int)bytes, MPI_BYTE, otro, 0, MPI_COMM_WORLD);
            MPI_Recv(buf, (int)bytes, MPI_BYTE, otro, 0, MPI_COMM_WORLD, MPI_STATUS_IGNORE);
        } else {
            MPI_Recv(buf, (int)bytes, MPI_BYTE, otro, 0, MPI_COMM_WORLD, MPI_STATUS_IGNORE);
            MPI_Send(buf, (int)bytes, MPI_BYTE, otro, 0, MPI_COMM_WORLD);
        }
    }
    return MPI_Wtime() - t0;
}

int main(int argc, char **argv)
{
    MPI_Init(&argc, &argv);
    int yo, P;
    MPI_Comm_rank(MPI_COMM_WORLD, &yo);
    MPI_Comm_size(MPI_COMM_WORLD, &P);
    if (P != 2) {
        if (yo == 0)
            fprintf(stderr, "Hacen falta exactamente 2 procesos\n");
        MPI_Finalize();
        return EXIT_FAILURE;
    }
    if (yo == 0) {
        printf("# ping-pong MPI entre 2 procesos; t_ida = (ida y vuelta)/2; criterio: minimo de 3 tandas\n");
        printf("bytes,repeticiones,t_ida_us,GB_s\n");
    }
    for (size_t bytes = 4; bytes <= 4U * 1024U * 1024U; bytes *= 2) {
        char *buf = malloc(bytes);
        if (buf == NULL)
            MPI_Abort(MPI_COMM_WORLD, 1);
        for (size_t i = 0; i < bytes; ++i)
            buf[i] = (char)(i % 127);
        const int rep = repeticiones(bytes);
        (void)ping_pong(buf, bytes, rep / 10 + 1, yo);   /* calentamiento */
        double mejor = 1e30;
        for (int tanda = 0; tanda < 3; ++tanda) {
            const double s = ping_pong(buf, bytes, rep, yo);
            if (s < mejor)
                mejor = s;
        }
        if (yo == 0) {
            const double ida = mejor / rep / 2.0;
            printf("%zu,%d,%.4f,%.3f\n", bytes, rep, ida * 1e6, bytes / ida / 1e9);
            fflush(stdout);
        }
        free(buf);
    }
    MPI_Finalize();
    return EXIT_SUCCESS;
}
