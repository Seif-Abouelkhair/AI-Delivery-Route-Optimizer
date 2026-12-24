import csv
import time

from collections import Counter
from pathlib import Path

from minimax import (
    AdversarialDeliveryProblem,
    MinimaxSearch,
    TRAFFIC_PENALTY
)


# ============================================================
# CONFIGURATION
# ============================================================

DEFAULT_DEPTH = 4

MAX_STEPS = 1000

CYCLE_LIMIT = 3

OPTIMAL_COST = 221

RESULTS_FILE = Path(__file__).with_name(
    "traffic_results.csv"
)


# ============================================================
# TRAFFIC CONTROLLER
# ============================================================

class TrafficController:

    def __init__(
        self,
        depth=DEFAULT_DEPTH,
        pruning=True,
        max_steps=MAX_STEPS
    ):

        if depth < 2 or depth % 2 != 0:

            raise ValueError(
                "Depth must be a positive even number >= 2"
            )

        if max_steps < 1:

            raise ValueError(
                "Maximum steps must be positive"
            )

        self.depth = depth

        self.pruning = pruning

        self.max_steps = max_steps

        self.problem = AdversarialDeliveryProblem()

        self.engine = MinimaxSearch(
            self.problem
        )

        self.reset()


    # ========================================================
    # RESET CONTROLLER
    # ========================================================

    def reset(self):

        self.state = self.problem.initial_state

        self.route = [
            self.state.node
        ]

        self.delivery_order = []

        self.history = []

        self.visits = Counter()

        self.visits[
            (
                self.state.node,
                self.state.delivered_mask
            )
        ] = 1

        self.steps = 0

        self.base_cost = 0

        self.traffic_cost = 0

        self.traffic_hits = 0

        self.traffic_avoided = 0

        self.traffic_actions = 0

        self.total_nodes = 0

        self.total_expanded = 0

        self.total_evaluated = 0

        self.total_pruned = 0

        self.total_search_time = 0.0

        self.cycle_interventions = 0

        self.last_decision = None

        self.finished = False

        self.failed = False

        self.failure_reason = None


    # ========================================================
    # PROPERTIES
    # ========================================================

    @property
    def algorithm(self):

        return (
            "Alpha-Beta"
            if self.pruning
            else "Minimax"
        )


    @property
    def completed_deliveries(self):

        return [

            node

            for node in self.problem.deliveries

            if self.state.delivered_mask
            & self.problem.delivery_bits[node]
        ]


    @property
    def total_cost(self):

        return self.state.total_cost


    @property
    def progress(self):

        return (

            len(self.completed_deliveries)

            / len(self.problem.deliveries)
        )


    # ========================================================
    # COLLECT SEARCH STATISTICS
    # ========================================================

    def record_search(self, result):

        self.total_nodes += (
            result["total_nodes"]
        )

        self.total_expanded += (
            result["nodes_expanded"]
        )

        self.total_evaluated += (
            result["nodes_evaluated"]
        )

        self.total_pruned += (
            result["pruned_branches"]
        )

        self.total_search_time += (
            result["running_time"]
        )


    # ========================================================
    # CYCLE DETECTION
    # ========================================================

    def detect_cycle(self, state):

        key = (
            state.node,
            state.delivered_mask
        )

        return (
            self.visits[key] >= CYCLE_LIMIT
        )


    # ========================================================
    # FALLBACK MOVEMENT
    # ========================================================

    def fallback_action(self, state):

        """
        Select a move that strictly decreases
        the remaining static delivery cost.

        Used only when repeated states indicate
        a possible cycle.
        """

        current_estimate = (
            self.problem.remaining_cost(

                state.node,

                state.delivered_mask
            )
        )

        candidates = []

        for destination in (
            self.problem.max_actions(state)
        ):

            next_state = (
                self.problem.apply_max_action(

                    state,

                    destination
                )
            )

            estimate = (
                self.problem.remaining_cost(

                    next_state.node,

                    next_state.delivered_mask
                )
            )

            # Prefer moves that guarantee
            # progress toward the static goal.

            if estimate < current_estimate:

                move_cost = (

                    next_state.total_cost

                    - state.total_cost
                )

                score = move_cost + estimate

                candidates.append(

                    (
                        score,
                        estimate,
                        destination
                    )
                )

        if not candidates:

            raise RuntimeError(
                "No progress-making fallback move found"
            )

        candidates.sort()

        return candidates[0][2]


    # ========================================================
    # EXECUTE ONE COMPLETE TURN
    # ========================================================

    def step(self):

        if self.finished or self.failed:

            return None

        if self.steps >= self.max_steps:

            self.failed = True

            self.failure_reason = (
                "Maximum mission steps exceeded"
            )

            return None

        if self.problem.is_terminal(self.state):

            self.finished = True

            return None

        previous_state = self.state

        # ----------------------------------------------------
        # MIN PLAYER: TRAFFIC AGENT
        # ----------------------------------------------------

        traffic_result = self.engine.solve(

            state=previous_state,

            depth=self.depth,

            maximizing=False,

            pruning=self.pruning
        )

        self.record_search(
            traffic_result
        )

        congested_edge = (
            traffic_result["action"]
        )

        traffic_state = (
            self.problem.apply_min_action(

                previous_state,

                congested_edge
            )
        )

        if congested_edge is not None:

            self.traffic_actions += 1

        # ----------------------------------------------------
        # MAX PLAYER: DELIVERY AGENT
        # ----------------------------------------------------

        # One ply was already used by MIN.
        # MAX searches the remaining horizon.

        delivery_result = self.engine.solve(

            state=traffic_state,

            depth=self.depth - 1,

            maximizing=True,

            pruning=self.pruning
        )

        self.record_search(
            delivery_result
        )

        destination = (
            delivery_result["action"]
        )

        if destination is None:

            self.failed = True

            self.failure_reason = (
                "Delivery agent has no legal move"
            )

            return None

        # ----------------------------------------------------
        # CYCLE PREVENTION
        # ----------------------------------------------------

        proposed_state = (
            self.problem.apply_max_action(

                traffic_state,

                destination
            )
        )

        fallback_used = False

        if self.detect_cycle(proposed_state):

            destination = self.fallback_action(
                traffic_state
            )

            fallback_used = True

            self.cycle_interventions += 1

        # ----------------------------------------------------
        # EXECUTE MOTORCYCLE MOVE
        # ----------------------------------------------------

        next_state = (
            self.problem.apply_max_action(

                traffic_state,

                destination
            )
        )

        edge = (
            previous_state.node,
            destination
        )

        road_cost = self.problem.graph[
            previous_state.node
        ][destination]

        move_cost = (

            next_state.total_cost

            - previous_state.total_cost
        )

        penalty = (
            move_cost - road_cost
        )

        self.base_cost += road_cost

        self.traffic_cost += penalty

        if penalty > 0:

            self.traffic_hits += 1

        elif congested_edge is not None:

            self.traffic_avoided += 1

        # ----------------------------------------------------
        # UPDATE DELIVERY PROGRESS
        # ----------------------------------------------------

        new_delivery = (

            next_state.delivered_mask

            != previous_state.delivered_mask
        )

        if new_delivery:

            self.delivery_order.append(
                destination
            )

        self.state = next_state

        self.steps += 1

        self.route.append(
            destination
        )

        self.visits[
            (
                next_state.node,
                next_state.delivered_mask
            )
        ] += 1

        # ----------------------------------------------------
        # STORE TURN STATISTICS
        # ----------------------------------------------------

        decision = {

            "step": self.steps,

            "from_node": previous_state.node,

            "to_node": destination,

            "congested_edge": congested_edge,

            "base_cost": road_cost,

            "traffic_penalty": penalty,

            "move_cost": move_cost,

            "total_cost": self.total_cost,

            "delivery_completed": new_delivery,

            "deliveries": len(
                self.completed_deliveries
            ),

            "traffic_utility": (
                traffic_result["utility"]
            ),

            "delivery_utility": (
                delivery_result["utility"]
            ),

            "nodes": (

                traffic_result["total_nodes"]

                + delivery_result["total_nodes"]
            ),

            "pruned_branches": (

                traffic_result["pruned_branches"]

                + delivery_result["pruned_branches"]
            ),

            "search_time": (

                traffic_result["running_time"]

                + delivery_result["running_time"]
            ),

            "fallback_used": fallback_used
        }

        self.history.append(
            decision
        )

        self.last_decision = decision

        # ----------------------------------------------------
        # CHECK MISSION COMPLETION
        # ----------------------------------------------------

        if self.problem.is_terminal(
            self.state
        ):

            self.finished = True

        elif self.steps >= self.max_steps:

            self.failed = True

            self.failure_reason = (
                "Maximum mission steps exceeded"
            )

        return decision


    # ========================================================
    # RUN COMPLETE MISSION
    # ========================================================

    def run(self, verbose=False):

        start = time.perf_counter()

        while not self.finished and not self.failed:

            decision = self.step()

            if decision is None:

                break

            if verbose:

                print(

                    f"Step {decision['step']:03d} | "

                    f"{decision['from_node']:03d} -> "

                    f"{decision['to_node']:03d} | "

                    f"Cost: {decision['total_cost']:<5} | "

                    f"Traffic: "
                    f"+{decision['traffic_penalty']} | "

                    f"Deliveries: "
                    f"{decision['deliveries']}/5"
                )

                if decision["fallback_used"]:

                    print(
                        "  Cycle prevention activated."
                    )

        elapsed = (
            time.perf_counter() - start
        )

        result = self.summary()

        result["mission_time"] = elapsed

        return result


    # ========================================================
    # MISSION SUMMARY
    # ========================================================

    def summary(self):

        gap = 100 * (

            self.total_cost - OPTIMAL_COST

        ) / OPTIMAL_COST

        return {

            "algorithm": self.algorithm,

            "depth": self.depth,

            "finished": self.finished,

            "failed": self.failed,

            "failure_reason": self.failure_reason,

            "route": list(self.route),

            "delivery_order": list(
                self.delivery_order
            ),

            "deliveries": len(
                self.completed_deliveries
            ),

            "steps": self.steps,

            "base_cost": self.base_cost,

            "traffic_cost": self.traffic_cost,

            "total_cost": self.total_cost,

            "traffic_actions": (
                self.traffic_actions
            ),

            "traffic_hits": self.traffic_hits,

            "traffic_avoided": (
                self.traffic_avoided
            ),

            "total_nodes": self.total_nodes,

            "nodes_expanded": (
                self.total_expanded
            ),

            "nodes_evaluated": (
                self.total_evaluated
            ),

            "pruned_branches": (
                self.total_pruned
            ),

            "search_time": (
                self.total_search_time
            ),

            "average_decision_time": (

                self.total_search_time
                / self.steps

                if self.steps else 0
            ),

            "cycle_interventions": (
                self.cycle_interventions
            ),

            "static_reference_gap": (
                gap if self.finished else None
            )
        }


