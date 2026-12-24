
import statistics
import csv

from problem import DeliveryProblem
from local_search import LocalSearchProblem

from ucs import ucs
from hill_climbing import hill_climbing
from simulated_annealing import simulated_annealing
from genetic_algorithm import genetic_algorithm


problem = DeliveryProblem()

optimal_cost = ucs(problem)["path_cost"]

SEEDS = list(range(42, 52))

algorithms = {
    "Hill Climbing": hill_climbing,
    "Simulated Annealing": simulated_annealing,
    "Genetic Algorithm": genetic_algorithm
}

all_results = []


def validate(result):

    assert result["found"]

    path = result["path"]
    states = result["state_path"]

    assert states[0] == problem.initial_state
    assert problem.is_goal(states[-1])

    assert path[0] == problem.warehouse
    assert path[-1] == problem.warehouse

    assert set(problem.deliveries).issubset(path)

    assert sorted(result["delivery_order"]) == (
        sorted(problem.deliveries)
    )

    actual_cost = 0

    for a, b in zip(states, states[1:]):

        successors = dict(
            problem.successors(a)
        )

        assert b in successors

        actual_cost += successors[b]

    assert actual_cost == result["path_cost"]

    assert actual_cost >= optimal_cost

    assert len(path) - 1 == result["steps"]

    history = result["history"]

    # Best-so-far cost must never increase.
    assert all(
        b <= a
        for a, b in zip(history, history[1:])
    )

    assert history[-1] == result["path_cost"]


print("=" * 100)
print("LOCAL SEARCH EXPERIMENTS")
print("=" * 100)

print("Optimal UCS cost:", optimal_cost)
print("Random seeds:", SEEDS)

for name, algorithm in algorithms.items():

    print("\n" + "=" * 100)
    print(name.upper())
    print("=" * 100)

    results = []

    for seed in SEEDS:

        # Fresh environment and cache for each run.
        local = LocalSearchProblem(problem)

        result = algorithm(
            local,
            seed=seed
        )

        validate(result)

        results.append(result)

        gap = (
            (result["path_cost"] - optimal_cost)
            / optimal_cost
            * 100
        )

        print(
            f"Seed {seed} | "
            f"Cost: {result['path_cost']:4} | "
            f"Steps: {result['steps']:3} | "
            f"Gap: {gap:6.2f}% | "
            f"Time: {result['running_time'] * 1000:.3f} ms"
        )

        all_results.append({
            "algorithm": name,
            "seed": seed,
            "path_cost": result["path_cost"],
            "steps": result["steps"],
            "iterations": result["iterations"],
            "evaluations": result["evaluations"],
            "running_time": result["running_time"],
            "preprocessing_time": result["preprocessing_time"],
            "optimality_gap": gap
        })

    costs = [
        r["path_cost"]
        for r in results
    ]

    times = [
        r["running_time"] * 1000
        for r in results
    ]

    optimal_runs = sum(
        cost == optimal_cost
        for cost in costs
    )

    print("\nSUMMARY")
    print("Best cost:", min(costs))
    print("Average cost:", statistics.mean(costs))
    print("Worst cost:", max(costs))

    print(
        "Standard deviation:",
        round(statistics.stdev(costs), 3)
    )

    print(
        "Average running time:",
        round(statistics.mean(times), 3),
        "ms"
    )

    print(
        f"Optimal solution rate: "
        f"{optimal_runs}/{len(SEEDS)}"
    )


# Save experimental results.
with open(
    "local_search_results.csv",
    "w",
    newline="",
    encoding="utf-8"
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=all_results[0].keys()
    )

    writer.writeheader()
    writer.writerows(all_results)


print("\n" + "=" * 100)
print("ALL 30 LOCAL SEARCH RUNS PASSED VALIDATION")
print("Results saved to local_search_results.csv")
print("=" * 100)
