"""Step 8: visualize search expansion histories (new file only).

Run: python explore.py
Requires: city.py, problem.py, bfs.py, dfs.py, ucs.py, ids.py
and matplotlib (python -m pip install matplotlib).

Every call to successors corresponds to an expansion in these four
implementations. IDS repeats expansions across depth-limit iterations.
We log positions (not just distinct intersections) to preserve repeat counts.
"""
from array import array
from pathlib import Path

from city import ROWS, COLS
from problem import DeliveryProblem
from bfs import bfs
from dfs import dfs
from ucs import ucs
from ids import ids

OUTPUT = Path(__file__).resolve().parent
SEARCHES = [('BFS', bfs), ('DFS', dfs), ('UCS', ucs), ('IDS', ids)]
COLORS = {'BFS': '#38bdf8', 'DFS': '#fb7185', 'UCS': '#34d399', 'IDS': '#c4b5fd'}


class TracedProblem(DeliveryProblem):
    """Track each expanded state without changing the search implementations."""

    def __init__(self):
        super().__init__()
        self.expanded_positions = array('B')  # IDs 0..224 fit in a byte

    def successors(self, state):
        self.expanded_positions.append(state[0])
        yield from super().successors(state)

    def reachable_states(self):
        result = super().reachable_states()
        self.expanded_positions = array('B')  # IDS precomputes reachable states
        return result


