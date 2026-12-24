import math

from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import pygame

from main import DeliveryApplication
from simulator import (
    Game,
    W,
    H,
    BG,
    PANEL,
    WHITE,
    MUTED,
    BLUE,
    GREEN,
    GOLD,
    RED
)

from benchmark import ALGORITHMS
from search_trace import SearchTraceEngine


# ============================================================
# CONFIGURATION
# ============================================================

EXPLORER_MODE = "EXPLORER"

OPTIMAL_COST = 221

PURPLE = (167, 139, 250)

CYAN = (56, 189, 248)

DARK_PANEL = (15, 25, 40)

BORDER = (49, 65, 85)

GRAPH_SPEEDS = (
    20,
    100,
    500,
    2000,
    10000
)

LOCAL_SPEEDS = (
    1,
    5,
    20,
    60,
    200
)


# ============================================================
# SEARCH EXPLORER APPLICATION
# ============================================================

class SearchExplorer(DeliveryApplication):

    def __init__(self):

        # Initialize before calling parent constructor,
        # because the parent may call reset().

        self.trace = None

        self.trace_future = None

        self.trace_error = None

        self.trace_index = 0

        self.trace_fraction = 0.0

        self.trace_playing = False

        self.trace_speed = 2

        self.trace_visits = Counter()

        self.trace_states = set()

        self.current_event = None

        self.trace_pool = ThreadPoolExecutor(
            max_workers=1
        )

        super().__init__()

        pygame.display.set_caption(
            "AI Delivery | Search Explorer"
        )


    # ========================================================
    # RESET
    # ========================================================

    def reset(self):

        if self.trace_future is not None:

            self.trace_future.cancel()

        self.trace_future = None

        self.trace = None

        self.trace_error = None

        self.trace_index = 0

        self.trace_fraction = 0.0

        self.trace_playing = False

        self.trace_visits.clear()

        self.trace_states.clear()

        self.current_event = None

        super().reset()


    # ========================================================
    # MAIN MENU INTEGRATION
    # ========================================================

    def draw_main_menu(self):

        super().draw_main_menu()

        self.small_menu_button(

            (755, 685, 420, 32),

            "LIVE SEARCH EXPLORER [6]",

            self.open_explorer,

            CYAN
        )


    def handle_menu_event(self, event):

        if (

            self.screen_state == "MENU"

            and event.type == pygame.KEYDOWN

            and event.key == pygame.K_6
        ):

            self.open_explorer()

            return

        super().handle_menu_event(event)


    # ========================================================
    # OPEN EXPLORER
    # ========================================================

    def open_explorer(self):

        self.reset()

        self.screen_state = "GAME"

        self.mode = EXPLORER_MODE

        self.message = (
            "Select an algorithm to explore"
        )


    # ========================================================
    # ALGORITHM SELECTION
    # ========================================================

    def select_explorer_algorithm(self, delta):

        if self.trace_future is not None:

            return

        self.selected = (

            self.selected + delta

        ) % len(ALGORITHMS)

        self.trace = None

        self.trace_error = None

        self.reset_playback()


    # ========================================================
    # BACKGROUND TRACE COMPUTATION
    # ========================================================

    @staticmethod
    def build_trace(
        algorithm,
        graph,
        warehouse,
        deliveries
    ):

        engine = SearchTraceEngine(seed=42)

        if (

            engine.problem.graph != graph

            or engine.problem.warehouse != warehouse

            or tuple(engine.problem.deliveries)
            != tuple(deliveries)
        ):

            raise ValueError(
                "Explorer city differs from game city"
            )

        return engine.run(algorithm)


    def start_exploration(self):

        if self.trace_future is not None:

            return

        self.trace = None

        self.trace_error = None

        self.reset_playback()

        algorithm = ALGORITHMS[self.selected]

        self.message = (
            f"Computing {algorithm} trace..."
        )

        self.trace_future = self.trace_pool.submit(

            self.build_trace,

            algorithm,

            self.graph,

            self.problem.warehouse,

            tuple(self.problem.deliveries)
        )


    def poll_trace(self):

        if self.trace_future is None:

            return

        if not self.trace_future.done():

            return

        future = self.trace_future

        self.trace_future = None

        try:

            self.trace = future.result()

            self.reset_playback()

            self.trace_playing = True

            self.message = "Exploration started"

            SearchTraceEngine.print_summary(
                self.trace
            )

        except Exception as exc:

            self.trace_error = str(exc)

            self.trace_playing = False

            self.message = "Trace computation failed"

            print(
                "Search explorer error:",
                exc
            )


    # ========================================================
    # PLAYBACK PROPERTIES
    # ========================================================

    @property
    def trace_total(self):

        if self.trace is None:

            return 0

        if self.trace["type"] == "graph_search":

            return len(
                self.trace["events"]
            )

        return len(
            self.trace["best_history"]
        )


    @property
    def trace_finished(self):

        return (

            self.trace is not None

            and self.trace_index >= self.trace_total
        )


    @property
    def trace_progress(self):

        if self.trace_total == 0:

            return 0.0

        return min(

            1.0,

            self.trace_index / self.trace_total
        )


    @property
    def is_local_search(self):

        return (

            self.trace is not None

            and self.trace["type"] == "local_search"
        )


    @property
    def playback_rate(self):

        speeds = (

            LOCAL_SPEEDS

            if self.is_local_search

            else GRAPH_SPEEDS
        )

        return speeds[self.trace_speed]


    # ========================================================
    # PLAYBACK CONTROLS
    # ========================================================

    def reset_playback(self):

        self.trace_index = 0

        self.trace_fraction = 0.0

        self.trace_playing = False

        self.trace_visits.clear()

        self.trace_states.clear()

        self.current_event = None


    def replay_exploration(self):

        if self.trace is None:

            return

        self.reset_playback()

        self.trace_playing = True


    def toggle_exploration(self):

        if self.trace_future is not None:

            return

        if self.trace is None:

            self.start_exploration()

            return

        if self.trace_finished:

            self.replay_exploration()

            return

        self.trace_playing = (
            not self.trace_playing
        )


    def change_trace_speed(self, delta):

        self.trace_speed = max(

            0,

            min(

                len(GRAPH_SPEEDS) - 1,

                self.trace_speed + delta
            )
        )


    # ========================================================
    # ADVANCE SEARCH PLAYBACK
    # ========================================================

    def advance_trace(self, amount=1):

        if self.trace is None:

            return

        end = min(

            self.trace_total,

            self.trace_index + amount
        )

        if self.trace["type"] == "graph_search":

            events = self.trace["events"]

            # Process every event, even when multiple
            # events are displayed during one frame.

            for index in range(
                self.trace_index,
                end
            ):

                event = events[index]

                self.trace_visits[event.node] += 1

                self.trace_states.add(
                    event.state
                )

                self.current_event = event

        self.trace_index = end

        if self.trace_finished:

            self.trace_playing = False

            self.message = (
                "Exploration complete"
            )


    def step_exploration(self):

        if self.trace is None:

            return

        self.trace_playing = False

        self.trace_fraction = 0.0

        self.advance_trace(1)


    def skip_exploration(self):

        if self.trace is None:

            return

        if self.trace["type"] == "graph_search":

            self.trace_visits = Counter(
                self.trace["node_visits"]
            )

            self.trace_states = set(
                self.trace["state_visits"]
            )

            if self.trace["events"]:

                self.current_event = (
                    self.trace["events"][-1]
                )

        self.trace_index = self.trace_total

        self.trace_playing = False

        self.trace_fraction = 0.0

        self.message = (
            "Exploration complete"
        )


    # ========================================================
    # UPDATE
    # ========================================================

    def update(self, dt):

        if self.mode != EXPLORER_MODE:

            super().update(dt)

            return

        self.poll_references()

        self.poll_trace()

        if not self.trace_playing:

            return

        if self.trace is None:

            return

        self.trace_fraction += (

            self.playback_rate * dt
        )

        amount = int(
            self.trace_fraction
        )

        if amount > 0:

            self.trace_fraction -= amount

            self.advance_trace(amount)


    # ========================================================
    # START MOTORCYCLE AUTOPILOT
    # ========================================================

    def drive_solution(self):

        if not self.trace_finished:

            return

        if not self.trace["found"]:

            return

        algorithm = self.trace["algorithm"]

        self.selected = ALGORITHMS.index(
            algorithm
        )

        # Reuse the original deterministic autopilot.
        # The same algorithm and seed are used.

        self.start_ai()


    # ========================================================
    # DRAW HEATMAP
    # ========================================================

    def heatmap_color(self, count):

        if count <= 1:

            return (25, 95, 125)

        strength = min(

            1.0,

            math.log2(count + 1) / 7
        )

        start = (30, 130, 175)

        end = (167, 100, 250)

        return tuple(

            int(a + (b - a) * strength)

            for a, b in zip(start, end)
        )


    def draw_search_heatmap(self):

        for node, count in self.trace_visits.items():

            position = self.xy(node)

            radius = min(

                17,

                6 + int(
                    math.log2(count + 1) * 2
                )
            )

            pygame.draw.circle(

                self.canvas,

                self.heatmap_color(count),

                position,

                radius
            )

        # Highlight the most recently expanded state.

        if (

            self.current_event is not None

            and not self.trace_finished
        ):

            position = self.xy(
                self.current_event.node
            )

            pygame.draw.circle(

                self.canvas,

                GOLD,

                position,

                19,

                3
            )

            pygame.draw.circle(

                self.canvas,

                WHITE,

                position,

                5
            )

        if self.trace_finished:

            self.line_route(

                self.trace["route"],

                GREEN,

                5
            )

        self.draw_explorer_destinations()


    # ========================================================
    # DRAW DESTINATION MARKERS
    # ========================================================

    def draw_explorer_destinations(self):

        destinations = (

            self.problem.warehouse,

            *self.problem.deliveries
        )

        mask = (

            self.current_event.delivery_mask

            if self.current_event is not None

            else 0
        )

        for index, node in enumerate(
            destinations
        ):

            position = self.xy(node)

            if index == 0:

                color = BLUE

                label = "W"

            else:

                delivered = (

                    self.trace_finished

                    or bool(
                        mask & (1 << (index - 1))
                    )
                )

                color = (

                    GREEN

                    if delivered

                    else GOLD
                )

                label = str(index)

            pygame.draw.circle(

                self.canvas,

                BG,

                position,

                13
            )

            pygame.draw.circle(

                self.canvas,

                color,

                position,

                10
            )

            image = self.fonts[13].render(

                label,

                True,

                BG
            )

            self.canvas.blit(

                image,

                image.get_rect(
                    center=position
                )
            )


    # ========================================================
    # DRAW CONVERGENCE GRAPH
    # ========================================================

    def draw_convergence(self):

        self.rect(

            (30, 85, 735, 745),

            DARK_PANEL,

            12
        )

        self.centered_text(

            "LOCAL SEARCH CONVERGENCE",

            397,

            108,

            28,

            BLUE
        )

        self.centered_text(

            self.trace["algorithm"],

            397,

            147,

            22,

            WHITE
        )

        best = self.trace["best_history"]

        current = self.trace["current_history"]

        average = self.trace["average_history"]

        worst = self.trace["worst_history"]

        count = self.trace_index

        all_values = (

            best

            + current

            + average

            + worst

            + [OPTIMAL_COST]
        )

        minimum = min(all_values)

        maximum = max(all_values)

        padding = max(

            5,

            (maximum - minimum) * 0.08
        )

        minimum -= padding

        maximum += padding

        chart = pygame.Rect(

            100,

            255,

            625,

            365
        )

        # Metric cards.

        current_best = (

            best[count - 1]

            if count > 0

            else best[0]
        )

        initial = best[0]

        improvement = (

            (initial - current_best)
            / initial * 100

            if initial > 0

            else 0
        )

        metrics = [

            ("INITIAL COST", initial, WHITE),

            ("BEST COST", current_best, GREEN),

            (
                "IMPROVEMENT",
                f"{improvement:.1f}%",
                CYAN
            )
        ]

        for i, (
            label,
            value,
            color
        ) in enumerate(metrics):

            x = 55 + i * 235

            self.rect(

                (x, 185, 220, 55),

                PANEL,

                7
            )

            self.text(

                label,

                x + 10,

                190,

                13,

                MUTED
            )

            self.text(

                value,

                x + 10,

                207,

                22,

                color
            )

        # Convert cost to screen coordinates.

        def y_position(value):

            fraction = (

                (value - minimum)

                / (maximum - minimum)
            )

            return int(

                chart.bottom

                - fraction * chart.height
            )

        # Draw horizontal grid lines.

        for i in range(6):

            value = (

                minimum

                + (maximum - minimum) * i / 5
            )

            y = y_position(value)

            pygame.draw.line(

                self.canvas,

                BORDER,

                (chart.left, y),

                (chart.right, y),

                1
            )

            self.text(

                f"{value:.0f}",

                55,

                y - 8,

                13,

                MUTED
            )

        # Draw axes.

        pygame.draw.line(

            self.canvas,

            MUTED,

            chart.topleft,

            chart.bottomleft,

            2
        )

        pygame.draw.line(

            self.canvas,

            MUTED,

            chart.bottomleft,

            chart.bottomright,

            2
        )

        # Optimal reference line.

        optimal_y = y_position(
            OPTIMAL_COST
        )

        for x in range(

            chart.left,

            chart.right,

            12
        ):

            pygame.draw.line(

                self.canvas,

                GREEN,

                (x, optimal_y),

                (
                    min(x + 7, chart.right),
                    optimal_y
                ),

                2
            )

        # Plot recorded histories.

        def draw_series(values, color, width=2):

            if not values:

                return

            visible = values[:count]

            if not visible:

                return

            denominator = max(

                1,

                len(best) - 1
            )

            points = [

                (

                    int(

                        chart.left

                        + i / denominator
                        * chart.width
                    ),

                    y_position(value)
                )

                for i, value in enumerate(
                    visible
                )
            ]

            if len(points) > 1:

                pygame.draw.lines(

                    self.canvas,

                    color,

                    False,

                    points,

                    width
                )

            pygame.draw.circle(

                self.canvas,

                color,

                points[-1],

                4
            )

        draw_series(

            worst,

            RED
        )

        draw_series(

            average,

            GOLD
        )

        draw_series(

            current,

            PURPLE
        )

        draw_series(

            best,

            BLUE,

            4
        )

        # X-axis labels.

        for i in range(5):

            x = (

                chart.left

                + chart.width * i / 4
            )

            iteration = int(

                max(0, len(best) - 1)

                * i / 4
            )

            self.centered_text(

                iteration,

                int(x),

                chart.bottom + 8,

                13,

                MUTED
            )

        axis_label = (

            "Generation"

            if self.trace["algorithm"]
            == "Genetic Algorithm"

            else "Iteration"
        )

        self.centered_text(

            axis_label,

            chart.centerx,

            650,

            17,

            MUTED
        )

        # Graph legend.

        legends = [

            ("Best so far", BLUE),

            ("Optimal: 221", GREEN)
        ]

        if current:

            legends.append(
                ("Current", PURPLE)
            )

        if average:

            legends.append(
                ("Average", GOLD)
            )

        if worst:

            legends.append(
                ("Worst", RED)
            )

        for i, (label, color) in enumerate(
            legends
        ):

            x = 65 + (i % 3) * 225

            y = 690 + (i // 3) * 28

            pygame.draw.line(

                self.canvas,

                color,

                (x, y + 8),

                (x + 22, y + 8),

                3
            )

            self.text(

                label,

                x + 30,

                y,

                15,

                WHITE
            )

        if self.trace_finished:

            self.centered_text(

                "CONVERGENCE COMPLETE",

                397,

                775,

                22,

                GREEN
            )

        else:

            self.centered_text(

                "Playing recorded optimization history",

                397,

                775,

                15,

                MUTED
            )


    # ========================================================
    # DRAW EXPLORER STATISTICS
    # ========================================================

    def draw_explorer_panel(self):

        self.rect(

            (780, 78, 440, 755),

            PANEL,

            12
        )

        self.text(

            "SEARCH EXPLORER",

            800,

            94,

            28,

            BLUE
        )

        self.text(

            "SELECT ALGORITHM",

            800,

            142,

            13,

            MUTED
        )

        self.button(

            "<",

            (800, 164, 40, 38),

            lambda: self.select_explorer_algorithm(-1)
        )

        self.button(

            ALGORITHMS[self.selected],

            (850, 164, 300, 38),

            lambda: self.select_explorer_algorithm(1),

            True
        )

        self.button(

            ">",

            (1160, 164, 40, 38),

            lambda: self.select_explorer_algorithm(1)
        )

        self.button(

            "COMPUTING TRACE..."

            if self.trace_future is not None

            else "START EXPLORATION",

            (800, 215, 400, 38),

            self.start_exploration,

            True
        )

        # Playback progress.

        self.rect(

            (800, 268, 400, 9),

            BORDER,

            4
        )

        width = int(

            400 * self.trace_progress
        )

        if width > 0:

            self.rect(

                (800, 268, width, 9),

                GREEN,

                4
            )

        self.text(

            f"Playback: {self.trace_progress * 100:.1f}%",

            800,

            285,

            15,

            MUTED
        )

        rows = []

        if self.trace is not None:

            if self.is_local_search:

                history = self.trace["best_history"]

                index = max(

                    0,

                    self.trace_index - 1
                )

                rows = [

                    (
                        "History position",
                        f"{self.trace_index}/{self.trace_total}",
                        WHITE
                    ),

                    (
                        "Initial cost",
                        history[0],
                        WHITE
                    ),

                    (
                        "Best cost so far",
                        history[index],
                        GREEN
                    ),

                    (
                        "Total evaluations",
                        self.trace["evaluations"],
                        BLUE
                    ),

                    (
                        "Total iterations",
                        self.trace["iterations"],
                        WHITE
                    ),

                    (
                        "Final solution cost",

                        self.trace["cost"]
                        if self.trace_finished
                        else "...",

                        GOLD
                    )
                ]

            else:

                event = self.current_event

                rows = [

                    (
                        "Expanded states",

                        f"{event.expanded:,}"
                        if event else "0",

                        BLUE
                    ),

                    (
                        "Generated states",

                        f"{event.generated:,}"
                        if event else "0",

                        WHITE
                    ),

                    (
                        "Unique states",

                        f"{len(self.trace_states):,}",

                        WHITE
                    ),

                    (
                        "Intersections explored",

                        len(self.trace_visits),

                        PURPLE
                    ),

                    (
                        "Current node",

                        event.node
                        if event else "-",

                        GOLD
                    ),

                    (
                        "Delivery mask",

                        format(
                            event.delivery_mask,
                            "05b"
                        )
                        if event else "00000",

                        GREEN
                    ),

                    (
                        "Final maximum frontier",

                        f"{self.trace['max_frontier']:,}"
                        if self.trace_finished
                        else "...",

                        WHITE
                    ),

                    (
                        "Final solution cost",

                        self.trace["cost"]
                        if self.trace_finished
                        else "...",

                        GOLD
                    )
                ]

        else:

            rows = [

                (
                    "Status",

                    "Computing"
                    if self.trace_future
                    else "Ready",

                    BLUE
                ),

                (
                    "Reference seed",

                    42,

                    WHITE
                ),

                (
                    "Optimal reference",

                    OPTIMAL_COST,

                    GREEN
                )
            ]

        for i, (label, value, color) in enumerate(
            rows
        ):

            y = 318 + i * 26

            self.text(

                label,

                800,

                y,

                15,

                MUTED
            )

            image = self.fonts[17].render(

                str(value),

                True,

                color
            )

            self.canvas.blit(

                image,

                image.get_rect(
                    topright=(1198, y)
                )
            )

        # Playback controls.

        self.button(

            "PAUSE"

            if self.trace_playing

            else "PLAY",

            (800, 535, 195, 34),

            self.toggle_exploration
        )

        self.button(

            "STEP",

            (1005, 535, 195, 34),

            self.step_exploration
        )

        self.button(

            "REPLAY",

            (800, 577, 195, 34),

            self.replay_exploration
        )

        self.button(

            "SKIP TO END",

            (1005, 577, 195, 34),

            self.skip_exploration
        )

        # Playback speed.

        self.button(

            "-",

            (800, 625, 45, 34),

            lambda: self.change_trace_speed(-1)
        )

        unit = (

            "samples/s"

            if self.is_local_search

            else "events/s"
        )

        self.centered_text(

            f"{self.playback_rate:,} {unit}",

            1000,

            631,

            17,

            WHITE
        )

        self.button(

            "+",

            (1155, 625, 45, 34),

            lambda: self.change_trace_speed(1)
        )

        # Solution playback.

        if self.trace_finished:

            self.button(

                "DRIVE SOLUTION",

                (800, 675, 400, 38),

                self.drive_solution,

                True
            )

        else:

            self.rect(

                (800, 675, 400, 38),

                DARK_PANEL,

                6
            )

            self.centered_text(

                "Complete exploration to drive",

                1000,

                685,

                15,

                MUTED
            )

        self.button(

            "BACK TO MAIN MENU",

            (800, 725, 400, 34),

            self.return_to_menu
        )

        self.text(

            "SPACE: Play/Pause   N: Step   S: Skip",

            800,

            775,

            13,

            MUTED
        )

        self.text(

            "TAB: Algorithm   +/-: Speed   ESC: Menu",

            800,

            796,

            13,

            MUTED
        )


    # ========================================================
    # DRAW EXPLORER SCREEN
    # ========================================================

    def draw_explorer(self):

        # Draw the original city without displaying it.
        # Preserve the single-refresh flickering fix.

        Game.draw(

            self,

            present=False
        )

        self.buttons.clear()

        # Replace the normal game header.

        self.rect(

            (0, 0, W, 77),

            BG,

            0
        )

        self.text(

            "AI SEARCH EXPLORER",

            24,

            12,

            34,

            BLUE
        )

        self.text(

            "Recorded search playback",

            475,

            30,

            15,

            MUTED
        )

        if self.trace is not None:

            if self.is_local_search:

                self.draw_convergence()

            else:

                self.draw_search_heatmap()

        elif self.trace_future is not None:

            self.rect(

                (95, 315, 600, 130),

                DARK_PANEL,

                12
            )

            self.centered_text(

                "COMPUTING SEARCH TRACE",

                395,

                337,

                28,

                BLUE
            )

            self.centered_text(

                "The original algorithm is running",

                395,

                380,

                17,

                MUTED
            )

            # Animated loading indicator.

            for i in range(5):

                phase = (

                    math.sin(

                        self.menu_time * 6

                        - i * 0.8
                    )

                    + 1
                ) / 2

                radius = 4 + int(
                    phase * 4
                )

                pygame.draw.circle(

                    self.canvas,

                    CYAN,

                    (355 + i * 20, 420),

                    radius
                )

        else:

            self.rect(

                (95, 305, 600, 155),

                DARK_PANEL,

                12
            )

            self.centered_text(

                "EXPLORE THE SEARCH PROCESS",

                395,

                325,

                28,

                BLUE
            )

            self.centered_text(

                "Select an algorithm and start exploration",

                395,

                372,

                17,

                WHITE
            )

            self.centered_text(

                "All playback data comes from actual runs",

                395,

                408,

                15,

                MUTED
            )

        if self.trace_error:

            self.rect(

                (55, 730, 690, 55),

                DARK_PANEL,

                8
            )

            self.fitted_text(

                self.trace_error,

                65,

                747,

                670,

                15,

                RED
            )

        self.draw_explorer_panel()

        # Present only the finished frame.

        pygame.transform.smoothscale(

            self.canvas,

            self.screen.get_size(),

            self.screen
        )

        pygame.display.flip()


    # ========================================================
    # DRAW OVERRIDE
    # ========================================================

    def draw(self):

        if self.mode == EXPLORER_MODE:

            self.draw_explorer()

        else:

            super().draw()


    # ========================================================
    # KEYBOARD AND MOUSE EVENTS
    # ========================================================

    def handle_game_event(self, event):

        if self.mode != EXPLORER_MODE:

            # E opens the explorer from normal game modes.

            if (

                event.type == pygame.KEYDOWN

                and event.key == pygame.K_e
            ):

                self.open_explorer()

                return

            super().handle_game_event(event)

            return

        if event.type == pygame.KEYDOWN:

            key = event.key

            if key in (

                pygame.K_ESCAPE,

                pygame.K_F1
            ):

                self.return_to_menu()

            elif key in (

                pygame.K_SPACE,

                pygame.K_p
            ):

                self.toggle_exploration()

            elif key == pygame.K_n:

                self.step_exploration()

            elif key == pygame.K_s:

                self.skip_exploration()

            elif key == pygame.K_r:

                self.replay_exploration()

            elif key == pygame.K_RETURN:

                if self.trace_finished:

                    self.drive_solution()

                else:

                    self.start_exploration()

            elif key == pygame.K_TAB:

                direction = (

                    -1

                    if pygame.key.get_mods()
                    & pygame.KMOD_SHIFT

                    else 1
                )

                self.select_explorer_algorithm(
                    direction
                )

            elif key in (

                pygame.K_EQUALS,

                pygame.K_PLUS,

                pygame.K_KP_PLUS
            ):

                self.change_trace_speed(1)

            elif key in (

                pygame.K_MINUS,

                pygame.K_KP_MINUS
            ):

                self.change_trace_speed(-1)

        elif (

            event.type == pygame.MOUSEBUTTONDOWN

            and event.button == 1
        ):

            self.handle_mouse_click(
                event.pos
            )


    # ========================================================
    # APPLICATION LOOP
    # ========================================================

    def run(self):

        try:

            super().run()

        finally:

            self.trace_pool.shutdown(

                wait=False,

                cancel_futures=True
            )


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":

    SearchExplorer().run()
