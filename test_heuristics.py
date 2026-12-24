
import time

from problem import DeliveryProblem
from heuristics import DeliveryHeuristics


problem = DeliveryProblem()

start = time.perf_counter()
heuristics = DeliveryHeuristics(problem)
preprocessing_time = time.perf_counter() - start

states = problem.reachable_states()

goal = (
    problem.warehouse,
    problem.all_delivered
)

print("=" * 60)
print("HEURISTIC VALIDATION")
print("=" * 60)

print(f"Reachable states: {len(states)}")
print(f"Preprocessing: {preprocessing_time:.6f} seconds")

# Precompute heuristic values for testing.
h1_values = {
    state: heuristics.h1(state)
    for state in states
}

h2_values = {
    state: heuristics.h2(state)
    for state in states
}

h1_violations = 0
h2_violations = 0
dominance_violations = 0
transitions_checked = 0

for state in states:

    assert h1_values[state] >= 0
    assert h2_values[state] >= 0

    # H2 should dominate H1.
    if h2_values[state] < h1_values[state]:
        dominance_violations += 1

    for next_state, cost in problem.successors(state):

        transitions_checked += 1

        # Consistency:
        # h(s) <= c(s, s') + h(s')

        if h1_values[state] > cost + h1_values[next_state]:
            h1_violations += 1

        if h2_values[state] > cost + h2_values[next_state]:
            h2_violations += 1


print(f"\nTransitions checked: {transitions_checked}")

print("\nCONSISTENCY TEST")
print(f"H1 violations: {h1_violations}")
print(f"H2 violations: {h2_violations}")

print("\nDOMINANCE TEST")
print(f"H2 >= H1 violations: {dominance_violations}")

print("\nGOAL TEST")
print(f"H1(goal): {h1_values[goal]}")
print(f"H2(goal): {h2_values[goal]}")

print("\nINITIAL STATE")
print(f"H1: {h1_values[problem.initial_state]}")
print(f"H2: {h2_values[problem.initial_state]}")

assert h1_violations == 0
assert h2_violations == 0
assert dominance_violations == 0

assert h1_values[goal] == 0
assert h2_values[goal] == 0

print("\n" + "=" * 60)
print("ALL HEURISTIC TESTS PASSED")
print("=" * 60)
