
import csv
import gc
import statistics
import tracemalloc

from itertools import permutations
from time import perf_counter

from problem import DeliveryProblem
from heuristics import DeliveryHeuristics
from local_search import LocalSearchProblem

from bfs import bfs
from dfs import dfs
from ucs import ucs
from ids import ids

from greedy import greedy
from Astar import astar

from hill_climbing import hill_climbing
from simulated_annealing import simulated_annealing
from genetic_algorithm import genetic_algorithm


SEEDS = list(range(42, 52))


# ==========================================
# ALGORITHM REGISTRY
# ==========================================

def run_algorithm(name, problem, seed=42):

    if name == "BFS":
        return bfs(problem)

    if name == "DFS":
        return dfs(problem)

    if name == "UCS":
        return ucs(problem)

    if name == "IDS":
        return ids(problem)

    if name.startswith(("Greedy", "A*")):

        heuristics = DeliveryHeuristics(problem)

        heuristic = (
            heuristics.h1
            if name.endswith("H1")
            else heuristics.h2
        )

        algorithm = (
            greedy
            if name.startswith("Greedy")
            else astar
        )

        return algorithm(problem, heuristic)

    local = LocalSearchProblem(problem)

    if name == "Hill Climbing":
        return hill_climbing(local, seed=seed)

    if name == "Simulated Annealing":
        return simulated_annealing(local, seed=seed)

    if name == "Genetic Algorithm":
        return genetic_algorithm(local, seed=seed)

    raise ValueError(f"Unknown algorithm: {name}")


ALGORITHMS = [
    "BFS",
    "DFS",
    "UCS",
    "IDS",
    "Greedy H1",
    "Greedy H2",
    "A* H1",
    "A* H2",
    "Hill Climbing",
    "Simulated Annealing",
    "Genetic Algorithm"
]


LOCAL_ALGORITHMS = {
    "Hill Climbing",
    "Simulated Annealing",
    "Genetic Algorithm"
}


# ==========================================
# INDEPENDENT OPTIMALITY VERIFICATION
# ==========================================

def verify_optimal_cost(problem):

    local = LocalSearchProblem(problem)

    best_order = min(
        permutations(problem.deliveries),
        key=local.cost
    )

    best_cost = local.cost(best_order)

    print("\nEXHAUSTIVE VERIFICATION")
    print("Permutations checked:", 120)
    print("Optimal order:", best_order)
    print("Optimal cost:", best_cost)

    ucs_cost = ucs(problem)["path_cost"]

    assert best_cost == ucs_cost

    print("Exhaustive search matches UCS.")

    return best_cost


# ==========================================
# VALIDATE SOLUTIONS
# ==========================================

def validate_route(problem, result):

    if not result["found"]:
        return

    path = result["path"]

    assert path[0] == problem.warehouse
    assert path[-1] == problem.warehouse

    assert set(problem.deliveries).issubset(path)

    cost = 0

    for a, b in zip(path, path[1:]):

        assert b in problem.graph[a], (
            f"Illegal road: {a} -> {b}"
        )

        cost += problem.graph[a][b]

    assert cost == result["path_cost"]


# ==========================================
# TIME AND MEMORY MEASUREMENT
# ==========================================

def measure(name, problem, seed):

    gc.collect()

    # Timing run without memory tracing overhead.
    start = perf_counter()

    result = run_algorithm(
        name, problem, seed
    )

    elapsed = perf_counter() - start

    validate_route(problem, result)

    gc.collect()

    # Separate run to measure peak Python memory.
    tracemalloc.start()

    try:

        memory_result = run_algorithm(
            name, problem, seed
        )

        _, peak = tracemalloc.get_traced_memory()

    finally:

        tracemalloc.stop()

    assert result["found"] == memory_result["found"]

    if result["found"]:

        assert (
            result["path_cost"]
            == memory_result["path_cost"]
        )

    return {
        "algorithm": name,
        "seed": seed,
        "found": result["found"],
        "path_cost": result["path_cost"],
        "steps": result["steps"],
        "time_ms": elapsed * 1000,
        "peak_memory_kb": peak / 1024,
        "generated": result.get("generated"),
        "expanded": result.get("expanded"),
        "max_frontier": result.get("max_frontier"),
        "evaluations": result.get("evaluations")
    }


