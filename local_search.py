
import heapq
from functools import lru_cache
from time import perf_counter

from problem import DeliveryProblem


class LocalSearchProblem:

    def __init__(self, problem):

        start = perf_counter()

        self.problem = problem
        self.graph = problem.graph
        self.warehouse = problem.warehouse
        self.deliveries = tuple(problem.deliveries)

        self.distances = {}
        self.parents = {}

        important_nodes = (
            self.warehouse,
            *self.deliveries
        )

        # Precompute shortest paths between
        # important delivery locations.
        for node in important_nodes:

            distances, parents = self.dijkstra(node)

            self.distances[node] = distances
            self.parents[node] = parents

        self.preprocessing_time = (
            perf_counter() - start
        )

    # ==========================================
    # DIJKSTRA SHORTEST PATH
    # ==========================================

    def dijkstra(self, source):

        distances = {
            node: float("inf")
            for node in self.graph
        }

        distances[source] = 0

        parents = {source: None}
        frontier = [(0, source)]

        while frontier:

            cost, current = heapq.heappop(frontier)

            if cost != distances[current]:
                continue

            for neighbor, weight in self.graph[current].items():

                new_cost = cost + weight

                if new_cost < distances[neighbor]:

                    distances[neighbor] = new_cost
                    parents[neighbor] = current

                    heapq.heappush(
                        frontier,
                        (new_cost, neighbor)
                    )

        return distances, parents

    # ==========================================
    # OBJECTIVE FUNCTION
    # ==========================================

    @lru_cache(maxsize=None)
    def cost(self, order):

        tour = (
            self.warehouse,
            *order,
            self.warehouse
        )

        return sum(
            self.distances[a][b]
            for a, b in zip(tour, tour[1:])
        )

    # ==========================================
    # SOLUTION GENERATION
    # ==========================================

    def random_solution(self, rng):

        order = list(self.deliveries)
        rng.shuffle(order)

        return tuple(order)

    @staticmethod
    def neighbors(order):

        # Generate all possible pairwise swaps.
        for i in range(len(order)):

            for j in range(i + 1, len(order)):

                candidate = list(order)

                candidate[i], candidate[j] = (
                    candidate[j], candidate[i]
                )

                yield tuple(candidate)

    @staticmethod
    def random_neighbor(order, rng):

        candidate = list(order)

        i, j = rng.sample(
            range(len(candidate)), 2
        )

        candidate[i], candidate[j] = (
            candidate[j], candidate[i]
        )

        return tuple(candidate)

    # ==========================================
    # RECONSTRUCT ACTUAL MOTORCYCLE ROUTE
    # ==========================================

    def shortest_path(self, source, target):

        path = [target]
        current = target

        while current != source:

            current = self.parents[source][current]
            path.append(current)

        path.reverse()

        return path

    def build_route(self, order):

        tour = (
            self.warehouse,
            *order,
            self.warehouse
        )

        full_path = [self.warehouse]

        for a, b in zip(tour, tour[1:]):

            segment = self.shortest_path(a, b)

            full_path.extend(segment[1:])

        return full_path

    def build_state_path(self, path):

        state = self.problem.initial_state
        states = [state]

        for node in path[1:]:

            for next_state, cost in self.problem.successors(state):

                if next_state[0] == node:

                    state = next_state
                    states.append(state)
                    break

            else:
                raise ValueError(
                    f"Invalid transition to node {node}"
                )

        return states

    # ==========================================
    # STANDARD RESULT FORMAT
    # ==========================================

    def make_result(
        self,
        order,
        history,
        evaluations,
        running_time,
        seed
    ):

        path = self.build_route(order)

        states = self.build_state_path(path)

        actual_cost = sum(
            self.graph[a][b]
            for a, b in zip(path, path[1:])
        )

        assert actual_cost == self.cost(order)

        assert self.problem.is_goal(states[-1])

        return {
            "found": True,
            "path": path,
            "state_path": states,
            "path_cost": actual_cost,
            "steps": len(path) - 1,
            "delivery_order": order,
            "history": history,
            "evaluations": evaluations,
            "iterations": len(history) - 1,
            "running_time": running_time,
            "preprocessing_time": self.preprocessing_time,
            "seed": seed
        }


if __name__ == "__main__":

    problem = DeliveryProblem()

    local = LocalSearchProblem(problem)

    order = tuple(problem.deliveries)

    print("Delivery order:", order)
    print("Route cost:", local.cost(order))
    print("Full route:", local.build_route(order))
    print("Neighbors:", len(list(local.neighbors(order))))
    print("Local search environment ready.")
