
import heapq
from itertools import count
from time import perf_counter

from problem import DeliveryProblem
from heuristics import DeliveryHeuristics


def greedy(problem, heuristic, record_trace=False):

    start_time = perf_counter()
    start = problem.initial_state

    tie_breaker = count()

    frontier = [
        (heuristic(start), next(tie_breaker), start)
    ]

    discovered = {start}
    parent = {start: None}
    path_costs = {start: 0}

    generated = 0
    expanded = 0
    max_frontier = 1

    exploration_order = []

    while frontier:

        _, _, current = heapq.heappop(frontier)

        # Record search events for visualization.
        if record_trace:
            exploration_order.append(current)

        # Goal test
        if problem.is_goal(current):

            states = []
            state = current

            while state is not None:
                states.append(state)
                state = parent[state]

            states.reverse()

            return {
                "found": True,
                "path": [position for position, _ in states],
                "state_path": states,
                "path_cost": path_costs[current],
                "steps": len(states) - 1,
                "generated": generated,
                "expanded": expanded,
                "max_frontier": max_frontier,
                "running_time": perf_counter() - start_time,
                "exploration_order": exploration_order
            }

        expanded += 1

        for next_state, road_cost in problem.successors(current):

            generated += 1

            if next_state not in discovered:

                discovered.add(next_state)

                parent[next_state] = current

                path_costs[next_state] = (
                    path_costs[current] + road_cost
                )

                # Greedy evaluation: f(n) = h(n)
                priority = heuristic(next_state)

                heapq.heappush(
                    frontier,
                    (
                        priority,
                        next(tie_breaker),
                        next_state
                    )
                )

        max_frontier = max(
            max_frontier,
            len(frontier)
        )

    return {
        "found": False,
        "path": [],
        "state_path": [],
        "path_cost": None,
        "steps": None,
        "generated": generated,
        "expanded": expanded,
        "max_frontier": max_frontier,
        "running_time": perf_counter() - start_time,
        "exploration_order": exploration_order
    }


if __name__ == "__main__":

    problem = DeliveryProblem()
    heuristics = DeliveryHeuristics(problem)

    for name, heuristic in [
        ("H1 - Manhattan MST", heuristics.h1),
        ("H2 - Weighted MST", heuristics.h2)
    ]:

        result = greedy(
            problem,
            heuristic,
            record_trace=True
        )

        print("\n" + "=" * 60)
        print(f"GREEDY BEST-FIRST | {name}")
        print("=" * 60)

        print("Solution found:", result["found"])
        print("Path cost:", result["path_cost"])
        print("Steps:", result["steps"])
        print("Generated:", result["generated"])
        print("Expanded:", result["expanded"])
        print("Max frontier:", result["max_frontier"])

        print(
            f"Running time: "
            f"{result['running_time']:.6f} seconds"
        )

        print(
            "Route:",
            " -> ".join(map(str, result["path"]))
        )