# ============================================================
# VALIDATE COMPLETE MISSION
# ============================================================

def validate_mission(controller, result):

    assert result["finished"], (

        result["failure_reason"]

        or "Mission did not finish"
    )

    assert not result["failed"]

    route = result["route"]

    problem = controller.problem

    assert route[0] == problem.warehouse

    assert route[-1] == problem.warehouse

    assert set(problem.deliveries).issubset(
        route
    )

    assert result["steps"] == len(route) - 1

    actual_base_cost = 0

    for a, b in zip(route, route[1:]):

        assert b in problem.graph[a]

        actual_base_cost += (
            problem.graph[a][b]
        )

    assert (

        actual_base_cost

        == result["base_cost"]
    )

    assert (

        result["traffic_cost"]

        == result["traffic_hits"]
        * TRAFFIC_PENALTY
    )

    assert (

        result["total_cost"]

        == result["base_cost"]
        + result["traffic_cost"]
    )

    assert (

        result["traffic_actions"]

        == result["traffic_hits"]
        + result["traffic_avoided"]
    )

    assert result["total_cost"] >= OPTIMAL_COST

    assert len(

        set(result["delivery_order"])

    ) == len(problem.deliveries)

    return True


# ============================================================
# PRINT RESULTS
# ============================================================

def print_results(result):

    print("\n" + "=" * 70)

    print(
        result["algorithm"],
        "| Depth:",
        result["depth"]
    )

    print("=" * 70)

    fields = [

        ("Mission completed", "finished"),

        ("Deliveries", "deliveries"),

        ("Steps", "steps"),

        ("Base road cost", "base_cost"),

        ("Traffic penalties", "traffic_cost"),

        ("Total mission cost", "total_cost"),

        ("Traffic actions", "traffic_actions"),

        ("Congested roads used", "traffic_hits"),

        ("Congested roads avoided", "traffic_avoided"),

        ("Total searched nodes", "total_nodes"),

        ("Pruned branches", "pruned_branches"),

        ("Cycle interventions", "cycle_interventions")
    ]

    for label, key in fields:

        print(
            f"{label:<30}: {result[key]}"
        )

    print(

        f"{'Search time':<30}: "

        f"{result['search_time'] * 1000:.3f} ms"
    )

    print(

        f"{'Average turn time':<30}: "

        f"{result['average_decision_time'] * 1000:.3f} ms"
    )

    print(

        f"{'Delivery order':<30}: "

        f"{result['delivery_order']}"
    )

    if result["static_reference_gap"] is not None:

        print(

            f"{'Static reference gap':<30}: "

            f"{result['static_reference_gap']:.2f}%"
        )


