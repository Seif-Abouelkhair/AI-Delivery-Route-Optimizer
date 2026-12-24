from collections import deque
from city import build_city, WAREHOUSE, DELIVERIES
class DeliveryProblem:
    def __init__(self, graph=None, warehouse=WAREHOUSE, deliveries=DELIVERIES):
        self.graph = build_city()[0] if graph is None else graph
        self.warehouse = warehouse
        self.deliveries = tuple(deliveries)
        if len(set(self.deliveries)) != len(self.deliveries):
            raise ValueError('Delivery destinations must be distinct')
        if warehouse in self.deliveries:
            raise ValueError('Warehouse must differ from delivery destinations')
        if warehouse not in self.graph or any(d not in self.graph for d in self.deliveries):
            raise ValueError('All locations must exist in the city graph')
        self.delivery_bits = {location: 1 << i for i, location in enumerate(self.deliveries)}
        self.all_delivered = (1 << len(self.deliveries)) - 1
        self.initial_state = (warehouse, 0)

    def is_goal(self, state):
        position, mask = state
        return position == self.warehouse and mask == self.all_delivered

    def successors(self, state):
        position, mask = state
        for neighbor in sorted(self.graph[position]):
            next_mask = mask | self.delivery_bits.get(neighbor, 0)
            yield (neighbor, next_mask), self.graph[position][neighbor]

    def reachable_states(self):
        seen = {self.initial_state}
        queue = deque([self.initial_state])
        while queue:
            state = queue.popleft()
            for next_state, _ in self.successors(state):
                if next_state not in seen:
                    seen.add(next_state)
                    queue.append(next_state)
        return seen


if __name__ == '__main__':
    problem = DeliveryProblem()
    print('Initial state:', problem.initial_state)
    print('Goal state:', (problem.warehouse, problem.all_delivered))
    print('Initial successors:', list(problem.successors(problem.initial_state)))
    print('Example after arriving at Delivery A:', (40, problem.delivery_bits[40]))
    print('Goal test (0, 31):', problem.is_goal((0, 31)))
    print('Goal test (40, 31):', problem.is_goal((40, 31)))
    reachable = problem.reachable_states()
    theoretical = len(problem.graph) * (1 << len(problem.deliveries))
    print('Theoretical state-space size:', theoretical)
    print('Reachable states:', len(reachable))
    print('Goal reachable:', (problem.warehouse, problem.all_delivered) in reachable)
    assert 1000 <= len(reachable) <= 10000, 'Reachable state count outside assignment range'
    assert (problem.warehouse, problem.all_delivered) in reachable
