
# AI Delivery Route Optimizer

<p>
  <img src="https://img.shields.io/badge/Python-3.14-blue" alt="Python">
  <img src="https://img.shields.io/badge/Pygame-Simulator-green" alt="Pygame">
  <img src="https://img.shields.io/badge/Plotly-Analytics-purple" alt="Plotly">
  <a href="https://github.com/Seif-Abouelkhair/AI-Delivery-Route-Optimizer/actions/workflows/ci.yml">
    <img src="https://github.com/Seif-Abouelkhair/AI-Delivery-Route-Optimizer/actions/workflows/ci.yml/badge.svg?branch=main" alt="AI Algorithm Tests">
  </a>
  <a href="https://github.com/Seif-Abouelkhair/AI-Delivery-Route-Optimizer/releases">
    <img src="https://img.shields.io/github/v/release/Seif-Abouelkhair/AI-Delivery-Route-Optimizer" alt="Latest Release">
  </a>
</p>

An interactive artificial intelligence project for weighted delivery routing, search visualization, algorithm benchmarking and adversarial traffic simulation. Designed and implemented by Seif Ahmed Abouelkhair as an end-to-end AI engineering portfolio project.

![Application main menu](assets/screenshots/main-menu.webp)

## Highlights

- Nine search algorithms, eleven selectable configurations and two admissible, consistent heuristics.
- A 15 × 15 weighted city with 225 intersections, blocked roads, five delivery destinations and a warehouse.
- Interactive motorcycle driving, AI autopilot, Human vs AI comparison and recorded search playback.
- Minimax and Alpha-Beta pruning in a separate adversarial traffic environment.
- 110 benchmark runs with route cost, execution time, peak Python memory and optimality comparisons.
- Automated algorithm testing through GitHub Actions.
- Versioned software releases.

## Demonstration

