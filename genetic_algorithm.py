
import random
from time import perf_counter

from problem import DeliveryProblem
from local_search import LocalSearchProblem


# ==========================================
# TOURNAMENT SELECTION
# ==========================================

def tournament_selection(
    population,
    scores,
    rng,
    tournament_size
):

    candidates = rng.sample(
        range(len(population)),
        tournament_size
    )

    winner = min(
        candidates,
        key=lambda i: scores[i]
    )

    return population[winner]


# ==========================================
# ORDER CROSSOVER (OX)
# ==========================================

def order_crossover(parent1, parent2, rng):

    size = len(parent1)

    left, right = sorted(
        rng.sample(range(size), 2)
    )

    child = [None] * size

    # Inherit a segment from parent 1.
    child[left:right + 1] = (
        parent1[left:right + 1]
    )

    index = (right + 1) % size

    # Fill remaining genes using parent 2 order.
    for offset in range(size):

        gene = parent2[
            (right + 1 + offset) % size
        ]

        if gene not in child:

            child[index] = gene
            index = (index + 1) % size

    return tuple(child)


# ==========================================
# SWAP MUTATION
# ==========================================

def mutate(chromosome, rng, mutation_rate):

    chromosome = list(chromosome)

    if rng.random() < mutation_rate:

        i, j = rng.sample(
            range(len(chromosome)), 2
        )

        chromosome[i], chromosome[j] = (
            chromosome[j], chromosome[i]
        )

    return tuple(chromosome)


# ==========================================
# GENETIC ALGORITHM
# ==========================================

def genetic_algorithm(
    local,
    seed=42,
    population_size=30,
    generations=100,
    mutation_rate=0.20,
    crossover_rate=0.90,
    tournament_size=3,
    elite_size=2
):

    rng = random.Random(seed)

    start = perf_counter()

    population = [
        local.random_solution(rng)
        for _ in range(population_size)
    ]

    evaluations = 0

    best = None
    best_cost = float("inf")

    history = []
    average_history = []
    worst_history = []

    for generation in range(generations + 1):

        scores = [
            local.cost(chromosome)
            for chromosome in population
        ]

        evaluations += len(population)

        ranked = sorted(
            range(len(population)),
            key=lambda i: scores[i]
        )

        generation_best = ranked[0]

        if scores[generation_best] < best_cost:

            best = population[generation_best]
            best_cost = scores[generation_best]

        history.append(best_cost)

        average_history.append(
            sum(scores) / len(scores)
        )

        worst_history.append(max(scores))

        if generation == generations:
            break

        # Elitism: preserve the best chromosomes.
        new_population = [
            population[i]
            for i in ranked[:elite_size]
        ]

        while len(new_population) < population_size:

            parent1 = tournament_selection(
                population,
                scores,
                rng,
                tournament_size
            )

            parent2 = tournament_selection(
                population,
                scores,
                rng,
                tournament_size
            )

            if rng.random() < crossover_rate:

                child = order_crossover(
                    parent1,
                    parent2,
                    rng
                )

            else:

                child = parent1

            child = mutate(
                child,
                rng,
                mutation_rate
            )

            new_population.append(child)

        population = new_population

    running_time = perf_counter() - start

    result = local.make_result(
        best,
        history,
        evaluations,
        running_time,
        seed
    )

    result["average_history"] = average_history
    result["worst_history"] = worst_history

    return result


if __name__ == "__main__":

    problem = DeliveryProblem()
    local = LocalSearchProblem(problem)

    result = genetic_algorithm(local)

    print("=" * 55)
    print("GENETIC ALGORITHM")
    print("=" * 55)

    print("Delivery order:", result["delivery_order"])
    print("Path cost:", result["path_cost"])
    print("Steps:", result["steps"])
    print("Generations:", result["iterations"])
    print("Evaluations:", result["evaluations"])

    print(
        f"Running time: "
        f"{result['running_time']:.6f} seconds"
    )
