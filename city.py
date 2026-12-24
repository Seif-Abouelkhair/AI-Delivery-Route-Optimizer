from collections import deque
import random

ROWS = 15
COLS = 15
SEED = 42
WAREHOUSE = 0
DELIVERIES = (40, 79, 132, 188, 224)


def build_city(rows=ROWS, cols=COLS, seed=SEED, blocked_fraction=0.12):
    rng = random.Random(seed)
    n = rows * cols
    edges = []
    for r in range(rows):
        for c in range(cols):
            u = r * cols + c
            if c + 1 < cols:
                edges.append((u, u + 1))
            if r + 1 < rows:
                edges.append((u, u + cols))

    # Randomized Kruskal spanning tree guarantees a connected road network.
    parent = list(range(n))
    rank = [0] * n

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra == rb:
            return False
        if rank[ra] < rank[rb]:
            ra, rb = rb, ra
        parent[rb] = ra
        if rank[ra] == rank[rb]:
            rank[ra] += 1
        return True

    shuffled = edges.copy()
    rng.shuffle(shuffled)
    protected = set()
    for u, v in shuffled:
        if union(u, v):
            protected.add((u, v))

    removable = [e for e in edges if e not in protected]
    rng.shuffle(removable)
    remove_count = min(round(len(edges) * blocked_fraction), len(removable))
    blocked = set(removable[:remove_count])

    graph = {i: {} for i in range(n)}
    for u, v in edges:
        if (u, v) in blocked:
            continue
        cost = rng.randint(1, 9)
        graph[u][v] = cost
        graph[v][u] = cost
    return graph, blocked


def reachable_intersections(graph, start=WAREHOUSE):
    visited = {start}
    queue = deque([start])
    while queue:
        for nxt in graph[queue.popleft()]:
            if nxt not in visited:
                visited.add(nxt)
                queue.append(nxt)
    return visited


if __name__ == '__main__':
    graph, blocked = build_city()
    roads = sum(map(len, graph.values())) // 2
    reachable = reachable_intersections(graph)
    print('Intelligent Delivery Route Optimizer — City Network')
    print(f'Grid: {ROWS} x {COLS}')
    print(f'Intersections: {len(graph)}')
    print(f'Active roads: {roads}')
    print(f'Blocked roads: {len(blocked)}')
    print(f'Reachable intersections: {len(reachable)}')
    print(f'Warehouse: {WAREHOUSE}')
    print(f'Delivery destinations: {DELIVERIES}')
    print(f'Theoretical state-space size: {len(graph) * (2 ** len(DELIVERIES))}')
    print(f'Neighbors of warehouse: {graph[WAREHOUSE]}')
    assert len(reachable) == len(graph), 'City must remain connected'
