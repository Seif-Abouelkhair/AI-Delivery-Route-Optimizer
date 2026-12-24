import heapq
from itertools import count
from time import perf_counter
from problem import DeliveryProblem


def ucs(problem):
    start_time = perf_counter()
    start = problem.initial_state
    tie_breaker = count()
    frontier = [(0, next(tie_breaker), start)]
    best_cost = {start: 0}
    parent = {start: None}
    generated = 0
    expanded = 0
    max_frontier = 1

    while frontier:
        cost_so_far, _, current = heapq.heappop(frontier)
        if cost_so_far != best_cost[current]:
            continue  # Ignore outdated entries replaced by cheaper paths.

        if problem.is_goal(current):
            states = []
            state = current
            while state is not None:
                states.append(state)
                state = parent[state]
            states.reverse()
            return {
                'found': True,
                'path': [position for position, _ in states],
                'state_path': states,
                'path_cost': cost_so_far,
                'steps': len(states) - 1,
                'generated': generated,
                'expanded': expanded,
                'max_frontier': max_frontier,
                'running_time': perf_counter() - start_time,
            }

        expanded += 1
        for next_state, road_cost in problem.successors(current):
            generated += 1
            new_cost = cost_so_far + road_cost
            if new_cost < best_cost.get(next_state, float('inf')):
                best_cost[next_state] = new_cost
                parent[next_state] = current
                heapq.heappush(frontier, (new_cost, next(tie_breaker), next_state))
        max_frontier = max(max_frontier, len(frontier))

    return {
        'found': False,
        'path': [],
        'state_path': [],
        'path_cost': None,
        'steps': None,
        'generated': generated,
        'expanded': expanded,
        'max_frontier': max_frontier,
        'running_time': perf_counter() - start_time,
    }


if __name__ == '__main__':
    problem = DeliveryProblem()
    result = ucs(problem)
    print('Algorithm: UCS')
    print('Solution found:', result['found'])
    print('Road segments:', result['steps'])
    print('Total distance:', result['path_cost'])
    print('Nodes generated:', result['generated'])
    print('Nodes expanded:', result['expanded'])
    print('Maximum frontier size:', result['max_frontier'])
    print(f"Running time: {result['running_time']:.6f} seconds")
    print('Solution path:', ' -> '.join(map(str, result['path'])))
    if result['found']:
        assert problem.is_goal(result['state_path'][-1])
        assert sum(problem.graph[a][b] for a, b in zip(result['path'], result['path'][1:])) == result['path_cost']