[Watch the silent application demonstration](https://drive.google.com/file/d/1P55ZL6yn_XJnyvqMl0asvJf-Alk0vhpr/view?usp=sharing) — a walkthrough of the simulator, search visualization and adversarial traffic modes.

## Quick start

Developed on Windows with Python 3.14.2.

Clone the repository:

```powershell
git clone https://github.com/Seif-Abouelkhair/AI-Delivery-Route-Optimizer.git
cd AI-Delivery-Route-Optimizer
```

Create a virtual environment, install dependencies and launch the application:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe final_game.py
```

`final_game.py` is the full application entry point. Keep `main.py` and the other modules in the repository root.

The automated algorithm tests also run on Linux through GitHub Actions using Python 3.14. Compatibility with other Python versions has not been established.

## Algorithms

| Family | Algorithms |
| --- | --- |
| Uninformed | BFS, DFS, UCS, IDS |
| Informed | Greedy Best-First Search (H1/H2), A* (H1/H2) |
| Local optimization | Hill Climbing, Simulated Annealing, Genetic Algorithm |
| Adversarial search | Minimax, Alpha-Beta pruning |

States represent `(intersection, completed_delivery_mask)`. The objective is to deliver all five packages and return to the warehouse at minimum weighted cost.

H1 uses Manhattan distances and a minimum spanning tree; H2 uses weighted shortest-path distances in the same construction. Local optimization searches permutations of delivery destinations.

## Application modes

### AI autopilot

Select any of the eleven configurations and watch the motorcycle execute the computed route. A* H2 completes the baseline mission at cost 221 in 62 moves.

![AI autopilot](assets/screenshots/ai-autopilot.webp)

### Human vs AI

Drive manually and compare your route with fixed-seed AI reference routes.

Similarity combines:

- Route sequence: 40%
- Cost: 25%
- Delivery order: 20%
- Steps: 15%

It is a descriptive score, not a probability or inference of human reasoning.

![Human vs AI results](assets/screenshots/human-vs-ai.webp)

### Search Explorer

Replay recorded search expansions and local optimization histories. Inspect generated and expanded states, frontier size, convergence and the final solution.

![Search Explorer](assets/screenshots/search-explorer.webp)

### Adversarial traffic

The delivery agent maximizes negative estimated cost while the traffic agent attempts to increase cost through temporary congestion penalties.

Select Minimax or Alpha-Beta and adjust search depth.

A cycle-breaking fallback makes the controller hybrid rather than pure Minimax; dynamic optimality is not guaranteed.

| Settings | Running mission |
| --- | --- |
| ![Traffic settings](assets/screenshots/traffic-settings.webp) | ![Traffic running](assets/screenshots/traffic-running.webp) |

![Traffic completion](assets/screenshots/traffic-complete.webp)

## Benchmark results

| Configuration | Mean cost | Mean time (ms) | Optimal runs |
| --- | ---: | ---: | ---: |
| BFS | 301 | 9.86 | 0% |
| DFS | 2068 | 0.99 | 0% |
| UCS | 221 | 16.16 | 100% |
| IDS | 301 | 2311.24 | 0% |
| Greedy H1 | 433 | 2.26 | 0% |
| Greedy H2 | 281 | 1.88 | 0% |
| A* H1 | 221 | 38.09 | 100% |
| A* H2 | 221 | 3.35 | 100% |
| Hill Climbing | 223.7 | 1.40 | 70% |
| Simulated Annealing | 223.7 | 2.30 | 70% |
| Genetic Algorithm | 221 | 23.23 | 100% |

### Key performance achievements

| Metric | Result |
| --- | ---: |
| Total benchmark experiments | 110 |
| Successful benchmark runs | 100% |
| Optimal static route cost | 221 |
| Optimal route steps | 62 |
| UCS expanded states | 7,118 |
| A* H2 expanded states | 352 |
| A* H2 state expansion reduction | 95.05% |
| Alpha-Beta node reduction at depth six | 68.36% |

All 110 benchmark runs completed successfully. The static optimal cost of 221 was cross-checked with UCS and enumeration of all 120 delivery permutations.

A* H2 expanded 352 states versus 7,118 for UCS, achieving approximately 95.05% fewer state expansions while preserving optimality in the baseline environment.

At depth six, Alpha-Beta reduced searched nodes by 68.36% in the recorded adversarial benchmark.

These are results for the supplied environment, not universal performance guarantees. Timings vary by machine.

![Benchmark dashboard](assets/screenshots/performance-dashboard.webp)

Open [phase2_dashboard.html](phase2_dashboard.html) locally for the interactive dashboard.

### Raw experimental results

- [All benchmark runs](phase2_all_runs.csv)
- [Algorithm comparison](phase2_comparison.csv)
- [Local search results](local_search_results.csv)
- [Adversarial traffic results](traffic_results.csv)

### Local optimization convergence

![Local search convergence](local_search_convergence.png)

## Architecture

```mermaid
flowchart TD
    A[final_game.py] --> B[Application modes]
    B --> C[Autopilot and search explorer]
    B --> D[Human vs AI]
    B --> E[Adversarial traffic]
    C --> F[Search and local optimization]
    D --> F
    E --> G[Minimax and Alpha-Beta]
    F --> H[City graph and delivery problem]
    G --> H
    F --> I[Benchmark and visualization]
```

## Continuous Integration

The project uses GitHub Actions to automatically validate the algorithm implementations whenever changes are pushed to the main branch or submitted through a pull request.

The CI pipeline runs on Ubuntu with Python 3.14 and includes:

- Dependency installation.
- Python syntax validation.
- Heuristic correctness and consistency checks.
- Informed search validation.
- Local optimization testing.
- AI autopilot testing.
- Human vs AI comparison testing.
- Minimax and Alpha-Beta validation.
- Adversarial traffic controller testing.
- Search visualization engine testing.

```mermaid
flowchart LR
    A[Git Push] --> B[GitHub Actions]
    B --> C[Install Dependencies]
    C --> D[Syntax Validation]
    D --> E[Algorithm Tests]
    E --> F[CI Status]
```

The initial CI workflow completed successfully.

The pipeline validates the algorithm engines and supporting components. It does not perform automated graphical interface testing.

[View automated test results](https://github.com/Seif-Abouelkhair/AI-Delivery-Route-Optimizer/actions)

## Reproduce results

Run the following commands from an environment with the project dependencies installed.

### Algorithm validation

```powershell
python test_heuristics.py
python test_informed.py
python test_local_search.py
python autopilot.py
python human_vs_ai.py
python minimax.py
python traffic_controller.py
python search_trace.py
```

### Benchmarking and visualization

```powershell
python benchmark.py
python plot_comparison.py
python plot_convergence.py
```

## Technologies

| Technology | Purpose |
| --- | --- |
| Python | Core algorithms and application logic |
| Pygame | Interactive simulation and graphical interface |
| NumPy | Numerical computation |
| Pandas | Experimental data analysis |
| Matplotlib | Performance and convergence visualization |
| Plotly | Interactive performance dashboards |
| NetworkX | Graph visualization and analysis |
| Git | Version control |
| GitHub Actions | Continuous integration and automated testing |

## Releases

Versioned releases and downloadable source code archives are available on the [Releases page](https://github.com/Seif-Abouelkhair/AI-Delivery-Route-Optimizer/releases).

## Engineering contributions

**[Seif Ahmed Abouelkhair](https://github.com/Seif-Abouelkhair)** — AI/ML engineering portfolio

- Designed the weighted graph and delivery-state search model.
- Implemented search and optimization algorithms, heuristic validation and reproducible benchmarking.
- Built the interactive simulator, search playback, human-route comparison and adversarial traffic controller.
- Developed visual analytics and automated correctness checks.
- Configured continuous integration, version control and software releases.

The project originated in a university team submission; the implementation contributions described above reflect the developer's account of his individual work.

---

Developed by **[Seif Ahmed Abouelkhair](https://github.com/Seif-Abouelkhair)**.
