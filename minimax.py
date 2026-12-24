import math
import heapq
import time

from dataclasses import dataclass
from functools import lru_cache

from problem import DeliveryProblem


# ============================================================
# CONFIGURATION
# ============================================================

TRAFFIC_PENALTY = 10

DEFAULT_DEPTH = 4


# ============================================================
# ADVERSARIAL GAME STATE
# ============================================================

@dataclass(frozen=True)
class TrafficState:

    node: int

    delivered_mask: int

    total_cost: int = 0

    congested_edge: tuple | None = None


# ============================================================
# ADVERSARIAL DELIVERY PROBLEM
# ============================================================

class AdversarialDeliveryProblem:

    def __init__(self, problem=None):

        self.problem = (
            problem
            if problem is not None
            else DeliveryProblem()
        )

        self.graph = self.problem.graph

        self.warehouse = self.problem.warehouse

        self.deliveries = tuple(
            self.problem.deliveries
        )

        self.delivery_bits = {

            node: 1 << i

            for i, node in enumerate(
                self.deliveries
            )
        }

        self.full_mask = (
            (1 << len(self.deliveries)) - 1
        )

        self.initial_state = TrafficState(

            node=self.warehouse,

            delivered_mask=0,

            total_cost=0,

            congested_edge=None
        )

        # Precompute shortest path distances
        # between all nodes and important destinations.

        self.distances = {}

        important_nodes = (

            self.warehouse,

            *self.deliveries
        )

        for node in important_nodes:

            self.distances[node] = (
                self.dijkstra(node)
            )


    # ========================================================
    # CUSTOM DIJKSTRA
    # ========================================================

    def dijkstra(self, source):

        distances = {
            source: 0
        }

        frontier = [
            (0, source)
        ]

        while frontier:

            cost, node = heapq.heappop(
                frontier
            )

            if cost != distances[node]:
                continue

            for neighbor, weight in (
                self.graph[node].items()
            ):

                new_cost = cost + weight

                if new_cost < distances.get(
                    neighbor,
                    math.inf
                ):

                    distances[neighbor] = new_cost

                    heapq.heappush(

                        frontier,

                        (new_cost, neighbor)
                    )

        return distances


    # ========================================================
    # TERMINAL STATE
    # ========================================================

    def is_terminal(self, state):

        return (

            state.node == self.warehouse

            and state.delivered_mask
            == self.full_mask
        )


    # ========================================================
    # REMAINING DELIVERY COST
    # ========================================================

    @lru_cache(maxsize=None)
    def remaining_cost(self, node, mask):

        """
        Minimum remaining travel cost without traffic.

        Uses precomputed shortest-path distances
        and recursively considers delivery orders.

        This is the evaluation heuristic used
        at the Minimax search horizon.
        """

        if mask == self.full_mask:

            return self.distances[
                self.warehouse
            ].get(node, math.inf)

        best = math.inf

        for destination in self.deliveries:

            bit = self.delivery_bits[
                destination
            ]

            if mask & bit:
                continue

            distance = self.distances[
                destination
            ].get(node, math.inf)

            future = self.remaining_cost(

                destination,

                mask | bit
            )

            best = min(

                best,

                distance + future
            )

        return best


    # ========================================================
    # EVALUATION FUNCTION
    # ========================================================

    def evaluate(self, state):

        """
        Higher utility is better for MAX.

        Utility = negative estimated total mission cost.
        """

        if self.is_terminal(state):

            return -state.total_cost

        estimate = self.remaining_cost(

            state.node,

            state.delivered_mask
        )

        return -(

            state.total_cost + estimate
        )


    # ========================================================
    # MAX ACTIONS: MOTORCYCLE MOVEMENT
    # ========================================================

    def max_actions(self, state):

        return sorted(
            self.graph[state.node]
        )


    def apply_max_action(self, state, destination):

        if destination not in self.graph[state.node]:

            raise ValueError(
                "Illegal motorcycle movement"
            )

        edge = (
            state.node,
            destination
        )

        cost = self.graph[
            state.node
        ][destination]

        if edge == state.congested_edge:

            cost += TRAFFIC_PENALTY

        new_mask = (

            state.delivered_mask

            | self.delivery_bits.get(
                destination,
                0
            )
        )

        return TrafficState(

            node=destination,

            delivered_mask=new_mask,

            total_cost=state.total_cost + cost,

            # Congestion expires after one move.
            congested_edge=None
        )


    # ========================================================
    # MIN ACTIONS: ADVERSARIAL TRAFFIC
    # ========================================================

    def min_actions(self, state):

        actions = [None]

        for neighbor in sorted(
            self.graph[state.node]
        ):

            actions.append(

                (state.node, neighbor)
            )

        return actions


    def apply_min_action(self, state, edge):

        if edge not in self.min_actions(state):

            raise ValueError(
                "Illegal traffic action"
            )

        return TrafficState(

            node=state.node,

            delivered_mask=state.delivered_mask,

            total_cost=state.total_cost,

            congested_edge=edge
        )


