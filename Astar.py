
import heapq
from itertools import count
from time import perf_counter

from problem import DeliveryProblem
from heuristics import DeliveryHeuristics


def astar(problem, heuristic, record_trace=False):

    start_time = perf_counter()
    start = problem.initial_state

    tie_breaker = count()

    # Frontier entries:
    # (f_cost, tie_breaker, g_cost, state)
    frontier = [
        (
            heuristic(start),
            next(tie_breaker),
            0,
            start
        )
    ]

    best_cost = {start: 0}
    parent = {start: None}

    generated = 0
    expanded = 0
    max_frontier = 1

    exploration_order = []

    while frontier:

        _, _, g_cost, current = heapq.heappop(frontier)

        # Ignore outdated priority queue entries.
        if g_cost != best_cost[current]:
            continue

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
                "path_cost": g_cost,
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

            new_g = g_cost + road_cost

            if new_g < best_cost.get(
                next_state,
                float("inf")
            ):

                best_cost[next_state] = new_g
                parent[next_state] = current

                # A* evaluation: f(n) = g(n) + h(n)
                h_cost = heuristic(next_state)
                f_cost = new_g + h_cost

                heapq.heappush(
                    frontier,
                    (
                        f_cost,
                        next(tie_breaker),
                        new_g,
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

        result = astar(
            problem,
            heuristic,
            record_trace=True
        )

        print("\n" + "=" * 60)
        print(f"A* SEARCH | {name}")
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
