import csv
from pathlib import Path
from datetime import datetime
from difflib import SequenceMatcher

from autopilot import Autopilot
from benchmark import ALGORITHMS


# ============================================================
# SIMILARITY WEIGHTS
# ============================================================

WEIGHTS = {
    "route": 0.40,
    "cost": 0.25,
    "delivery_order": 0.20,
    "steps": 0.15
}

OPTIMAL_COST = 221

HISTORY_FILE = Path(__file__).with_name(
    "human_history.csv"
)


# ============================================================
# SIMILARITY FUNCTIONS
# ============================================================

def sequence_similarity(first, second):

    first = list(first)
    second = list(second)

    forward = SequenceMatcher(
        None,
        first,
        second,
        autojunk=False
    ).ratio()

    backward = SequenceMatcher(
        None,
        second,
        first,
        autojunk=False
    ).ratio()

    return (forward + backward) / 2


def numerical_similarity(first, second):

    if first == second:
        return 1.0

    if max(first, second) == 0:
        return 1.0

    return min(first, second) / max(first, second)


def get_delivery_order(route, deliveries):

    visited = set()
    order = []

    destinations = set(deliveries)

    for node in route:

        if node in destinations and node not in visited:

            visited.add(node)
            order.append(node)

    return order


# ============================================================
# HUMAN VS AI ENGINE
# ============================================================

