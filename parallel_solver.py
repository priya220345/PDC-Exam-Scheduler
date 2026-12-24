"""Runs the same set of searches sequentially or across worker processes."""
import multiprocessing as mp
import time
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from scheduler import solve

def run(problem, workers=0, tasks=8, iterations=1500, seed=1):
    """workers=0 means sequential. Returns (best result, seconds)."""
    seeds = range(seed, seed + tasks)
    job = partial(solve, problem, iterations=iterations)
    start = time.perf_counter()
    if workers == 0:
        results = [job(s) for s in seeds]
    else:
        # "spawn" behaves the same on Windows, macOS and Linux
        with ProcessPoolExecutor(max_workers=workers, mp_context=mp.get_context("spawn")) as pool:
            results = list(pool.map(job, seeds))
    seconds = time.perf_counter() - start
    best = min(results, key=lambda r: (r["cost"], r["seed"]))  # coordinator picks the winner
    return best, seconds