# ============================================================
# SAVE BENCHMARK RESULTS
# ============================================================

def save_results(results):

    rows = []

    for result in results:

        row = {

            key: value

            for key, value in result.items()

            if key not in (

                "route",

                "delivery_order"
            )
        }

        row["delivery_order"] = " -> ".join(

            map(
                str,
                result["delivery_order"]
            )
        )

        rows.append(row)

    with open(

        RESULTS_FILE,

        "w",

        newline="",

        encoding="utf-8"

    ) as file:

        writer = csv.DictWriter(

            file,

            fieldnames=list(rows[0].keys())
        )

        writer.writeheader()

        writer.writerows(rows)

    print(
        "\nResults saved to:",
        RESULTS_FILE.name
    )


# ============================================================
# AUTOMATIC TESTING
# ============================================================

if __name__ == "__main__":

    all_results = []

    print("\n" + "=" * 75)

    print("ADVERSARIAL TRAFFIC MISSION BENCHMARK")

    print("=" * 75)

    for depth in (2, 4, 6):

        # ----------------------------------------------------
        # STANDARD MINIMAX
        # ----------------------------------------------------

        normal_controller = TrafficController(

            depth=depth,

            pruning=False
        )

        normal = normal_controller.run()

        validate_mission(

            normal_controller,

            normal
        )

        print_results(normal)

        # ----------------------------------------------------
        # ALPHA-BETA PRUNING
        # ----------------------------------------------------

        optimized_controller = TrafficController(

            depth=depth,

            pruning=True
        )

        optimized = optimized_controller.run()

        validate_mission(

            optimized_controller,

            optimized
        )

        print_results(optimized)

        # ----------------------------------------------------
        # VERIFY IDENTICAL BEHAVIOR
        # ----------------------------------------------------

        assert (

            normal["route"]

            == optimized["route"]
        )

        assert (

            normal["total_cost"]

            == optimized["total_cost"]
        )

        assert (

            normal["steps"]

            == optimized["steps"]
        )

        assert (

            normal["delivery_order"]

            == optimized["delivery_order"]
        )

        assert (

            optimized["total_nodes"]

            <= normal["total_nodes"]
        )

        for first, second in zip(

            normal_controller.history,

            optimized_controller.history
        ):

            assert (

                first["congested_edge"]

                == second["congested_edge"]
            )

            assert (

                first["delivery_utility"]

                == second["delivery_utility"]
            )

            assert (

                first["traffic_utility"]

                == second["traffic_utility"]
            )

        reduction = 100 * (

            1

            - optimized["total_nodes"]

            / normal["total_nodes"]
        )

        speedup = (

            normal["search_time"]

            / optimized["search_time"]

            if optimized["search_time"] > 0

            else float("inf")
        )

        print("\n" + "-" * 70)

        print(
            f"DEPTH {depth} COMPARISON"
        )

        print("-" * 70)

        print(
            "PASS: Both missions completed"
        )

        print(
            "PASS: Identical motorcycle routes"
        )

        print(
            "PASS: Identical traffic decisions"
        )

        print(
            "PASS: Identical mission costs"
        )

        print(
            "PASS: Identical utilities"
        )

        print(

            f"Node reduction: "

            f"{reduction:.2f}%"
        )

        print(

            f"Execution speedup: "

            f"{speedup:.2f}x"
        )

        all_results.extend(

            [
                normal,
                optimized
            ]
        )

    save_results(all_results)

    print("\n" + "=" * 75)

    print(
        "ALL ADVERSARIAL TRAFFIC MISSION TESTS PASSED"
    )

    print("=" * 75)
