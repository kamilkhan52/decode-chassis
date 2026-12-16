/* EXP75: streaming memory bandwidth ceiling on the node that runs llama.cpp (read-only sum and STREAM-style triad).
   Arrays are first-touched in parallel (NUMA-local pages); best of REPS timed passes. Build on the compute node:
     gcc -O3 -march=native -fopenmp -o exp75_membw tools/exp75_membw.c
   Run: OMP_NUM_THREADS=<t> OMP_PROC_BIND=spread OMP_PLACES=cores ./exp75_membw <GiB per array>   */
#include <omp.h>
#include <stdio.h>
#include <stdlib.h>

#define REPS 10

int main(int argc, char **argv) {
    double gib = argc > 1 ? atof(argv[1]) : 4.0;
    size_t n = (size_t)(gib * (1ULL << 30) / sizeof(double));
    double *a = aligned_alloc(64, n * sizeof(double)), *b = aligned_alloc(64, n * sizeof(double)),
           *c = aligned_alloc(64, n * sizeof(double));
    if (!a || !b || !c) { fprintf(stderr, "alloc failed\n"); return 1; }
#pragma omp parallel for schedule(static)
    for (size_t i = 0; i < n; i++) { a[i] = 1.0; b[i] = 2.0; c[i] = 0.0; }
    double best_read = 1e30, best_triad = 1e30, sink = 0.0;
    for (int r = 0; r < REPS; r++) {
        double s = 0.0, t0 = omp_get_wtime();
#pragma omp parallel for schedule(static) reduction(+ : s)
        for (size_t i = 0; i < n; i++) s += a[i] + b[i];
        double t1 = omp_get_wtime();
        sink += s;
        if (t1 - t0 < best_read) best_read = t1 - t0;
        t0 = omp_get_wtime();
#pragma omp parallel for schedule(static)
        for (size_t i = 0; i < n; i++) c[i] = a[i] + 3.0 * b[i];
        t1 = omp_get_wtime();
        if (t1 - t0 < best_triad) best_triad = t1 - t0;
    }
    double bytes = (double)n * sizeof(double);
    printf("{\"threads\": %d, \"gib_per_array\": %.2f, \"read_GBps\": %.1f, \"triad_GBps\": %.1f, "
           "\"triad_with_write_allocate_GBps\": %.1f, \"sink\": %.1f}\n",
           omp_get_max_threads(), gib, 2 * bytes / best_read / 1e9, 3 * bytes / best_triad / 1e9,
           4 * bytes / best_triad / 1e9, sink * 0);
    return 0;
}