class HumanVsAI:

    def __init__(self, seed=42):

        self.seed = seed

        self.references = {}

        self.ready = False


    # ========================================================
    # GENERATE AI REFERENCE ROUTES
    # ========================================================

    def build_references(self):

        references = {}

        ai = Autopilot()

        self.deliveries = tuple(
            ai.problem.deliveries
        )

        self.graph = ai.problem.graph

        self.warehouse = ai.problem.warehouse

        print("\n" + "=" * 65)
        print("BUILDING HUMAN VS AI REFERENCE ROUTES")
        print("=" * 65)

        for name in ALGORITHMS:

            if not ai.plan(name, seed=self.seed):

                raise RuntimeError(
                    f"Reference planning failed: {name}"
                )

            route = list(ai.route)

            references[name] = {

                "algorithm": name,

                "route": route,

                "cost": ai.result["path_cost"],

                "steps": len(route) - 1,

                "delivery_order": get_delivery_order(
                    route,
                    self.deliveries
                ),

                "planning_time": ai.planning_time
            }

            print(
                f"{name:<24} | "
                f"Cost: {ai.result['path_cost']:<6} | "
                f"Steps: {len(route) - 1}"
            )

        self.references = references

        self.ready = True

        print("=" * 65)
        print("ALL AI REFERENCE ROUTES READY")
        print("=" * 65)

        return self


    # ========================================================
    # VALIDATE HUMAN ROUTE
    # ========================================================

    def validate_human_route(self, route, cost):

        if not route:

            raise ValueError("Human route is empty")

        if route[0] != self.warehouse:

            raise ValueError(
                "Route must start at warehouse"
            )

        if route[-1] != self.warehouse:

            raise ValueError(
                "Route must finish at warehouse"
            )

        if not set(self.deliveries).issubset(route):

            raise ValueError(
                "Not all deliveries were completed"
            )

        actual_cost = 0

        for a, b in zip(route, route[1:]):

            if b not in self.graph[a]:

                raise ValueError(
                    f"Invalid road: {a} -> {b}"
                )

            actual_cost += self.graph[a][b]

        if actual_cost != cost:

            raise ValueError(
                "Recorded cost does not match route cost"
            )


    # ========================================================
    # COMPARE HUMAN AGAINST ONE AI ALGORITHM
    # ========================================================

    def compare_one(self, human, reference):

        route_score = sequence_similarity(
            human["route"],
            reference["route"]
        )

        cost_score = numerical_similarity(
            human["cost"],
            reference["cost"]
        )

        order_score = sequence_similarity(
            human["delivery_order"],
            reference["delivery_order"]
        )

        steps_score = numerical_similarity(
            human["steps"],
            reference["steps"]
        )

        similarity = 100 * (

            WEIGHTS["route"] * route_score

            + WEIGHTS["cost"] * cost_score

            + WEIGHTS["delivery_order"] * order_score

            + WEIGHTS["steps"] * steps_score
        )

        return {

            "algorithm": reference["algorithm"],

            "similarity": similarity,

            "route_similarity": route_score * 100,

            "cost_similarity": cost_score * 100,

            "delivery_similarity": order_score * 100,

            "steps_similarity": steps_score * 100,

            "ai_cost": reference["cost"],

            "ai_steps": reference["steps"],

            "ai_route": list(reference["route"]),

            "ai_delivery_order": list(
                reference["delivery_order"]
            ),

            "cost_difference": (
                human["cost"] - reference["cost"]
            ),

            "steps_difference": (
                human["steps"] - reference["steps"]
            )
        }


    # ========================================================
    # COMPARE HUMAN AGAINST ALL ALGORITHMS
    # ========================================================

    def analyze(self, route, cost):

        if not self.ready:

            raise RuntimeError(
                "AI reference routes are not ready"
            )

        route = list(route)

        self.validate_human_route(route, cost)

        human = {

            "route": route,

            "cost": cost,

            "steps": len(route) - 1,

            "delivery_order": get_delivery_order(
                route,
                self.deliveries
            )
        }

        rankings = []

        for reference in self.references.values():

            result = self.compare_one(
                human,
                reference
            )

            rankings.append(result)

        rankings.sort(
            key=lambda item: item["similarity"],
            reverse=True
        )

        best = rankings[0]

        # Preserve tied results.
        tied_algorithms = [

            item["algorithm"]

            for item in rankings

            if abs(
                item["similarity"]
                - best["similarity"]
            ) < 1e-8
        ]

        gap = (
            (cost - OPTIMAL_COST)
            / OPTIMAL_COST
            * 100
        )

        efficiency = (
            OPTIMAL_COST / cost * 100
            if cost > 0 else 0
        )

        return {

            "human": human,

            "closest_algorithm": best["algorithm"],

            "closest_similarity": best["similarity"],

            "tied_algorithms": tied_algorithms,

            "best_match": best,

            "rankings": rankings,

            "optimality_gap": gap,

            "efficiency": efficiency,

            "optimal": cost == OPTIMAL_COST,

            "reference_seed": self.seed
        }


    # ========================================================
    # PRINT ANALYSIS
    # ========================================================

    def print_analysis(self, analysis):

        human = analysis["human"]

        print("\n" + "=" * 75)
        print("HUMAN VS ARTIFICIAL INTELLIGENCE")
        print("=" * 75)

        print("Human cost:", human["cost"])

        print("Human steps:", human["steps"])

        print(
            "Delivery order:",
            human["delivery_order"]
        )

        print(
            f"Optimality gap: "
            f"{analysis['optimality_gap']:.2f}%"
        )

        print(
            f"Efficiency: "
            f"{analysis['efficiency']:.2f}%"
        )

        print("\nCLOSEST AI MATCH")

        print(
            ", ".join(analysis["tied_algorithms"])
        )

        print(
            f"Similarity: "
            f"{analysis['closest_similarity']:.2f}%"
        )

        print("\n" + "-" * 75)

        print(
            f"{'Rank':<6}"
            f"{'Algorithm':<25}"
            f"{'Similarity':>12}"
            f"{'Cost':>10}"
            f"{'Steps':>10}"
        )

        print("-" * 75)

        for i, item in enumerate(
            analysis["rankings"], 1
        ):

            print(

                f"{i:<6}"

                f"{item['algorithm']:<25}"

                f"{item['similarity']:>11.2f}%"

                f"{item['ai_cost']:>10}"

                f"{item['ai_steps']:>10}"
            )

        print("=" * 75)


    # ========================================================
    # SAVE HUMAN PERFORMANCE HISTORY
    # ========================================================

    def save_history(self, analysis):

        human = analysis["human"]

        row = {

            "timestamp": datetime.now().isoformat(
                timespec="seconds"
            ),

            "human_cost": human["cost"],

            "human_steps": human["steps"],

            "delivery_order": " -> ".join(
                map(str, human["delivery_order"])
            ),

            "closest_algorithm": (
                analysis["closest_algorithm"]
            ),

            "tied_algorithms": " | ".join(
                analysis["tied_algorithms"]
            ),

            "similarity": round(
                analysis["closest_similarity"], 4
            ),

            "optimality_gap": round(
                analysis["optimality_gap"], 4
            ),

            "efficiency": round(
                analysis["efficiency"], 4
            ),

            "reference_seed": (
                analysis["reference_seed"]
            ),

            "optimal": analysis["optimal"]
        }

        write_header = (
            not HISTORY_FILE.exists()
            or HISTORY_FILE.stat().st_size == 0
        )

        with open(
            HISTORY_FILE,
            "a",
            newline="",
            encoding="utf-8"
        ) as file:

            writer = csv.DictWriter(
                file,
                fieldnames=row.keys()
            )

            if write_header:
                writer.writeheader()

            writer.writerow(row)

        print(
            "Human mission saved to:",
            HISTORY_FILE.name
        )


# ============================================================
# AUTOMATIC TESTING
# ============================================================

if __name__ == "__main__":

    engine = HumanVsAI()

    engine.build_references()

    print("\nTESTING SIMILARITY ENGINE")

    # Each algorithm must match its own route perfectly.
    for name, reference in engine.references.items():

        analysis = engine.analyze(
            reference["route"],
            reference["cost"]
        )

        assert abs(
            analysis["closest_similarity"] - 100
        ) < 1e-8

        assert name in analysis["tied_algorithms"]

        for result in analysis["rankings"]:

            assert 0 <= result["similarity"] <= 100.000001

        print(f"PASS: {name}")

    # Simulate a human following A* H2 exactly.
    reference = engine.references["A* H2"]

    analysis = engine.analyze(
        reference["route"],
        reference["cost"]
    )

    engine.print_analysis(analysis)

    assert analysis["optimal"]

    assert analysis["optimality_gap"] == 0

    assert analysis["efficiency"] == 100

    print("\n" + "=" * 75)
    print("ALL HUMAN VS AI TESTS PASSED")
    print("=" * 75)
