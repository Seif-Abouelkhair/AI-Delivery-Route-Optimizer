
import pandas as pd
import plotly.graph_objects as go

from plotly.subplots import make_subplots


df = pd.read_csv("phase2_comparison.csv")

colors = [
    "#64748b",  # BFS
    "#64748b",  # DFS
    "#64748b",  # UCS
    "#64748b",  # IDS

    "#38bdf8",  # Greedy H1
    "#38bdf8",  # Greedy H2

    "#22c55e",  # A* H1
    "#22c55e",  # A* H2

    "#f59e0b",  # Hill Climbing
    "#f59e0b",  # SA
    "#f59e0b"   # GA
]

fig = make_subplots(

    rows=2,
    cols=3,

    subplot_titles=[
        "Average Route Cost",
        "Execution Time (ms)",
        "Peak Python Memory (KB)",
        "Average Steps",
        "Optimality Gap (%)",
        "Optimal Solution Rate (%)"
    ],

    horizontal_spacing=0.09,
    vertical_spacing=0.19
)

metrics = [
    ("average_cost", 1, 1),
    ("average_time_ms", 1, 2),
    ("average_memory_kb", 1, 3),
    ("average_steps", 2, 1),
    ("optimality_gap", 2, 2),
    ("optimal_rate", 2, 3)
]

for metric, row, col in metrics:

    fig.add_trace(

        go.Bar(
            x=df["algorithm"],
            y=df[metric],

            marker_color=colors,

            text=df[metric].round(2),

            textposition="auto",

            showlegend=False,

            hovertemplate=(
                "%{x}<br>"
                "Value: %{y:.3f}"
                "<extra></extra>"
            )
        ),

        row=row,
        col=col
    )


# Optimal route cost reference.
optimal = df.loc[
    df["algorithm"] == "UCS",
    "best_cost"
].iloc[0]

fig.add_hline(

    y=optimal,

    line_dash="dash",
    line_color="#4ade80",

    annotation_text=f"Optimal: {optimal}",

    row=1,
    col=1
)


fig.update_layout(

    title={
        "text": (
            "AI DELIVERY ROUTE OPTIMIZER"
            "<br><sup>Phase II | "
            "Algorithm Performance Dashboard</sup>"
        ),

        "x": 0.5
    },

    template="plotly_dark",

    paper_bgcolor="#0b1220",
    plot_bgcolor="#172235",

    font=dict(
        family="Segoe UI",
        size=12
    ),

    height=900,

    margin=dict(
        l=60,
        r=40,
        t=120,
        b=100
    )
)

fig.update_xaxes(
    tickangle=-45,
    showgrid=False
)

fig.update_yaxes(
    gridcolor="#293548"
)

# Logarithmic time axis helps compare algorithms
# with significantly different running times.
fig.update_yaxes(
    type="log",
    row=1,
    col=2
)

fig.write_html(
    "phase2_dashboard.html",
    include_plotlyjs=True
)

fig.show()

print("Dashboard generated successfully.")