# ============================================================
# MINIMAX SEARCH ENGINE
# ============================================================

class MinimaxSearch:

    def __init__(self, problem):

        self.problem = problem

        self.nodes_expanded = 0

        self.nodes_evaluated = 0

        self.pruned_branches = 0


    # ========================================================
    # RECURSIVE MINIMAX
    # ========================================================

    def search(

        self,

        state,

        depth,

        maximizing,

        alpha=-math.inf,

        beta=math.inf,

        pruning=True
    ):

        # Terminal state or search depth reached.

        if (

            depth == 0

            or self.problem.is_terminal(state)
        ):

            self.nodes_evaluated += 1

            return (

                self.problem.evaluate(state),

                None
            )

        self.nodes_expanded += 1

        # ====================================================
        # MAX PLAYER
        # ====================================================

        if maximizing:

            best_value = -math.inf

            best_action = None

            actions = self.problem.max_actions(
                state
            )

            if not actions:

                self.nodes_evaluated += 1

                return (
                    self.problem.evaluate(state),
                    None
                )

            for i, action in enumerate(actions):

                next_state = (

                    self.problem.apply_max_action(

                        state,

                        action
                    )
                )

                value, _ = self.search(

                    next_state,

                    depth - 1,

                    False,

                    alpha,

                    beta,

                    pruning
                )

                if value > best_value:

                    best_value = value

                    best_action = action

                if pruning:

                    alpha = max(

                        alpha,

                        best_value
                    )

                    if beta <= alpha:

                        self.pruned_branches += (

                            len(actions) - i - 1
                        )

                        break

            return best_value, best_action

        # ====================================================
        # MIN PLAYER
        # ====================================================

        else:

            best_value = math.inf

            best_action = None

            actions = self.problem.min_actions(
                state
            )

            for i, action in enumerate(actions):

                next_state = (

                    self.problem.apply_min_action(

                        state,

                        action
                    )
                )

                value, _ = self.search(

                    next_state,

                    depth - 1,

                    True,

                    alpha,

                    beta,

                    pruning
                )

                if value < best_value:

                    best_value = value

                    best_action = action

                if pruning:

                    beta = min(

                        beta,

                        best_value
                    )

                    if beta <= alpha:

                        self.pruned_branches += (

                            len(actions) - i - 1
                        )

                        break

            return best_value, best_action


    # ========================================================
    # PUBLIC SOLVE FUNCTION
    # ========================================================

    def solve(

        self,

        state,

        depth=DEFAULT_DEPTH,

        maximizing=True,

        pruning=True
    ):

        if depth < 1:

            raise ValueError(
                "Search depth must be at least 1"
            )

        self.nodes_expanded = 0

        self.nodes_evaluated = 0

        self.pruned_branches = 0

        start = time.perf_counter()

        value, action = self.search(

            state=state,

            depth=depth,

            maximizing=maximizing,

            alpha=-math.inf,

            beta=math.inf,

            pruning=pruning
        )

        elapsed = time.perf_counter() - start

        return {

            "algorithm": (

                "Alpha-Beta"

                if pruning

                else "Minimax"
            ),

            "action": action,

            "utility": value,

            "depth": depth,

            "nodes_expanded": (
                self.nodes_expanded
            ),

            "nodes_evaluated": (
                self.nodes_evaluated
            ),

            "pruned_branches": (
                self.pruned_branches
            ),

            "total_nodes": (

                self.nodes_expanded

                + self.nodes_evaluated
            ),

            "running_time": elapsed
        }


