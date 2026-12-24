
from problem import DeliveryProblem
from heuristics import DeliveryHeuristics

from ucs import ucs
from greedy import greedy
from Astar import  astar


problem = DeliveryProblem()


def validate_solution(result):

    assert result["found"], "No solution found"

    states = result["state_path"]
    path = result["path"]

    assert states[0] == problem.initial_state

    assert problem.is_goal(states[-1])

    assert path == [
        position for position, _ in states
    ]

    actual_cost = 0

    for current, following in zip(states, states[1:]):

        valid_successors = dict(
            problem.successors(current)
        )

        assert following in valid_successors, (
            f"Invalid transition: {current} -> {following}"
        )

        actual_cost += valid_successors[following]

    assert actual_cost == result["path_cost"]

    assert len(path) - 1 == result["steps"]

    assert set(problem.deliveries).issubset(path)

    assert path[0] == problem.warehouse
    assert path[-1] == problem.warehouse

    return True


# Optimal reference
ucs_result = ucs(problem)
validate_solution(ucs_result)

optimal_cost = ucs_result["path_cost"]

results = {
    "UCS": ucs_result
}

# Fresh heuristic objects for each configuration.
# This prevents earlier runs from warming MST caches.
for algorithm_name, algorithm in [
    ("Greedy", greedy),
    ("A*", astar)
]:

    for heuristic_name in ["h1", "h2"]:

        heuristics = DeliveryHeuristics(problem)

        heuristic = getattr(
            heuristics,
            heuristic_name
        )

        result = algorithm(
            problem,
            heuristic,
            record_trace=False
        )

        name = f"{algorithm_name} ({heuristic_name.upper()})"

        validate_solution(result)

        results[name] = result


print("=" * 95)
print("INFORMED SEARCH COMPARISON")
print("=" * 95)

print(
    f"{'Algorithm':<16}"
    f"{'Cost':>8}"
    f"{'Steps':>8}"
    f"{'Generated':>12}"
    f"{'Expanded':>12}"
    f"{'Frontier':>12}"
    f"{'Time(ms)':>12}"
    f"{'Gap %':>10}"
)

print("-" * 95)

for name, result in results.items():

    gap = (
        (result["path_cost"] - optimal_cost)
        / optimal_cost
        * 100
    )

    print(
        f"{name:<16}"
        f"{result['path_cost']:>8}"
        f"{result['steps']:>8}"
        f"{result['generated']:>12}"
        f"{result['expanded']:>12}"
        f"{result['max_frontier']:>12}"
        f"{result['running_time'] * 1000:>12.3f}"
        f"{gap:>10.2f}"
    )


# Optimality validation
assert results["A* (H1)"]["path_cost"] == optimal_cost
assert results["A* (H2)"]["path_cost"] == optimal_cost

assert results["Greedy (H1)"]["path_cost"] >= optimal_cost
assert results["Greedy (H2)"]["path_cost"] >= optimal_cost

print("\nOptimal reference cost:", optimal_cost)

print("\nAll routes are valid.")
print("All deliveries were completed.")
print("All motorcycles returned to the warehouse.")
print("Both A* configurations match the optimal UCS cost.")

print("\n" + "=" * 95)
print("ALL INFORMED SEARCH TESTS PASSED")
print("=" * 95)
