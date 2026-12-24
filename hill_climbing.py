
import random
from time import perf_counter

from problem import DeliveryProblem
from local_search import LocalSearchProblem


def hill_climbing(
    local,
    seed=42,
    max_iterations=100
):

    rng = random.Random(seed)

    start = perf_counter()

    current = local.random_solution(rng)
    current_cost = local.cost(current)

    history = [current_cost]
    evaluations = 1

    for _ in range(max_iterations):

        best_neighbor = current
        best_neighbor_cost = current_cost

        # Steepest-descent hill climbing
        for neighbor in local.neighbors(current):

            neighbor_cost = local.cost(neighbor)

            evaluations += 1

            if neighbor_cost < best_neighbor_cost:

                best_neighbor = neighbor
                best_neighbor_cost = neighbor_cost

        # Stop at a local minimum.
        if best_neighbor_cost >= current_cost:
            break

        current = best_neighbor
        current_cost = best_neighbor_cost

        history.append(current_cost)

    running_time = perf_counter() - start

    return local.make_result(
        current,
        history,
        evaluations,
        running_time,
        seed
    )


if __name__ == "__main__":

    problem = DeliveryProblem()
    local = LocalSearchProblem(problem)

    result = hill_climbing(local)

    print("=" * 55)
    print("HILL CLIMBING")
    print("=" * 55)

    print("Delivery order:", result["delivery_order"])
    print("Path cost:", result["path_cost"])
    print("Steps:", result["steps"])
    print("Iterations:", result["iterations"])
    print("Evaluations:", result["evaluations"])
    print("Convergence:", result["history"])

    print(
        f"Running time: "
        f"{result['running_time']:.6f} seconds"
    )
