"""Sequential vs parallel comparison. Run: python benchmark.py"""
import os
import pandas as pd
from data_generator import generate
from parallel_solver import run
from scheduler import build_problem, to_table, validate

def compare(problem, data, worker_counts, tasks=8, iterations=1500):
    rows, base = [], None
    for w in [0] + list(worker_counts):
        best, seconds = run(problem, w, tasks, iterations)
        base = base or seconds
        hard = sum(validate(to_table(problem, best["plan"]), problem, data).values())
        speedup = base / seconds
        rows.append({"mode": "Sequential" if w == 0 else f"Parallel ({w})", "workers": max(w, 1),
                     "seconds": round(seconds, 3), "speedup": round(speedup, 2),
                     "efficiency_%": round(speedup / max(w, 1) * 100, 1), "hard_violations": hard,
                     "soft_penalty": round(best["penalty"], 1), "valid": hard == 0})
    return pd.DataFrame(rows)

if __name__ == "__main__":
    print("CPU cores:", os.cpu_count())
    for size in ["small", "medium", "large"]:
        data = generate(size)
        problem = build_problem(data)
        result = compare(problem, data, [1, 2, 4])
        print(f"\n{size.upper()} ({len(problem['events'])} sessions)\n{result.to_string(index=False)}")
        result.to_csv(f"benchmark_{size}.csv", index=False)