# ============================================================
# AUTOMATIC TESTING
# ============================================================

if __name__ == "__main__":

    problem = AdversarialDeliveryProblem()

    engine = MinimaxSearch(problem)

    state = problem.initial_state

    print("\n" + "=" * 75)

    print("ADVERSARIAL DELIVERY PROBLEM")

    print("=" * 75)

    print("Warehouse:", problem.warehouse)

    print("Deliveries:", problem.deliveries)

    print("Traffic penalty:", TRAFFIC_PENALTY)

    print(
        "Initial estimated cost:",
        problem.remaining_cost(
            state.node,
            state.delivered_mask
        )
    )

    # Verify the initial static optimum.

    assert problem.remaining_cost(

        state.node,

        state.delivered_mask

    ) == 221

    # ========================================================
    # TEST TRAFFIC PENALTY
    # ========================================================

    destination = problem.max_actions(
        state
    )[0]

    congested = problem.apply_min_action(

        state,

        (state.node, destination)
    )

    normal_move = problem.apply_max_action(

        state,

        destination
    )

    traffic_move = problem.apply_max_action(

        congested,

        destination
    )

    assert (

        traffic_move.total_cost

        - normal_move.total_cost

        == TRAFFIC_PENALTY
    )

    assert traffic_move.congested_edge is None

    print("\nPASS: Traffic penalty")

    print("PASS: Congestion expiration")

    # ========================================================
    # TEST DELIVERY MASK
    # ========================================================

    delivery = problem.deliveries[0]

    previous = next(
        iter(problem.graph[delivery])
    )

    delivery_state = TrafficState(

        node=previous,

        delivered_mask=0
    )

    delivered = problem.apply_max_action(

        delivery_state,

        delivery
    )

    assert (

        delivered.delivered_mask

        & problem.delivery_bits[delivery]
    )

    print("PASS: Delivery mask")

    # ========================================================
    # TEST TERMINAL STATE
    # ========================================================

    terminal = TrafficState(

        node=problem.warehouse,

        delivered_mask=problem.full_mask,

        total_cost=250
    )

    assert problem.is_terminal(terminal)

    assert problem.evaluate(terminal) == -250

    print("PASS: Terminal evaluation")

    # ========================================================
    # COMPARE MINIMAX AND ALPHA-BETA
    # ========================================================

    print("\n" + "=" * 75)

    print("MINIMAX VS ALPHA-BETA")

    print("=" * 75)

    for depth in (2, 4, 6, 8):

        # Warm the evaluation cache so both
        # timed searches use cached estimates.

        engine.solve(

            state,

            depth=depth,

            pruning=False
        )

        normal = engine.solve(

            state,

            depth=depth,

            pruning=False
        )

        optimized = engine.solve(

            state,

            depth=depth,

            pruning=True
        )

        assert (

            normal["utility"]

            == optimized["utility"]
        )

        assert (

            normal["action"]

            == optimized["action"]
        )

        assert (

            optimized["total_nodes"]

            <= normal["total_nodes"]
        )

        reduction = 100 * (

            1 - optimized["total_nodes"]

            / normal["total_nodes"]
        )

        print(f"\nSEARCH DEPTH: {depth}")

        print("-" * 65)

        print(
            f"Best action: "
            f"{normal['action']}"
        )

        print(
            f"Utility: "
            f"{normal['utility']}"
        )

        print(
            f"Minimax nodes: "
            f"{normal['total_nodes']}"
        )

        print(
            f"Alpha-Beta nodes: "
            f"{optimized['total_nodes']}"
        )

        print(
            f"Pruned branches: "
            f"{optimized['pruned_branches']}"
        )

        print(
            f"Node reduction: "
            f"{reduction:.2f}%"
        )

        print(
            f"Minimax time: "
            f"{normal['running_time'] * 1000:.3f} ms"
        )

        print(
            f"Alpha-Beta time: "
            f"{optimized['running_time'] * 1000:.3f} ms"
        )

        print(
            "PASS: Identical decision and utility"
        )

    print("\n" + "=" * 75)

    print("ALL MINIMAX AND ALPHA-BETA TESTS PASSED")

    print("=" * 75)
