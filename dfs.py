from time import perf_counter
from problem import DeliveryProblem
def dfs(problem):
    start_time = perf_counter()
    start = problem.initial_state
    stack = [start]
    discovered = {start}
    parent = {start: None}
    incoming_cost = {}
    generated = expanded = 0
    max_frontier = 1

    while stack:
        current = stack.pop()
        if problem.is_goal(current):
            states = []
            node = current
            total_cost = 0
            while node is not None:
                states.append(node)
                if node != start:
                    total_cost += incoming_cost[node]
                node = parent[node]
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
        for next_state, cost in reversed(list(problem.successors(current))):
            generated += 1
            if next_state not in discovered:
                discovered.add(next_state)
                parent[next_state] = current
                incoming_cost[next_state] = cost
                stack.append(next_state)
        max_frontier = max(max_frontier, len(stack))

    return {
        'found': False, 'path': [], 'state_path': [], 'path_cost': None,
        'steps': None, 'generated': generated, 'expanded': expanded,
        'max_frontier': max_frontier,
        'running_time': perf_counter() - start_time,
    }


if __name__ == '__main__':
    problem = DeliveryProblem()
    result = dfs(problem)
    print('Algorithm: DFS')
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
