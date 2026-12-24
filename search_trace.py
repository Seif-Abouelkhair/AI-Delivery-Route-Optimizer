from dataclasses import dataclass
from collections import Counter
from time import perf_counter

from problem import DeliveryProblem

from benchmark import (
    ALGORITHMS,
    LOCAL_ALGORITHMS,
    run_algorithm,
    validate_route
)


# ============================================================
# CONFIGURATION
# ============================================================

DEFAULT_SEED = 42

MAX_PLAYBACK_EVENTS = 6000


# ============================================================
# SEARCH EVENT
# ============================================================

@dataclass(frozen=True)
class SearchEvent:

    node: int

    delivery_mask: int

    expanded: int

    generated: int

    @property
    def state(self):

        return (
            self.node,
            self.delivery_mask
        )

    @property
    def delivered_count(self):

        return self.delivery_mask.bit_count()


# ============================================================
# INSTRUMENTED DELIVERY PROBLEM
# ============================================================

class TracedDeliveryProblem(DeliveryProblem):

    def __init__(
        self,
        graph=None,
        warehouse=None,
        deliveries=None
    ):

        kwargs = {}

        if graph is not None:
            kwargs["graph"] = graph

        if warehouse is not None:
            kwargs["warehouse"] = warehouse

        if deliveries is not None:
            kwargs["deliveries"] = deliveries

        super().__init__(**kwargs)

        self.recording = True

        self.events = []

        self.generated_count = 0

        self.expanded_count = 0

        self.state_visits = Counter()

        self.node_visits = Counter()


    # ========================================================
    # RESET TRACE
    # ========================================================

    def clear_trace(self):

        self.events.clear()

        self.generated_count = 0

        self.expanded_count = 0

        self.state_visits.clear()

        self.node_visits.clear()


    # ========================================================
    # RECORD SUCCESSOR GENERATION
    # ========================================================

    def successors(self, state):

        # Call the ORIGINAL transition function.
        # Do not change successor ordering.

        neighbors = list(
            super().successors(state)
        )

        if self.recording:

            node, mask = state

            self.expanded_count += 1

            self.generated_count += len(neighbors)

            self.state_visits[state] += 1

            self.node_visits[node] += 1

            event = SearchEvent(

                node=node,

                delivery_mask=mask,

                expanded=self.expanded_count,

                generated=self.generated_count
            )

            self.events.append(event)

        yield from neighbors


    # ========================================================
    # EXCLUDE PREPROCESSING FROM TRACE
    # ========================================================

    def reachable_states(self):

        # IDS calls reachable_states() to determine
        # its maximum possible search depth.
        #
        # That preprocessing traversal is not part
        # of the actual IDS expansion statistics.

        previous_recording = self.recording

        self.recording = False

        try:

            return super().reachable_states()

        finally:

            self.recording = previous_recording


# ============================================================
# SEARCH TRACE ENGINE
# ============================================================

