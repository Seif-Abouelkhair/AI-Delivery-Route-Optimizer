
import matplotlib.pyplot as plt

from problem import DeliveryProblem
from local_search import LocalSearchProblem

from hill_climbing import hill_climbing
from simulated_annealing import simulated_annealing
from genetic_algorithm import genetic_algorithm
from ucs import ucs


problem = DeliveryProblem()

optimal_cost = ucs(problem)["path_cost"]

hc = hill_climbing(
    LocalSearchProblem(problem),
    seed=42
)

sa = simulated_annealing(
    LocalSearchProblem(problem),
    seed=42
)

ga = genetic_algorithm(
    LocalSearchProblem(problem),
    seed=42
)

plt.style.use("dark_background")

fig, axes = plt.subplots(
    1, 3,
    figsize=(18, 6)
)

fig.patch.set_facecolor("#0b1220")

for ax in axes:

    ax.set_facecolor("#172235")
    ax.grid(alpha=0.15)

    ax.axhline(
        optimal_cost,
        color="#4ade80",
        linestyle="--",
        label="Optimal UCS cost"
    )

    ax.set_ylabel("Route cost")


# Hill Climbing
axes[0].plot(
    hc["history"],
    color="#38bdf8",
    marker="o",
    linewidth=2.5,
    label="Best cost"
)

axes[0].set_title("Hill Climbing")
axes[0].set_xlabel("Accepted improvements")


# Simulated Annealing
axes[1].plot(
    sa["current_history"],
    color="#f59e0b",
    alpha=0.45,
    label="Current cost"
)

axes[1].plot(
    sa["history"],
    color="#38bdf8",
    linewidth=2.5,
    label="Best cost"
)

axes[1].set_title("Simulated Annealing")
axes[1].set_xlabel("Iteration")


# Genetic Algorithm
axes[2].plot(
    ga["history"],
    color="#38bdf8",
    linewidth=2.5,
    label="Best cost"
)

axes[2].plot(
    ga["average_history"],
    color="#f59e0b",
    label="Population average"
)

axes[2].plot(
    ga["worst_history"],
    color="#f87171",
    alpha=0.6,
    label="Population worst"
)

axes[2].set_title("Genetic Algorithm")
axes[2].set_xlabel("Generation")


for ax in axes:
    ax.legend(fontsize=9)


fig.suptitle(
    "AI DELIVERY ROUTE OPTIMIZER | LOCAL SEARCH",
    fontsize=19,
    fontweight="bold"
)

plt.tight_layout(rect=[0, 0, 1, 0.92])

plt.savefig(
    "local_search_convergence.png",
    dpi=200,
    facecolor=fig.get_facecolor(),
    bbox_inches="tight"
)

plt.show()
