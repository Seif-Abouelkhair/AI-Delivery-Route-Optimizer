"""Breadth-first search for the Intelligent Delivery Route Optimizer.

Run from the project directory with: python bfs.py
BFS minimizes road segments (actions), not weighted travel distance.
"""
from collections import deque
from time import perf_counter
from problem import DeliveryProblem


def bfs(problem):
    """Return BFS results and metrics for a DeliveryProblem.

    Generated counts every successor produced, including repeated states.
    Expanded counts states whose successors were examined (not the goal).
    Frontier size counts queued states, including the initial state.
    """
    start_time = perf_counter()
    start = problem.initial_state
    frontier = deque([start])
    visited = {start}
    parent = {start: None}
    incoming_cost = {}
    generated = 0
    expanded = 0
    max_frontier = 1

    while frontier:
        current = frontier.popleft()
        if problem.is_goal(current):
            states = []
            state = current
            total_cost = 0
            while state is not None:
                states.append(state)
                if state != start:
                    total_cost += incoming_cost[state]
                state = parent[state]
            states.reverse()
            return {
                'found': True,
                'path': [position for position, _ in states],
                'state_path': states,
                'path_cost': total_cost,
                'steps': len(states) - 1,
                'generated': generated,
                'expanded': expanded,
                'max_frontier': max_frontier,
                'running_time': perf_counter() - start_time,
            }

        expanded += 1
        for next_state, cost in problem.successors(current):
            generated += 1
            if next_state not in visited:
                visited.add(next_state)
                parent[next_state] = current
                incoming_cost[next_state] = cost
                frontier.append(next_state)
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
    result = bfs(problem)
    print('Algorithm: BFS')
    print('Solution found:', result['found'])
    print('Road segments:', result['steps'])
    print('Total distance:', result['path_cost'])
    print('Nodes generated:', result['generated'])
    print('Nodes expanded:', result['expanded'])
    print('Maximum frontier size:', result['max_frontier'])
    print(f"Running time: {result['running_time']:.6f} seconds")
    print('Solution path:', ' -> '.join(map(str, result['path'])))
    if result['found']:
        assert result['path'][0] == problem.warehouse
        assert result['path'][-1] == problem.warehouse
        assert result['state_path'][-1][1] == problem.all_delivered
        assert sum(problem.graph[a][b] for a, b in zip(result['path'], result['path'][1:])) == result['path_cost']