# ==========================================
# SUMMARY HELPERS
# ==========================================

def average(values):

    valid = [
        value
        for value in values
        if value is not None
    ]

    return (
        statistics.mean(valid)
        if valid
        else None
    )


def summarize(name, runs, optimal_cost):

    successful = [
        r for r in runs if r["found"]
    ]

    costs = [
        r["path_cost"]
        for r in successful
    ]

    mean_cost = average(costs)

    optimal_runs = sum(
        cost == optimal_cost
        for cost in costs
    )

    return {
        "algorithm": name,
        "runs": len(runs),
        "successful_runs": len(successful),

        "best_cost": min(costs) if costs else None,

        "average_cost": mean_cost,

        "worst_cost": max(costs) if costs else None,

        "average_steps": average([
            r["steps"] for r in successful
        ]),

        "average_time_ms": average([
            r["time_ms"] for r in runs
        ]),

        "average_memory_kb": average([
            r["peak_memory_kb"] for r in runs
        ]),

        "average_generated": average([
            r["generated"] for r in runs
        ]),

        "average_expanded": average([
            r["expanded"] for r in runs
        ]),

        "average_frontier": average([
            r["max_frontier"] for r in runs
        ]),

        "average_evaluations": average([
            r["evaluations"] for r in runs
        ]),

        "optimality_gap": (
            (mean_cost - optimal_cost)
            / optimal_cost * 100
            if mean_cost is not None
            else None
        ),

        "optimal_rate": (
            optimal_runs / len(runs) * 100
        ),

        "success_rate": (
            len(successful) / len(runs) * 100
        )
    }


def save_csv(filename, rows):

    with open(
        filename,
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=rows[0].keys()
        )

        writer.writeheader()
        writer.writerows(rows)


# ==========================================
# MAIN EXPERIMENT
# ==========================================

def main():

    problem = DeliveryProblem()

    optimal_cost = verify_optimal_cost(problem)

    all_runs = []
    summaries = []

    print("\n" + "=" * 100)
    print("PHASE II - FULL ALGORITHM BENCHMARK")
    print("=" * 100)

    for name in ALGORITHMS:

        print(f"\nBenchmarking {name}...", flush=True)

        runs = []

        for seed in SEEDS:

            result = measure(
                name,
                problem,
                seed
            )

            if result["found"]:

                assert (
                    result["path_cost"]
                    >= optimal_cost
                )

            runs.append(result)
            all_runs.append(result)

            print(
                f"Run {seed - 41:02d}/10 | "
                f"Cost: {result['path_cost']} | "
                f"Time: {result['time_ms']:.3f} ms"
            )

        summaries.append(
            summarize(name, runs, optimal_cost)
        )

    save_csv(
        "phase2_all_runs.csv",
        all_runs
    )

    save_csv(
        "phase2_comparison.csv",
        summaries
    )

    print("\n" + "=" * 110)

    print(
        f"{'Algorithm':<23}"
        f"{'Best':>8}"
        f"{'Average':>10}"
        f"{'Worst':>8}"
        f"{'Time(ms)':>12}"
        f"{'Mem(KB)':>12}"
        f"{'Gap %':>10}"
        f"{'Optimal %':>12}"
    )

    print("-" * 110)

    for row in summaries:

        if row["average_cost"] is None:

            print(
                f"{row['algorithm']:<23}"
                "No solution"
            )

            continue

        print(
            f"{row['algorithm']:<23}"
            f"{row['best_cost']:>8}"
            f"{row['average_cost']:>10.2f}"
            f"{row['worst_cost']:>8}"
            f"{row['average_time_ms']:>12.3f}"
            f"{row['average_memory_kb']:>12.2f}"
            f"{row['optimality_gap']:>10.2f}"
            f"{row['optimal_rate']:>12.1f}"
        )

    print("=" * 110)

    print("\nExperiments:", len(all_runs))
    print("Optimal reference:", optimal_cost)

    print("\nFiles generated:")
    print("phase2_all_runs.csv")
    print("phase2_comparison.csv")


if __name__ == "__main__":
    main()