class SearchTraceEngine:

    def __init__(
        self,
        problem=None,
        seed=DEFAULT_SEED
    ):

        self.problem = (
            problem
            if problem is not None
            else DeliveryProblem()
        )

        self.seed = seed


    # ========================================================
    # CREATE INSTRUMENTED PROBLEM
    # ========================================================

    def create_traced_problem(self):

        return TracedDeliveryProblem(

            graph=self.problem.graph,

            warehouse=self.problem.warehouse,

            deliveries=self.problem.deliveries
        )


    # ========================================================
    # SAMPLE EVENTS FOR GRAPHICAL PLAYBACK
    # ========================================================

    @staticmethod
    def sample_events(
        events,
        max_events=MAX_PLAYBACK_EVENTS
    ):

        if max_events < 2:

            raise ValueError(
                "max_events must be at least 2"
            )

        total = len(events)

        if total <= max_events:

            return list(events)

        # Preserve the first and last events.
        # Sample intermediate events uniformly.

        indices = [

            i * (total - 1) // (max_events - 1)

            for i in range(max_events)
        ]

        return [

            events[index]

            for index in indices
        ]


    # ========================================================
    # BUILD SEARCH TRACE
    # ========================================================

    def trace_graph_search(self, algorithm):

        traced_problem = (
            self.create_traced_problem()
        )

        start_time = perf_counter()

        result = run_algorithm(

            algorithm,

            traced_problem,

            seed=self.seed
        )

        trace_time = (
            perf_counter() - start_time
        )

        validate_route(
            traced_problem,
            result
        )

        events = traced_problem.events

        # Verify that the trace agrees with
        # the algorithm's own counters.

        assert (
            traced_problem.expanded_count
            == result["expanded"]
        ), "Expanded-state count mismatch"

        assert (
            traced_problem.generated_count
            == result["generated"]
        ), "Generated-state count mismatch"

        playback_events = self.sample_events(
            events
        )

        return {

            "algorithm": algorithm,

            "type": "graph_search",

            "found": result["found"],

            "result": result,

            "route": list(result["path"]),

            "state_path": list(
                result["state_path"]
            ),

            "cost": result["path_cost"],

            "steps": result["steps"],

            "events": events,

            "playback_events": playback_events,

            "total_events": len(events),

            "playback_count": len(
                playback_events
            ),

            "generated": result["generated"],

            "expanded": result["expanded"],

            "max_frontier": result["max_frontier"],

            "depth_limit": result.get(
                "depth_limit"
            ),

            "iterations": result.get(
                "iterations"
            ),

            "unique_states": len(
                traced_problem.state_visits
            ),

            "unique_nodes": len(
                traced_problem.node_visits
            ),

            "state_visits": dict(
                traced_problem.state_visits
            ),

            "node_visits": dict(
                traced_problem.node_visits
            ),

            "trace_time": trace_time,

            "seed": self.seed
        }


    # ========================================================
    # BUILD LOCAL SEARCH TRACE
    # ========================================================

    def trace_local_search(self, algorithm):

        start_time = perf_counter()

        result = run_algorithm(

            algorithm,

            self.problem,

            seed=self.seed
        )

        trace_time = (
            perf_counter() - start_time
        )

        validate_route(
            self.problem,
            result
        )

        history = list(
            result["history"]
        )

        if not history:

            raise ValueError(
                "Local search history is empty"
            )

        # Record the best solution found so far.
        # Works even when current solution quality
        # temporarily becomes worse.

        best_history = []

        best_cost = float("inf")

        for cost in history:

            best_cost = min(
                best_cost,
                cost
            )

            best_history.append(
                best_cost
            )

        return {

            "algorithm": algorithm,

            "type": "local_search",

            "found": result["found"],

            "result": result,

            "route": list(
                result["path"]
            ),

            "state_path": list(
                result["state_path"]
            ),

            "cost": result["path_cost"],

            "steps": result["steps"],

            "history": history,

            "best_history": best_history,

            "current_history": list(
                result.get(
                    "current_history",
                    []
                )
            ),

            "temperature_history": list(
                result.get(
                    "temperature_history",
                    []
                )
            ),

            "average_history": list(
                result.get(
                    "average_history",
                    []
                )
            ),

            "worst_history": list(
                result.get(
                    "worst_history",
                    []
                )
            ),

            "initial_cost": history[0],

            "best_cost": min(history),

            "iterations": result["iterations"],

            "evaluations": result["evaluations"],

            "delivery_order": list(
                result["delivery_order"]
            ),

            "trace_time": trace_time,

            "seed": self.seed
        }


    # ========================================================
    # PUBLIC TRACE METHOD
    # ========================================================

    def run(self, algorithm):

        if algorithm not in ALGORITHMS:

            raise ValueError(
                f"Unknown algorithm: {algorithm}"
            )

        if algorithm in LOCAL_ALGORITHMS:

            return self.trace_local_search(
                algorithm
            )

        return self.trace_graph_search(
            algorithm
        )


    # ========================================================
    # PRINT TRACE SUMMARY
    # ========================================================

    @staticmethod
    def print_summary(trace):

        print("\n" + "=" * 65)

        print(
            "SEARCH TRACE:",
            trace["algorithm"]
        )

        print("=" * 65)

        print(
            f"{'Type':<25}: "
            f"{trace['type']}"
        )

        print(
            f"{'Solution found':<25}: "
            f"{trace['found']}"
        )

        print(
            f"{'Solution cost':<25}: "
            f"{trace['cost']}"
        )

        print(
            f"{'Movement steps':<25}: "
            f"{trace['steps']}"
        )

        if trace["type"] == "graph_search":

            fields = [

                ("Expanded states", "expanded"),

                ("Generated states", "generated"),

                ("Maximum frontier", "max_frontier"),

                ("Unique states", "unique_states"),

                ("Unique intersections", "unique_nodes"),

                ("Recorded events", "total_events"),

                ("Playback events", "playback_count")
            ]

            for label, key in fields:

                print(
                    f"{label:<25}: "
                    f"{trace[key]:,}"
                )

            if trace["depth_limit"] is not None:

                print(
                    f"{'Final depth limit':<25}: "
                    f"{trace['depth_limit']}"
                )

        else:

            fields = [

                ("Initial cost", "initial_cost"),

                ("Best cost", "best_cost"),

                ("Iterations", "iterations"),

                ("Evaluations", "evaluations")
            ]

            for label, key in fields:

                print(
                    f"{label:<25}: "
                    f"{trace[key]}"
                )

            initial = trace["initial_cost"]

            best = trace["best_cost"]

            improvement = (

                (initial - best) / initial * 100

                if initial > 0

                else 0.0
            )

            print(
                f"{'Improvement':<25}: "
                f"{improvement:.2f}%"
            )

        print(
            f"{'Trace execution time':<25}: "
            f"{trace['trace_time'] * 1000:.3f} ms"
        )

        print("=" * 65)


