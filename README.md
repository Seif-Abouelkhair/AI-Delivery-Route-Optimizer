# AI Delivery Route Optimizer

![Python](https://img.shields.io/badge/Python-3.14-blue) ![Pygame](https://img.shields.io/badge/Pygame-Simulator-green) ![Plotly](https://img.shields.io/badge/Plotly-Analytics-purple)
[![AI Algorithm Tests](https://github.com/Seif-Abouelkhair/AI-Delivery-Route-Optimizer/actions/workflows/ci.yml/badge.svg)](https://github.com/Seif-Abouelkhair/AI-Delivery-Route-Optimizer/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/Seif-Abouelkhair/AI-Delivery-Route-Optimizer)](https://github.com/Seif-Abouelkhair/AI-Delivery-Route-Optimizer/releases/latest)
[![Download Windows App](https://img.shields.io/badge/Download-Windows_App-0078D4?logo=windows)](https://github.com/Seif-Abouelkhair/AI-Delivery-Route-Optimizer/releases/latest/download/AI-Delivery-Route-Optimizer.exe)
[![Live Dashboard](https://img.shields.io/badge/Live-Performance_Dashboard-orange?logo=plotly)](https://seif-abouelkhair.github.io/AI-Delivery-Route-Optimizer/)
![AI Delivery Route Optimizer](assets/branding/social_preview.png)
An interactive artificial intelligence project for weighted delivery routing, search visualization, algorithm benchmarking and adversarial traffic simulation. Designed and implemented by Seif Ahmed Abouelkhair as an end-to-end AI engineering portfolio project.

![Application main menu](assets/screenshots/main-menu.webp)

## Highlights

- Nine search algorithms, eleven selectable configurations and two admissible, consistent heuristics.
- A 15 × 15 weighted city with 225 intersections, blocked roads, five delivery destinations and a warehouse.
- Interactive motorcycle driving, AI autopilot, Human vs AI comparison and recorded search playback.
- Minimax and Alpha-Beta pruning in a separate adversarial traffic environment.
- 110 benchmark runs with route cost, execution time, peak Python memory and optimality comparisons.

## Demonstration

[Watch the silent application demonstration](https://drive.google.com/file/d/1P55ZL6yn_XJnyvqMl0asvJf-Alk0vhpr/view?usp=sharing) — a walkthrough of the simulator, search visualization and adversarial traffic modes.

## Download & Explore

| Resource | Description | Access |
| --- | --- | --- |
| Windows application | Standalone executable; no Python installation required | [Download](https://github.com/Seif-Abouelkhair/AI-Delivery-Route-Optimizer/releases/latest/download/AI-Delivery-Route-Optimizer.exe) |
| Interactive dashboard | Explore 110 benchmark runs in your browser | [Open dashboard](https://seif-abouelkhair.github.io/AI-Delivery-Route-Optimizer/) |
| Video demonstration | Walkthrough of the simulator and application modes | [Watch demo](https://drive.google.com/file/d/1P55ZL6yn_XJnyvqMl0asvJf-Alk0vhpr/view?usp=sharing) |
| Source code | Python implementation and experimental results | [Browse repository](https://github.com/Seif-Abouelkhair/AI-Delivery-Route-Optimizer) |

### Run the Windows application

1. Download `AI-Delivery-Route-Optimizer.exe` from [GitHub Releases](https://github.com/Seif-Abouelkhair/AI-Delivery-Route-Optimizer/releases/latest).
2. Launch the executable.
3. Select an application mode from the main menu.

> The executable is unsigned, so Windows SmartScreen may display a security warning. Only run downloads from a source you trust. The bundled dashboard opens in your browser.

## Quick start — from source

Developed on Windows with Python 3.14.2. From the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe final_game.py
```

`final_game.py` is the full application entry point. Keep `main.py` and the other modules in the repository root. Compatibility with other Python versions has not been established.

## Algorithms

| Family | Algorithms |
| --- | --- |
| Uninformed | BFS, DFS, UCS, IDS |
| Informed | Greedy Best-First Search (H1/H2), A* (H1/H2) |
| Local optimization | Hill Climbing, Simulated Annealing, Genetic Algorithm |
| Adversarial search | Minimax, Alpha-Beta pruning |

States represent `(intersection, completed_delivery_mask)`. The objective is to deliver all five packages and return to the warehouse at minimum weighted cost. H1 uses Manhattan distances and a minimum spanning tree; H2 uses weighted shortest-path distances in the same construction. Local optimization searches permutations of delivery destinations.

## Application modes

### AI autopilot

Select any of the eleven configurations and watch the motorcycle execute the computed route. A* H2 completes the baseline mission at cost 221 in 62 moves.

![AI autopilot](assets/screenshots/ai-autopilot.webp)

### Human vs AI

Drive manually and compare your route with fixed-seed AI reference routes. Similarity combines route sequence (40%), cost (25%), delivery order (20%) and steps (15%). It is a descriptive score, not a probability or inference of human reasoning.

![Human vs AI results](assets/screenshots/human-vs-ai.webp)

### Search Explorer

Replay recorded search expansions and local optimization histories. Inspect generated and expanded states, frontier size, convergence and the final solution.

![Search Explorer](assets/screenshots/search-explorer.webp)

### Adversarial traffic

The delivery agent maximizes negative estimated cost while the traffic agent attempts to increase cost through temporary congestion penalties. Select Minimax or Alpha-Beta and adjust search depth. A cycle-breaking fallback makes the controller hybrid rather than pure Minimax; dynamic optimality is not guaranteed.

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

All 110 benchmark runs completed successfully. The static optimal cost of 221 was cross-checked with UCS and enumeration of all 120 delivery permutations. A* H2 expanded 352 states versus 7,118 for UCS (about 95% fewer). At depth six, Alpha-Beta reduced searched nodes by 68.36% in the recorded adversarial benchmark. These are results for the supplied environment, not universal performance guarantees. Timings vary by machine.

![Benchmark dashboard](assets/screenshots/performance-dashboard.webp)

Explore the [live interactive dashboard](https://seif-abouelkhair.github.io/AI-Delivery-Route-Optimizer/) hosted on GitHub Pages, or open [phase2_dashboard.html](phase2_dashboard.html) locally. Raw results: [all runs](phase2_all_runs.csv), [comparison](phase2_comparison.csv), [local search](local_search_results.csv), [traffic](traffic_results.csv).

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

## Reproduce results

```powershell
python test_heuristics.py
python test_informed.py
python test_local_search.py
python autopilot.py
python human_vs_ai.py
python minimax.py
python traffic_controller.py
python search_trace.py
python benchmark.py
python plot_comparison.py
python plot_convergence.py
```

## Build and deployment

GitHub Actions runs automated algorithm checks. The Windows executable is built locally with PyInstaller and published manually as a GitHub release asset. The interactive Plotly dashboard is published through GitHub Pages from `main` / `docs`.

### Rebuild the Windows executable

From the repository root in PowerShell:

```powershell
python -m venv .buildvenv
.\.buildvenv\Scripts\python.exe -m pip install -r requirements.txt
.\.buildvenv\Scripts\python.exe -m pip install pyinstaller
.\.buildvenv\Scripts\python.exe -m PyInstaller --noconfirm --clean --onefile --windowed --add-data "phase2_dashboard.html;." --name "AI-Delivery-Route-Optimizer" final_game.py
```

The executable is generated at `dist/AI-Delivery-Route-Optimizer.exe`. The build includes the HTML dashboard. The build environment and generated executable are excluded from source control.

### Update the live dashboard

After regenerating `phase2_dashboard.html`, copy it to `docs/index.html`, commit the updated file and push to `main`. GitHub Pages publishes the updated dashboard.

## Limitations

This is a simulated single-vehicle routing problem, not a real-world navigation system. The static model excludes capacity constraints, delivery time windows and changing traffic. Local search and finite-depth adversarial planning do not guarantee globally optimal solutions. Benchmark results describe one fixed city instance and are not universal performance rankings.

## Engineering contributions

**[Seif Ahmed Abouelkhair](https://github.com/Seif-Abouelkhair)** — AI/ML engineering portfolio

- Designed the weighted graph and delivery-state search model.
- Implemented search and optimization algorithms, heuristic validation and reproducible benchmarking.
- Built the interactive simulator, search playback, human-route comparison and adversarial traffic controller.
- Developed visual analytics and automated correctness checks.
- Configured GitHub Actions CI, packaged the standalone Windows application and published the interactive dashboard through GitHub Pages.

The project originated in a university team submission; the implementation contributions described above reflect the developer's account of his individual work.
