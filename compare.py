import csv
from pathlib import Path

from city import ROWS, COLS, build_city
from problem import DeliveryProblem
from bfs import bfs
from dfs import dfs
from ucs import ucs
from ids import ids

OUT = Path(__file__).resolve().parent
ALGORITHMS = [('BFS', bfs), ('DFS', dfs), ('UCS', ucs), ('IDS', ids)]
COLORS = {'BFS': '#38bdf8', 'DFS': '#fb7185', 'UCS': '#34d399', 'IDS': '#c4b5fd'}

def verify(problem, result):
    """Independently verify every route and reported path cost."""
    assert result['found'], 'Algorithm did not find a solution'
    states = result['state_path']
    assert states[0] == problem.initial_state and problem.is_goal(states[-1])
    assert len(states) - 1 == result['steps']
    assert [s[0] for s in states] == result['path']
    cost = 0
    for source, target in zip(states, states[1:]):
        transitions = dict(problem.successors(source))
        assert target in transitions, f'Invalid move: {source} -> {target}'
        cost += transitions[target]
    assert cost == result['path_cost'], 'Incorrect path cost'


def save_csv(results):
    file = OUT / 'comparison_results.csv'
    columns = ['algorithm', 'steps', 'path_cost', 'generated', 'expanded',
               'max_frontier', 'running_time_ms', 'path']
    with file.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        for name, r in results:
            writer.writerow({'algorithm': name, 'steps': r['steps'],
                             'path_cost': r['path_cost'], 'generated': r['generated'],
                             'expanded': r['expanded'], 'max_frontier': r['max_frontier'],
                             'running_time_ms': round(r['running_time'] * 1000, 3),
                             'path': ' -> '.join(map(str, r['path']))})
    return file


def style(ax):
    ax.set_facecolor('#172337')
    ax.tick_params(colors='#dbeafe', labelsize=9, length=0)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.grid(axis='y', alpha=.13, color='white')
    ax.set_axisbelow(True)


def save_dashboard(results):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter

    metrics = [
        ('path_cost', 'TOTAL ROUTE DISTANCE', 'distance units', False),
        ('steps', 'ROAD SEGMENTS', 'moves', False),
        ('expanded', 'NODES EXPANDED', 'states', True),
        ('generated', 'NODES GENERATED', 'successors', True),
        ('max_frontier', 'MAX FRONTIER SIZE', 'entries', False),
        ('running_time', 'RUNNING TIME', 'milliseconds', True),
    ]
    fig, axes = plt.subplots(2, 3, figsize=(16, 9.4), facecolor='#0b1220')
    names = [name for name, _ in results]
    colors = [COLORS[name] for name in names]
    for ax, (key, title, unit, log_scale) in zip(axes.flat, metrics):
        style(ax)
        values = [r[key] * (1000 if key == 'running_time' else 1) for _, r in results]
        bars = ax.bar(names, values, color=colors, width=.61, zorder=3)
        if log_scale:
            ax.set_yscale('log')
            ax.text(.98, .94, 'LOG SCALE', transform=ax.transAxes, ha='right',
                    va='top', color='#94a3b8', fontsize=8)
        ax.set_title(title, color='#f8fafc', fontweight='bold', fontsize=11, pad=15, loc='left')
        ax.set_ylabel(unit, color='#94a3b8', fontsize=9)
        ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: f'{x:,.0f}' if x >= 1 else f'{x:g}'))
        for bar, value in zip(bars, values):
            label = f'{value:,.1f}' if key == 'running_time' else f'{value:,.0f}'
            ax.annotate(label, (bar.get_x() + bar.get_width() / 2, value),
                        xytext=(0, 5), textcoords='offset points', ha='center',
                        va='bottom', color='#f8fafc', fontsize=9, fontweight='bold')
        ax.margins(y=.22)
    fig.suptitle('INTELLIGENT DELIVERY ROUTE OPTIMIZER', color='white',
                 fontsize=20, fontweight='bold', y=.98)
    fig.text(.5, .935, 'UNINFORMED SEARCH  /  BFS · DFS · UCS · IDS  /  15 × 15 CITY',
             ha='center', color='#94a3b8', fontsize=10)
    fig.text(.5, .025, 'Lower is better for all metrics  •  Runtime varies by machine  •  Generated counts include duplicate successors',
             ha='center', color='#94a3b8', fontsize=9)
    fig.subplots_adjust(left=.07, right=.97, top=.86, bottom=.09, wspace=.32, hspace=.39)
    file = OUT / 'comparison_dashboard.png'
    fig.savefig(file, dpi=170, facecolor=fig.get_facecolor())
    plt.close(fig)
    return file


