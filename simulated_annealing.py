
import random
import math
from time import perf_counter

from problem import DeliveryProblem
from local_search import LocalSearchProblem


def simulated_annealing(
    local,
    seed=42,
    initial_temperature=100.0,
    cooling_rate=0.97,
    minimum_temperature=0.01,
    max_iterations=1000
):

    rng = random.Random(seed)

    start = perf_counter()

    current = local.random_solution(rng)
    current_cost = local.cost(current)

    best = current
    best_cost = current_cost

    temperature = initial_temperature

    history = [best_cost]
    current_history = [current_cost]
    temperature_history = [temperature]

    evaluations = 1
    accepted_worse = 0

    for _ in range(max_iterations):

        if temperature < minimum_temperature:
            break

        neighbor = local.random_neighbor(
            current, rng
        )

        neighbor_cost = local.cost(neighbor)

        evaluations += 1

        delta = neighbor_cost - current_cost

        if delta <= 0:

            accept = True

        else:

            probability = math.exp(
                -delta / temperature
            )

            accept = rng.random() < probability

        if accept:

            if delta > 0:
                accepted_worse += 1

            current = neighbor
            current_cost = neighbor_cost

        if current_cost < best_cost:

            best = current
            best_cost = current_cost

        # Geometric cooling schedule
        temperature *= cooling_rate

        history.append(best_cost)
        current_history.append(current_cost)
        temperature_history.append(temperature)

    running_time = perf_counter() - start

    result = local.make_result(
        best,
        history,
        evaluations,
        running_time,
        seed
    )

    result["current_history"] = current_history

    result["temperature_history"] = (
        temperature_history
    )

    result["accepted_worse"] = accepted_worse

    return result


if __name__ == "__main__":

    problem = DeliveryProblem()
    local = LocalSearchProblem(problem)

    result = simulated_annealing(local)

    print("=" * 55)
    print("SIMULATED ANNEALING")
    print("=" * 55)

    print("Delivery order:", result["delivery_order"])
    print("Path cost:", result["path_cost"])
    print("Steps:", result["steps"])
    print("Iterations:", result["iterations"])
    print("Evaluations:", result["evaluations"])
    print("Accepted worse moves:", result["accepted_worse"])

    print(
        f"Running time: "
        f"{result['running_time']:.6f} seconds"
    )
