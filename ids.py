from time import perf_counter
from problem import DeliveryProblem


def ids(problem, max_depth=None):
    start_time = perf_counter()
    start = problem.initial_state
    if max_depth is None:
        max_depth = len(problem.reachable_states()) - 1
    generated = expanded = 0
    max_frontier = 1

    for limit in range(max_depth + 1):
        # Each stack entry holds state, depth, parent-entry index, incoming cost.
        entries = [(start, 0, None, 0)]
        stack = [0]
        best_depth = {start: 0}
        while stack:
            index = stack.pop()
            state, depth, parent_index, incoming_cost = entries[index]
            if depth != best_depth.get(state):
                continue  # stale entry replaced by a shallower path
            if problem.is_goal(state):
                state_path = []
                total_cost = 0
                while index is not None:
                    s, _, previous, edge_cost = entries[index]
                    state_path.append(s)
                    total_cost += edge_cost
                    index = previous
                state_path.reverse()
                return {
                    'found': True,
                    'path': [p for p, _ in state_path],
                    'state_path': state_path,
                    'path_cost': total_cost,
                    'steps': len(state_path) - 1,
                    'generated': generated,
                    'expanded': expanded,
                    'max_frontier': max_frontier,
                    'running_time': perf_counter() - start_time,
                    'depth_limit': limit,
                    'iterations': limit + 1,
                }
            if depth == limit:
                continue
            expanded += 1
            # Reverse to explore lower-numbered neighbors first with LIFO.
            neighbors = list(problem.successors(state))
            generated += len(neighbors)
            for next_state, cost in reversed(neighbors):
                next_depth = depth + 1
                if next_depth < best_depth.get(next_state, float('inf')):
                    best_depth[next_state] = next_depth
                    entries.append((next_state, next_depth, index, cost))
                    stack.append(len(entries) - 1)
            max_frontier = max(max_frontier, len(stack))

    return {
        'found': False, 'path': [], 'state_path': [], 'path_cost': None,
        'steps': None, 'generated': generated, 'expanded': expanded,
        'max_frontier': max_frontier,
        'running_time': perf_counter() - start_time,
        'depth_limit': max_depth, 'iterations': max_depth + 1,
    }


if __name__ == '__main__':
    problem = DeliveryProblem()
    result = ids(problem)
    print('Algorithm: IDS')
    print('Solution found:', result['found'])
    print('Road segments:', result['steps'])
    print('Total distance:', result['path_cost'])
    print('Nodes generated:', result['generated'])
    print('Nodes expanded:', result['expanded'])
    print('Maximum frontier size:', result['max_frontier'])
    print('Depth limit reached:', result['depth_limit'])
    print('Iterations:', result['iterations'])
    print(f"Running time: {result['running_time']:.6f} seconds")
    print('Solution path:', ' -> '.join(map(str, result['path'])))
    if result['found']:
        assert result['path'][0] == result['path'][-1] == problem.warehouse
        assert result['state_path'][-1][1] == problem.all_delivered
        assert sum(problem.graph[a][b] for a, b in zip(result['path'], result['path'][1:])) == result['path_cost']