def draw_roads(ax, problem):
    for node, neighbors in problem.graph.items():
        x, y = node % COLS, node // COLS
        for other in neighbors:
            if other > node:
                ax.plot([x, other % COLS], [y, other // COLS],
                        color='#94a3b8', alpha=.22, lw=.8, zorder=1)


def draw_landmarks(ax, problem):
    for index, node in enumerate(problem.deliveries):
        x, y = node % COLS, node // COLS
        ax.scatter(x, y, s=65, c='#fb923c', edgecolors='white', linewidths=.5, zorder=6)
        ax.text(x, y, chr(65 + index), ha='center', va='center', fontsize=6.5,
                color='#111827', weight='bold', zorder=7)
    ax.scatter(problem.warehouse % COLS, problem.warehouse // COLS,
               marker='s', s=85, c='#60a5fa', edgecolors='white', linewidths=.6, zorder=8)


def setup_axis(ax):
    ax.set_facecolor('#172337')
    ax.set_aspect('equal')
    ax.set_xlim(-.7, COLS - .3)
    ax.set_ylim(ROWS - .3, -.7)
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_visible(False)


def save_exploration(problem, traces):
    """4 rows x 4 columns: 10%, 35%, 70%, and 100% of expansions.

    Counts are mapped to city intersections. Distinct search states can share
    an intersection, so heatmaps do not display the full state graph.
    """
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import numpy as np
    from matplotlib.colors import LogNorm

    fractions = (.10, .35, .70, 1.0)
    fig, axes = plt.subplots(4, 4, figsize=(15, 15.8), facecolor='#0b1220')
    for row, (name, result, positions) in enumerate(traces):
        total = len(positions)
        assert total == result['expanded'], f'{name}: expansion trace mismatch'
        counts = np.zeros(ROWS * COLS, dtype=np.int64)
        prev = 0
        for col, fraction in enumerate(fractions):
            stop = max(1, round(total * fraction))
            for node in positions[prev:stop]:
                counts[node] += 1
            prev = stop
            ax = axes[row, col]
            setup_axis(ax)
            draw_roads(ax, problem)
            image = np.log1p(counts).reshape(ROWS, COLS)
            ax.imshow(image, cmap='magma', interpolation='nearest',
                      extent=(-.5, COLS-.5, ROWS-.5, -.5),
                      vmin=0, vmax=max(1, np.log1p(counts.max())),
                      alpha=.78, zorder=2)
            # Highlight the final route only at 100% so exploration is legible.
            if col == 3:
                path = result['path']
                ax.plot([p % COLS for p in path], [p // COLS for p in path],
                        color=COLORS[name], lw=2.4, zorder=5)
            draw_landmarks(ax, problem)
            ax.set_title(f'{name} · {int(fraction*100)}%  |  {stop:,} expansions',
                         color='#f8fafc', fontsize=10, weight='bold', pad=9)
        print(f'{name}: {total:,} expansions; {sum(counts > 0)} distinct city intersections expanded')

    fig.suptitle('HOW UNINFORMED SEARCH EXPLORES THE CITY',
                 color='white', fontsize=19, weight='bold', y=.985)
    fig.text(.5, .962, 'Darker = fewer visits  •  Brighter = more visits  •  Final route appears in last column',
             ha='center', color='#cbd5e1', fontsize=10)
    fig.text(.5, .018,
             'Heatmaps aggregate search states by intersection; IDS counts repeated expansions across depth limits. '
             'Colors are scaled separately for each snapshot.',
             ha='center', color='#94a3b8', fontsize=8)
    fig.subplots_adjust(left=.035, right=.965, top=.925, bottom=.055, wspace=.10, hspace=.18)
    target = OUTPUT / 'search_exploration.png'
    fig.savefig(target, dpi=160, facecolor=fig.get_facecolor())
    plt.close(fig)
    return target


def save_visit_frequency(problem, traces):
    """One panel per algorithm: how many times each intersection was expanded."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import numpy as np

    fig, axes = plt.subplots(2, 2, figsize=(12, 12), facecolor='#0b1220')
    for ax, (name, result, positions) in zip(axes.flat, traces):
        setup_axis(ax)
        counts = np.bincount(np.frombuffer(positions, dtype=np.uint8),
                             minlength=ROWS*COLS).reshape(ROWS, COLS)
        draw_roads(ax, problem)
        ax.imshow(np.log1p(counts), cmap='magma', interpolation='nearest',
                  extent=(-.5, COLS-.5, ROWS-.5, -.5), alpha=.83, zorder=2)
        path = result['path']
        ax.plot([p % COLS for p in path], [p // COLS for p in path],
                color=COLORS[name], lw=2.3, zorder=5)
        draw_landmarks(ax, problem)
        ax.set_title(f'{name}  |  {result["expanded"]:,} expansions  |  '
                     f'{result["path_cost"]} distance',
                     color='white', weight='bold', fontsize=12, pad=10)
    fig.suptitle('EXPANSION FREQUENCY + FINAL DELIVERY ROUTES',
                 color='white', fontsize=17, weight='bold', y=.985)
    fig.text(.5, .025, 'Brighter cells indicate more expansions at that intersection (log color intensity). '
             'A–E = deliveries; blue square = warehouse.',
             ha='center', color='#cbd5e1', fontsize=9)
    fig.subplots_adjust(left=.045, right=.955, top=.94, bottom=.07, hspace=.16, wspace=.10)
    target = OUTPUT / 'exploration_heatmaps.png'
    fig.savefig(target, dpi=160, facecolor=fig.get_facecolor())
    plt.close(fig)
    return target


def main():
    problem = DeliveryProblem()
    traces = []
    for name, algorithm in SEARCHES:
        traced = TracedProblem()
        print(f'Tracing {name}...', flush=True)
        result = algorithm(traced)
        if not result['found']:
            raise RuntimeError(f'{name} did not find a solution')
        if len(traced.expanded_positions) != result['expanded']:
            raise RuntimeError(f'{name}: trace length differs from expanded count')
        traces.append((name, result, traced.expanded_positions))
    try:
        print('Created:', save_exploration(problem, traces).name)
        print('Created:', save_visit_frequency(problem, traces).name)
    except ImportError as exc:
        print('Install visualization dependencies: python -m pip install matplotlib numpy')
        raise SystemExit(1) from exc
    print('Done. Existing project files were not modified.')


if __name__ == '__main__':
    main()
