
from time import perf_counter

from problem import DeliveryProblem
from benchmark import ALGORITHMS, run_algorithm


class Autopilot:

    def __init__(self):

        self.problem = DeliveryProblem()

        self.algorithm = "A* H2"

        self.route = []
        self.result = None

        self.index = 0
        self.active = False
        self.finished = False

        self.planning_time = 0

    def plan(self, algorithm, seed=42):

        if algorithm not in ALGORITHMS:
            raise ValueError(
                f"Unknown algorithm: {algorithm}"
            )

        self.reset()

        self.algorithm = algorithm

        start = perf_counter()

        result = run_algorithm(
            algorithm,
            self.problem,
            seed
        )

        self.planning_time = (
            perf_counter() - start
        )

        if not result["found"]:
            return False

        self.result = result
        self.route = list(result["path"])

        self.validate_route()

        self.index = 0
        self.active = True

        return True

    def validate_route(self):

        graph = self.problem.graph

        assert self.route[0] == self.problem.warehouse
        assert self.route[-1] == self.problem.warehouse

        assert set(
            self.problem.deliveries
        ).issubset(self.route)

        cost = 0

        for a, b in zip(
            self.route,
            self.route[1:]
        ):

            assert b in graph[a], (
                f"Illegal road: {a} -> {b}"
            )

            cost += graph[a][b]

        assert cost == self.result["path_cost"]

    def next_node(self):

        if not self.active:
            return None

        if self.index + 1 >= len(self.route):
            return None

        return self.route[self.index + 1]

    def confirm_arrival(self, node):

        if not self.active:
            return

        expected = self.next_node()

        if node != expected:

            raise ValueError(
                f"Expected node {expected}, "
                f"received {node}"
            )

        self.index += 1

        if self.index == len(self.route) - 1:

            self.active = False
            self.finished = True

    @property
    def progress(self):

        if len(self.route) <= 1:
            return 0.0

        return self.index / (
            len(self.route) - 1
        )

    @property
    def remaining_steps(self):

        return max(
            0,
            len(self.route) - 1 - self.index
        )

    def reset(self):

        self.route = []
        self.result = None

        self.index = 0
        self.active = False
        self.finished = False

        self.planning_time = 0


if __name__ == "__main__":

    autopilot = Autopilot()

    for algorithm in ALGORITHMS:

        print("\n" + "=" * 50)
        print("Algorithm:", algorithm)

        found = autopilot.plan(algorithm)

        assert found

        print(
            "Route cost:",
            autopilot.result["path_cost"]
        )

        print(
            "Steps:",
            autopilot.remaining_steps
        )

        print(
            f"Planning time: "
            f"{autopilot.planning_time * 1000:.3f} ms"
        )

        # Simulate arriving at every intersection.
        while autopilot.active:

            node = autopilot.next_node()

            autopilot.confirm_arrival(node)

        assert autopilot.finished
        assert autopilot.progress == 1.0

        print("Autopilot mission completed.")

    print("\nALL AUTOPILOT TESTS PASSED")