def save_routes(problem, results):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D

    fig, axes = plt.subplots(2, 2, figsize=(13, 12), facecolor='#0b1220')
    for ax, (name, result) in zip(axes.flat, results):
        ax.set_facecolor('#172337')
        ax.set_aspect('equal')
        ax.set_xlim(-.7, COLS - .3)
        ax.set_ylim(ROWS - .3, -.7)
        for node, neighbors in problem.graph.items():
            x, y = node % COLS, node // COLS
            for neighbor in neighbors:
                if neighbor > node:
                    nx, ny = neighbor % COLS, neighbor // COLS
                    ax.plot([x, nx], [y, ny], color='#475569', alpha=.50, lw=1.4, zorder=1)
        path = result['path']
        xs = [p % COLS for p in path]
        ys = [p // COLS for p in path]
        ax.plot(xs, ys, color=COLORS[name], lw=2.6, alpha=.9, zorder=3)
        ax.scatter(xs, ys, color=COLORS[name], s=7, alpha=.75, zorder=4)
        for i, delivery in enumerate(problem.deliveries):
            x, y = delivery % COLS, delivery // COLS
            ax.scatter(x, y, s=140, color='#fb923c', edgecolors='#fff7ed', lw=1, zorder=6)
            ax.annotate(chr(65 + i), (x, y), ha='center', va='center', color='#111827',
                        fontsize=8, fontweight='bold', zorder=7)
        ax.scatter(problem.warehouse % COLS, problem.warehouse // COLS, s=175,
                   color='#60a5fa', marker='s', edgecolors='white', lw=1, zorder=8)
        ax.set_title(f'{name}   |   {result["steps"]} moves   |   {result["path_cost"]} distance',
                     color='#f8fafc', fontsize=12, fontweight='bold', pad=13)
        ax.set_xticks([])
        ax.set_yticks([])
        for spine in ax.spines.values():
            spine.set_visible(False)
    fig.suptitle('DELIVERY ROUTES ON THE SAME CITY NETWORK', color='white',
                 fontsize=18, fontweight='bold', y=.98)
    legend = [Line2D([0], [0], marker='s', color='none', markerfacecolor='#60a5fa',
                     markersize=10, label='Warehouse'),
              Line2D([0], [0], marker='o', color='none', markerfacecolor='#fb923c',
                     markersize=10, label='Delivery destinations A–E'),
              Line2D([0], [0], color='#94a3b8', lw=2, label='Available roads')]
    fig.legend(handles=legend, loc='lower center', ncol=3, frameon=False,
               labelcolor='#cbd5e1', fontsize=10, bbox_to_anchor=(.5, .015))
    fig.subplots_adjust(top=.93, bottom=.075, hspace=.19, wspace=.12)
    file = OUT / 'route_comparison.png'
    fig.savefig(file, dpi=170, facecolor=fig.get_facecolor())
    plt.close(fig)
    return file


def main():
    problem = DeliveryProblem()
    print(f'City: {ROWS} x {COLS} | Deliveries: {problem.deliveries}')
    print('Reachable states:', len(problem.reachable_states()))
    results = []
    for name, algorithm in ALGORITHMS:
        print(f'Running {name}...', flush=True)
        result = algorithm(problem)
        verify(problem, result)
        results.append((name, result))
        print(f'  {result["steps"]} moves | distance {result["path_cost"]} | '
              f'expanded {result["expanded"]:,} | time {result["running_time"] * 1000:.2f} ms')
    by_name = dict(results)
    assert by_name['BFS']['steps'] == by_name['IDS']['steps']
    assert by_name['UCS']['path_cost'] <= min(r['path_cost'] for _, r in results)
    print('\nCreated:', save_csv(results).name)
    try:
        print('Created:', save_dashboard(results).name)
        print('Created:', save_routes(problem, results).name)
    except ImportError:
        print('Charts require matplotlib. Install: python -m pip install matplotlib')
    print('Done! Note: timings are single runs; use repeated trials for rigorous benchmarking.')


if __name__ == '__main__':
    main()
