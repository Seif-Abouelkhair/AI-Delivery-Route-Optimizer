
import heapq
from functools import lru_cache

from city import COLS
from problem import DeliveryProblem


class DeliveryHeuristics:
    """
    Two admissible and consistent heuristics for
    the AI Delivery Route Optimizer.

    H1: Manhattan distance + MST
    H2: Weighted shortest-path distance + MST
    """

    def __init__(self, problem):
        self.problem = problem
        self.graph = problem.graph
        self.warehouse = problem.warehouse
        self.deliveries = problem.deliveries

        # Precompute shortest distances from each
        # important location to all intersections.
        important_nodes = (
            self.warehouse,
            *self.deliveries
        )

        self.shortest_distances = {
            node: self.dijkstra(node)
            for node in important_nodes
        }

    # ==========================================
    # DISTANCE FUNCTIONS
    # ==========================================

    @staticmethod
    def manhattan(a, b):
        row_a, col_a = divmod(a, COLS)
        row_b, col_b = divmod(b, COLS)

        return (
            abs(row_a - row_b)
            + abs(col_a - col_b)
        )

    def dijkstra(self, source):
        """
        Compute shortest weighted distances
        from source to every intersection.
        """

        distances = {
            node: float("inf")
            for node in self.graph
        }

        distances[source] = 0
        frontier = [(0, source)]

        while frontier:
            cost, current = heapq.heappop(frontier)

            if cost > distances[current]:
                continue

            for neighbor, weight in self.graph[current].items():
                new_cost = cost + weight

                if new_cost < distances[neighbor]:
                    distances[neighbor] = new_cost

                    heapq.heappush(
                        frontier,
                        (new_cost, neighbor)
                    )

        return distances

    def weighted_distance(self, a, b):
        # The original city graph is undirected.
        if a in self.shortest_distances:
            return self.shortest_distances[a][b]

        if b in self.shortest_distances:
            return self.shortest_distances[b][a]

        return self.dijkstra(a)[b]

    # ==========================================
    # REMAINING DELIVERIES
    # ==========================================

    def remaining_deliveries(self, mask):
        return tuple(
            node
            for i, node in enumerate(self.deliveries)
            if not (mask & (1 << i))
        )

    # ==========================================
    # MINIMUM SPANNING TREE - PRIM'S ALGORITHM
    # ==========================================

    @staticmethod
    def mst_cost(nodes, distance_function):
        """
        Calculate MST cost using Prim's algorithm.
        """

        nodes = set(nodes)

        if len(nodes) <= 1:
            return 0

        start = min(nodes)

        visited = {start}
        unvisited = nodes - visited

        total_cost = 0

        while unvisited:
            best_cost = float("inf")
            best_node = None

            for u in visited:
                for v in unvisited:
                    cost = distance_function(u, v)

                    if cost < best_cost:
                        best_cost = cost
                        best_node = v

            if best_node is None:
                return float("inf")

            total_cost += best_cost
            visited.add(best_node)
            unvisited.remove(best_node)

        return total_cost

    # ==========================================
    # CACHED MST CALCULATIONS
    # ==========================================

    @lru_cache(maxsize=None)
    def manhattan_mst(self, mask):
        remaining = self.remaining_deliveries(mask)

        nodes = (*remaining, self.warehouse)

        return self.mst_cost(
            nodes,
            self.manhattan
        )

    @lru_cache(maxsize=None)
    def weighted_mst(self, mask):
        remaining = self.remaining_deliveries(mask)

        nodes = (*remaining, self.warehouse)

        return self.mst_cost(
            nodes,
            self.weighted_distance
        )

    # ==========================================
    # HEURISTIC 1
    # ==========================================

    def h1(self, state):
        position, mask = state

        remaining = self.remaining_deliveries(mask)

        if not remaining:
            return self.manhattan(
                position,
                self.warehouse
            )

        nearest_delivery = min(
            self.manhattan(position, node)
            for node in remaining
        )

        return (
            nearest_delivery
            + self.manhattan_mst(mask)
        )

    # ==========================================
    # HEURISTIC 2
    # ==========================================

    def h2(self, state):
        position, mask = state

        remaining = self.remaining_deliveries(mask)

        if not remaining:
            return self.weighted_distance(
                position,
                self.warehouse
            )

        nearest_delivery = min(
            self.weighted_distance(position, node)
            for node in remaining
        )

        return (
            nearest_delivery
            + self.weighted_mst(mask)
        )


# ==========================================
# BASIC TESTING
# ==========================================

if __name__ == "__main__":
    problem = DeliveryProblem()
    heuristics = DeliveryHeuristics(problem)

    initial = problem.initial_state

    goal = (
        problem.warehouse,
        problem.all_delivered
    )

    print("=" * 55)
    print("AI DELIVERY ROUTE OPTIMIZER")
    print("PHASE II - HEURISTIC TEST")
    print("=" * 55)

    print(f"Initial state: {initial}")
    print(f"Goal state:    {goal}")

    print("\nINITIAL HEURISTIC VALUES")
    print(f"H1 (Manhattan MST): {heuristics.h1(initial)}")
    print(f"H2 (Weighted MST):  {heuristics.h2(initial)}")

    print("\nGOAL HEURISTIC VALUES")
    print(f"H1: {heuristics.h1(goal)}")
    print(f"H2: {heuristics.h2(goal)}")

    assert heuristics.h1(goal) == 0
    assert heuristics.h2(goal) == 0

    print("\nGoal-state tests passed.")
