import pygame
from concurrent.futures import ThreadPoolExecutor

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
from human_vs_ai import HumanVsAI


# ============================================================
# HUMAN VS AI GAME
# ============================================================

class HumanGame(Game):

    def __init__(self):

        # Initialize Human vs AI attributes before
        # calling the parent constructor.

        self.analysis = None
        self.analysis_error = None
        self.analysis_started = False

        self.analysis_future = None

        self.reference_engine = None
        self.reference_future = None

        self.show_comparison = False

        self.history_saved = False

        self.analysis_pool = ThreadPoolExecutor(
            max_workers=1
        )

        # Initialize the original simulator.
        super().__init__()

        pygame.display.set_caption(
            "AI Delivery | Human vs Artificial Intelligence"
        )

        # Prepare all AI routes in the background.
        self.reference_future = (
            self.analysis_pool.submit(
                self.prepare_references
            )
        )


    # ========================================================
    # PREPARE AI REFERENCE ROUTES
    # ========================================================

    @staticmethod
    def prepare_references():

        engine = HumanVsAI(seed=42)

        engine.build_references()

        return engine


    def poll_references(self):

        if self.reference_future is None:
            return

        if not self.reference_future.done():
            return

        future = self.reference_future

        self.reference_future = None

        try:

            engine = future.result()

            # Verify that the reference city matches
            # the actual game environment.

            if (
                engine.graph != self.graph
                or engine.warehouse
                != self.problem.warehouse
                or set(engine.deliveries)
                != set(self.problem.deliveries)
            ):

                raise ValueError(
                    "Reference city differs from game city"
                )

            self.reference_engine = engine

            print(
                "\nHuman vs AI system is ready."
            )

        except Exception as exc:

            self.analysis_error = str(exc)

            print(
                "Reference generation failed:",
                exc
            )


    # ========================================================
    # RESET HUMAN ANALYSIS
    # ========================================================

    def reset(self):

        if self.analysis_future is not None:

            self.analysis_future.cancel()

        self.analysis_future = None

        self.analysis = None

        self.analysis_started = False

        self.show_comparison = False

        self.history_saved = False

        # Preserve reference generation errors.
        if (
            self.reference_engine is not None
            or self.reference_future is not None
        ):

            self.analysis_error = None

        # Reset original game.
        super().reset()


    # ========================================================
    # START HUMAN VS AI ANALYSIS
    # ========================================================

    def start_analysis(self):

        if self.analysis_started:
            return

        if self.mode != "MANUAL":
            return

        if not self.done:
            return

        if self.reference_engine is None:
            return

        self.analysis_started = True

        # Copy the route before sending it
        # to the background worker.

        human_route = list(self.route)

        human_cost = self.cost

        self.analysis_future = (
            self.analysis_pool.submit(
                self.reference_engine.analyze,
                human_route,
                human_cost
            )
        )


    # ========================================================
    # RECEIVE ANALYSIS RESULTS
    # ========================================================

    def poll_analysis(self):

        if self.analysis_future is None:
            return

        if not self.analysis_future.done():
            return

        future = self.analysis_future

        self.analysis_future = None

        try:

            self.analysis = future.result()

            self.reference_engine.print_analysis(
                self.analysis
            )

        except Exception as exc:

            self.analysis_error = str(exc)

            print("Human analysis failed:", exc)

            return

        # Save each completed manual mission once.
        if not self.history_saved:

            try:

                self.reference_engine.save_history(
                    self.analysis
                )

                self.history_saved = True

            except OSError as exc:

                print(
                    "Could not save mission history:",
                    exc
                )


    # ========================================================
    # UPDATE GAME
    # ========================================================

    def update(self, dt):

        # Run original movement and autopilot logic.
        super().update(dt)

        self.poll_references()

        # Analyze only completed manual missions.
        if self.mode == "MANUAL" and self.done:

            self.start_analysis()

            self.poll_analysis()


    # ========================================================
    # REPLAY CLOSEST AI ALGORITHM
    # ========================================================

    def replay_closest(self):

        if self.analysis is None:
            return

        algorithm = self.analysis[
            "closest_algorithm"
        ]

        self.selected = ALGORITHMS.index(
            algorithm
        )

        self.start_ai()


    # ========================================================
    # TOGGLE ROUTE COMPARISON
    # ========================================================

    def toggle_comparison(self):

        self.show_comparison = (
            not self.show_comparison
        )


    # ========================================================
    # DRAW CENTERED TEXT
    # ========================================================

    def centered_text(
        self,
        value,
        center_x,
        y,
        size=17,
        color=WHITE
    ):

        image = self.fonts[size].render(
            str(value),
            True,
            color
        )

        rect = image.get_rect(
            midtop=(center_x, y)
        )

        self.canvas.blit(image, rect)


    # ========================================================
    # DRAW FITTED TEXT
    # ========================================================

    def fitted_text(
        self,
        value,
        x,
        y,
        max_width,
        size=17,
        color=WHITE
    ):

        value = str(value)

        font = self.fonts[size]

        if font.size(value)[0] > max_width:

            while (
                value
                and font.size(
                    value + "..."
                )[0] > max_width
            ):

                value = value[:-1]

            value += "..."

        self.text(
            value,
            x,
            y,
            size,
            color
        )


    # ========================================================
    # DRAW SIMILARITY BAR
    # ========================================================

    def similarity_bar(
        self,
        x,
        y,
        width,
        height,
        value,
        color=BLUE
    ):

        value = max(
            0,
            min(100, value)
        )

        self.rect(
            (x, y, width, height),
            (49, 61, 78),
            4
        )

        filled = int(
            width * value / 100
        )

        if filled > 0:

            self.rect(
                (x, y, filled, height),
                color,
                4
            )


    # ========================================================
    # DRAW WAITING SCREEN
    # ========================================================

    def draw_analysis_waiting(self):

        self.rect(
            (90, 300, 610, 220),
            (15, 25, 40),
            14
        )

        self.centered_text(
            "MISSION COMPLETE",
            395,
            325,
            34,
            GREEN
        )

        self.centered_text(
            f"Cost: {self.cost} | "
            f"Steps: {len(self.route) - 1}",
            395,
            380,
            22
        )

        if self.analysis_error:

            self.centered_text(
                "AI analysis unavailable",
                395,
                420,
                17,
                RED
            )

            self.fitted_text(
                self.analysis_error,
                110,
                448,
                570,
                13,
                MUTED
            )

        else:

            self.centered_text(
                "Comparing your route with all AI algorithms...",
                395,
                425,
                17,
                GOLD
            )

        self.button(
            "PLAY AGAIN",
            (270, 477, 250, 30),
            self.reset
        )


    # ========================================================
    # DRAW ROUTE COMPARISON SCREEN
    # ========================================================

    def draw_route_comparison(self):

        # Draw both routes on the original city.

        best = self.analysis["best_match"]

        self.line_route(
            best["ai_route"],
            BLUE,
            7
        )

        self.line_route(
            self.route,
            GREEN,
            3
        )

        self.bike()

        # Comparison information at the top.

        self.rect(
            (75, 85, 640, 75),
            (15, 25, 40),
            10
        )

        self.centered_text(
            "HUMAN VS AI ROUTE COMPARISON",
            395,
            94,
            22
        )

        self.text(
            "GREEN: Your route",
            95,
            127,
            15,
            GREEN
        )

        self.fitted_text(
            "BLUE: " + best["algorithm"],
            375,
            127,
            320,
            15,
            BLUE
        )

        # Comparison controls.

        self.rect(
            (85, 745, 620, 72),
            (15, 25, 40),
            10
        )

        self.text(
            f"Your cost: {self.cost}   |   "
            f"AI cost: {best['ai_cost']}",
            105,
            753,
            17
        )

        self.button(
            "BACK TO RESULTS",
            (105, 781, 280, 28),
            self.toggle_comparison
        )

        self.button(
            "REPLAY AI",
            (400, 781, 285, 28),
            self.replay_closest,
            True
        )


    # ========================================================
    # DRAW HUMAN VS AI RESULTS
    # ========================================================

    def draw_human_results(self):

        analysis = self.analysis

        best = analysis["best_match"]

        # Main results panel.

        self.rect(
            (35, 90, 720, 735),
            (15, 25, 40),
            14
        )

        pygame.draw.rect(
            self.canvas,
            (49, 61, 78),
            (35, 90, 720, 735),
            width=2,
            border_radius=14
        )

        # ----------------------------------------------------
        # Header
        # ----------------------------------------------------

        self.centered_text(
            "MISSION COMPLETE",
            395,
            103,
            34,
            GREEN
        )

        self.centered_text(
            "HUMAN VS ARTIFICIAL INTELLIGENCE",
            395,
            148,
            15,
            MUTED
        )

        # ----------------------------------------------------
        # Human performance cards
        # ----------------------------------------------------

        metrics = [

            (
                "YOUR COST",
                str(self.cost),
                WHITE
            ),

            (
                "TOTAL STEPS",
                str(len(self.route) - 1),
                WHITE
            ),

            (
                "EFFICIENCY",
                f"{analysis['efficiency']:.1f}%",
                GREEN
            )
        ]

        for i, (label, value, color) in enumerate(
            metrics
        ):

            x = 55 + i * 230

            self.rect(
                (x, 177, 220, 66),
                PANEL,
                8
            )

            self.text(
                label,
                x + 12,
                183,
                13,
                MUTED
            )

            self.text(
                value,
                x + 12,
                202,
                28,
                color
            )

        # ----------------------------------------------------
        # Closest algorithm
        # ----------------------------------------------------

        self.rect(
            (55, 255, 680, 100),
            (23, 40, 59),
            10
        )

        self.text(
            "YOUR CLOSEST AI MATCH",
            70,
            264,
            13,
            MUTED
        )

        self.fitted_text(
            best["algorithm"],
            70,
            287,
            440,
            28,
            BLUE
        )

        self.text(
            f"{best['similarity']:.2f}%",
            555,
            282,
            34,
            GREEN
        )

        ties = analysis["tied_algorithms"]

        if len(ties) > 1:

            message = (
                "Tied matches: "
                + ", ".join(ties)
            )

        else:

            message = (
                "Closest route and performance match"
            )

        self.fitted_text(
            message,
            70,
            328,
            650,
            13,
            MUTED
        )

        # ----------------------------------------------------
        # Full algorithm ranking
        # ----------------------------------------------------

        self.text(
            "AI SIMILARITY RANKING",
            55,
            369,
            17
        )

        for i, item in enumerate(
            analysis["rankings"]
        ):

            y = 398 + i * 24

            color = (
                GREEN if i == 0 else BLUE
            )

            self.text(
                f"{i + 1:02d}",
                57,
                y,
                13,
                MUTED
            )

            self.fitted_text(
                item["algorithm"],
                88,
                y,
                190,
                15
            )

            self.similarity_bar(
                285,
                y + 6,
                330,
                8,
                item["similarity"],
                color
            )

            self.text(
                f"{item['similarity']:.2f}%",
                635,
                y,
                15,
                color
            )

        # ----------------------------------------------------
        # Similarity breakdown
        # ----------------------------------------------------

        pygame.draw.line(
            self.canvas,
            (49, 61, 78),
            (55, 668),
            (735, 668),
            1
        )

        self.text(
            "MATCH BREAKDOWN",
            55,
            677,
            15,
            MUTED
        )

        breakdown = [

            (
                "Route",
                best["route_similarity"]
            ),

            (
                "Cost",
                best["cost_similarity"]
            ),

            (
                "Order",
                best["delivery_similarity"]
            ),

            (
                "Steps",
                best["steps_similarity"]
            )
        ]

        for i, (label, value) in enumerate(
            breakdown
        ):

            x = 55 + i * 172

            self.text(
                label,
                x,
                700,
                13,
                MUTED
            )

            self.text(
                f"{value:.1f}%",
                x,
                718,
                22,
                WHITE
            )

        # ----------------------------------------------------
        # Action buttons
        # ----------------------------------------------------

        self.button(
            "REPLAY CLOSEST AI",
            (55, 775, 220, 34),
            self.replay_closest,
            True
        )

        self.button(
            "COMPARE ROUTES",
            (285, 775, 220, 34),
            self.toggle_comparison
        )

        self.button(
            "PLAY AGAIN",
            (515, 775, 220, 34),
            self.reset
        )


    # ========================================================
    # OVERRIDE ORIGINAL COMPLETION SCREEN
    # ========================================================

    def draw_completion(self):

        # Keep original completion screen for AI missions.

        if self.mode != "MANUAL":

            super().draw_completion()

            return

        # Show route comparison when requested.

        if (
            self.show_comparison
            and self.analysis is not None
        ):

            self.draw_route_comparison()

            return

        # Dim the city behind the results.

        overlay = pygame.Surface(
            (755, 755),
            pygame.SRCALPHA
        )

        overlay.fill(
            (5, 10, 20, 180)
        )

        self.canvas.blit(
            overlay,
            (18, 78)
        )

        # Display waiting screen or final analysis.

        if self.analysis is None:

            self.draw_analysis_waiting()

        else:

            self.draw_human_results()


    # ========================================================
    # RUN GAME
    # ========================================================

    def run(self):

        try:

            super().run()

        finally:

            self.analysis_pool.shutdown(
                wait=False,
                cancel_futures=True
            )


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":

    HumanGame().run()