# ============================================================
# TRACE VALIDATION
# ============================================================

def validate_graph_trace(trace):

    events = trace["events"]

    assert len(events) == trace["expanded"]

    assert sum(
        trace["node_visits"].values()
    ) == trace["expanded"]

    assert sum(
        trace["state_visits"].values()
    ) == trace["expanded"]

    assert trace["unique_nodes"] <= 225

    assert (
        trace["unique_nodes"]
        <= trace["unique_states"]
    )

    if events:

        assert events[0].expanded == 1

        assert (
            events[-1].expanded
            == trace["expanded"]
        )

        assert (
            events[-1].generated
            == trace["generated"]
        )

    previous_generated = 0

    for index, event in enumerate(
        events,
        start=1
    ):

        assert event.expanded == index

        assert (
            event.generated
            >= previous_generated
        )

        assert 0 <= event.delivery_mask <= 31

        previous_generated = event.generated

    playback = trace["playback_events"]

    assert len(playback) <= MAX_PLAYBACK_EVENTS

    if events:

        assert playback[0] == events[0]

        assert playback[-1] == events[-1]

    return True


def validate_local_trace(trace):

    history = trace["history"]

    best_history = trace["best_history"]

    assert len(history) == len(best_history)

    assert trace["best_cost"] == min(history)

    assert best_history[-1] == trace["cost"]

    for previous, current in zip(

        best_history,

        best_history[1:]
    ):

        assert current <= previous

    return True


# ============================================================
# TEST ALL ELEVEN CONFIGURATIONS
# ============================================================

def test_all_traces():

    print("\nAI DELIVERY ROUTE OPTIMIZER")

    print("SEARCH TRACE ENGINE TESTS")

    problem = DeliveryProblem()

    engine = SearchTraceEngine(
        problem,
        seed=DEFAULT_SEED
    )

    passed = 0

    for algorithm in ALGORITHMS:

        # Run the original uninstrumented algorithm.

        original = run_algorithm(

            algorithm,

            problem,

            seed=DEFAULT_SEED
        )

        # Run the instrumented version.

        trace = engine.run(
            algorithm
        )

        engine.print_summary(
            trace
        )

        # Verify that tracing does not alter
        # the original solution.

        assert trace["found"] == original["found"]

        assert trace["cost"] == original["path_cost"]

        assert trace["steps"] == original["steps"]

        assert trace["route"] == original["path"]

        assert (
            trace["state_path"]
            == original["state_path"]
        )

        if trace["type"] == "graph_search":

            assert (
                trace["expanded"]
                == original["expanded"]
            )

            assert (
                trace["generated"]
                == original["generated"]
            )

            assert (
                trace["max_frontier"]
                == original["max_frontier"]
            )

            validate_graph_trace(
                trace
            )

        else:

            assert (
                trace["history"]
                == original["history"]
            )

            validate_local_trace(
                trace
            )

        print(
            "PASS: Original solution preserved"
        )

        print(
            "PASS: Trace validation"
        )

        passed += 1

    print("\n" + "=" * 65)

    print(
        f"PASSED: {passed}/{len(ALGORITHMS)}"
    )

    print(
        "ALL SEARCH TRACE TESTS PASSED"
    )

    print("=" * 65)


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":

    test_all_traces()
