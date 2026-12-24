import math
import random
from concurrent.futures import ThreadPoolExecutor

import pygame

from city import ROWS, COLS
from autopilot import Autopilot
from benchmark import ALGORITHMS


# ============================================================
# CONFIGURATION
# ============================================================

BG = (12, 19, 31)
PANEL = (23, 34, 51)
WHITE = (235, 242, 250)
MUTED = (153, 171, 192)

BLUE = (56, 189, 248)
GREEN = (74, 222, 128)
GOLD = (251, 191, 36)
RED = (248, 113, 113)

W, H = 1240, 850

CELL = 50
ORIGIN = (45, 105)

SPEEDS = (100, 220, 440, 880, 1760)

FPS = 60

# Verified optimal cost from our benchmark.
OPTIMAL = 221


# ============================================================
# MAIN GAME CLASS
# ============================================================

class Game:

    def __init__(self):

        pygame.init()

        self.screen = pygame.display.set_mode(
            (W, H),
            pygame.RESIZABLE
        )

        pygame.display.set_caption(
            "AI Delivery | Motorcycle Simulator"
        )

        self.canvas = pygame.Surface((W, H))

        self.clock = pygame.time.Clock()

        self.fonts = {
            size: pygame.font.SysFont(
                "segoeui",
                size,
                bold=size >= 22
            )
            for size in (13, 15, 17, 22, 28, 34)
        }

        # AI environment
        self.ai = Autopilot()

        self.problem = self.ai.problem
        self.graph = self.problem.graph

        # Background route planning
        self.pool = ThreadPoolExecutor(
            max_workers=1
        )

        self.future = None

        # Default algorithm: A* with weighted MST
        self.selected = ALGORITHMS.index("A* H2")

        self.speed = 1

        self.show_weights = False
        self.show_plan = True

        self.buttons = []

        # Generate static city graphics once.
        self.city = self.make_city()

        self.reset()


    # ========================================================
    # NODE COORDINATES
    # ========================================================

    def xy(self, node):

        row, col = divmod(node, COLS)

        return pygame.Vector2(
            ORIGIN[0] + col * CELL,
            ORIGIN[1] + row * CELL
        )


    # ========================================================
    # RESET GAME
    # ========================================================

    def reset(self):

        if self.future is not None:
            self.future.cancel()

        self.future = None

        self.ai.reset()

        self.mode = "MANUAL"
        self.paused = False

        self.node = self.problem.warehouse

        self.pos = self.xy(self.node)

        self.target = None
        self.angle = 0

        self.cost = 0

        self.route = [self.node]

        self.completed = set()

        self.delivery_order = []

        self.message = (
            "Use arrows or WASD to deliver all packages."
        )


    # ========================================================
    # MISSION COMPLETION
    # ========================================================

    @property
    def done(self):

        return (
            self.target is None
            and self.node == self.problem.warehouse
            and len(self.completed)
            == len(self.problem.deliveries)
            and (
                self.mode != "AI"
                or self.ai.finished
            )
        )


    # ========================================================
    # BACKGROUND AI ROUTE PLANNING
    # ========================================================

    @staticmethod
    def plan(name, graph, warehouse, deliveries):

        ai = Autopilot()

        # Ensure both environments use the same city.
        if (
            ai.problem.graph != graph
            or ai.problem.warehouse != warehouse
            or tuple(ai.problem.deliveries)
            != tuple(deliveries)
        ):

            raise ValueError(
                "Autopilot city differs from simulator city"
            )

        if not ai.plan(name, seed=42):

            raise ValueError("No route found")

        return ai


    def start_ai(self):

        if self.mode == "PLANNING":
            return

        self.reset()

        self.mode = "PLANNING"

        name = ALGORITHMS[self.selected]

        self.message = (
            "Planning with " + name + " ..."
        )

        print("\n" + "=" * 60)
        print("AI AUTOPILOT")
        print("Selected algorithm:", name)
        print("Planning route...")

        self.future = self.pool.submit(
            self.plan,
            name,
            self.graph,
            self.problem.warehouse,
            self.problem.deliveries
        )


    def poll(self):

        if self.future is None:
            return

        if not self.future.done():
            return

        future = self.future

        self.future = None

        try:

            self.ai = future.result()

            self.mode = "AI"

            self.message = (
                "Autopilot running: "
                + self.ai.algorithm
            )

            print("Route ready.")
            print(
                "Planned cost:",
                self.ai.result["path_cost"]
            )

            print(
                "Planned steps:",
                self.ai.result["steps"]
            )

            print(
                f"Planning time: "
                f"{self.ai.planning_time * 1000:.3f} ms"
            )

        except Exception as exc:

            self.mode = "MANUAL"

            self.message = (
                "Planning failed: " + str(exc)
            )

            print(self.message)


    # ========================================================
    # MOTORCYCLE MOVEMENT
    # ========================================================

    def move(self, node):

        if self.target is not None:
            return False

        if self.done:
            return False

        if node not in self.graph[self.node]:
            return False

        self.target = node

        direction = self.xy(node) - self.pos

        self.angle = math.degrees(
            math.atan2(
                -direction.y,
                direction.x
            )
        )

        return True


    def manual(self, dr, dc):

        row, col = divmod(
            self.node,
            COLS
        )

        row += dr
        col += dc

        if (
            0 <= row < ROWS
            and 0 <= col < COLS
        ):

            self.move(row * COLS + col)


    def update(self, dt):

        self.poll()

        if (
            self.paused
            or self.done
            or self.mode == "PLANNING"
        ):
            return

        # ----------------------------------------------------
        # Select next movement
        # ----------------------------------------------------

        if self.target is None:

            if self.mode == "AI" and self.ai.active:

                next_node = self.ai.next_node()

                if not self.move(next_node):

                    self.paused = True

                    self.message = (
                        "Invalid AI movement; reset mission."
                    )

            elif self.mode == "MANUAL":

                keys = pygame.key.get_pressed()

                controls = (
                    (
                        pygame.K_UP,
                        pygame.K_w,
                        -1, 0
                    ),
                    (
                        pygame.K_DOWN,
                        pygame.K_s,
                        1, 0
                    ),
                    (
                        pygame.K_LEFT,
                        pygame.K_a,
                        0, -1
                    ),
                    (
                        pygame.K_RIGHT,
                        pygame.K_d,
                        0, 1
                    )
                )

                for key1, key2, dr, dc in controls:

                    if keys[key1] or keys[key2]:

                        self.manual(dr, dc)

                        break

        if self.target is None:
            return

        # ----------------------------------------------------
        # Smooth motorcycle animation
        # ----------------------------------------------------

        end = self.xy(self.target)

        delta = end - self.pos

        step = SPEEDS[self.speed] * dt

        if delta.length() > step:

            self.pos += (
                delta.normalize() * step
            )

            return

        # ----------------------------------------------------
        # Arrive at the next intersection
        # ----------------------------------------------------

        self.pos = end

        self.cost += self.graph[
            self.node
        ][self.target]

        self.node = self.target

        self.target = None

        self.route.append(self.node)

        # Complete delivery if necessary.
        if (
            self.node in self.problem.deliveries
            and self.node not in self.completed
        ):

            self.completed.add(self.node)

            self.delivery_order.append(
                self.node
            )

            print(
                f"Delivery completed at node "
                f"{self.node} "
                f"({len(self.completed)}/"
                f"{len(self.problem.deliveries)})"
            )

        # Notify the AI controller.
        if self.mode == "AI":

            self.ai.confirm_arrival(
                self.node
            )

        # ----------------------------------------------------
        # Mission finished
        # ----------------------------------------------------

        if self.done:

            if (
                self.mode == "AI"
                and self.cost
                != self.ai.result["path_cost"]
            ):

                self.message = (
                    "ERROR: executed cost differs "
                    "from planned cost."
                )

            else:

                self.message = (
                    "Mission complete! "
                    "All packages delivered."
                )

            print("\n" + "=" * 60)
            print(self.message)
            print("Final cost:", self.cost)
            print("Total steps:", len(self.route) - 1)
            print("Delivery order:", self.delivery_order)

            gap = (
                (self.cost - OPTIMAL)
                / OPTIMAL
                * 100
            )

            print(
                f"Optimality gap: {gap:.2f}%"
            )

            print("=" * 60)


    # ========================================================
    # DRAWING UTILITIES
    # ========================================================

    def text(
        self,
        value,
        x,
        y,
        size=17,
        color=WHITE
    ):

        image = self.fonts[size].render(
            str(value),
            True,
            color
        )

        self.canvas.blit(
            image,
            (x, y)
        )


    def rect(
        self,
        rect,
        color=PANEL,
        radius=8
    ):

        pygame.draw.rect(
            self.canvas,
            color,
            rect,
            border_radius=radius
        )


    # ========================================================
    # CITY GRAPHICS
    # ========================================================

    def make_city(self):

        surface = pygame.Surface((W, H))

        surface.fill(BG)

        # City background
        pygame.draw.rect(
            surface,
            (45, 75, 64),
            (18, 78, 755, 755),
            border_radius=12
        )

        rng = random.Random(7)

        building_colors = [
            (126, 143, 154),
            (157, 143, 123),
            (111, 130, 145),
            (143, 151, 160)
        ]

        # ----------------------------------------------------
        # Buildings
        # ----------------------------------------------------

        for row in range(ROWS - 1):

            for col in range(COLS - 1):

                x, y = self.xy(
                    row * COLS + col
                )

                x = int(x) + 10
                y = int(y) + 10

                color = rng.choice(
                    building_colors
                )

                # Building shadow
                pygame.draw.rect(
                    surface,
                    (28, 49, 44),
                    (x + 3, y + 4, 30, 30),
                    border_radius=3
                )

                # Building roof
                pygame.draw.rect(
                    surface,
                    color,
                    (x, y, 30, 30),
                    border_radius=3
                )

                # Roof highlight
                pygame.draw.rect(
                    surface,
                    (190, 201, 202),
                    (x + 4, y + 4, 22, 3),
                    border_radius=1
                )

                # Rooftop detail
                pygame.draw.rect(
                    surface,
                    (70, 87, 99),
                    (x + 7, y + 12, 15, 12),
                    border_radius=2
                )

        # ----------------------------------------------------
        # Roads
        # ----------------------------------------------------

        for a, neighbors in self.graph.items():

            for b in neighbors:

                if a >= b:
                    continue

                p = self.xy(a)
                q = self.xy(b)

                # Road border
                pygame.draw.line(
                    surface,
                    (110, 124, 130),
                    p,
                    q,
                    15
                )

                # Road surface
                pygame.draw.line(
                    surface,
                    (55, 64, 75),
                    p,
                    q,
                    11
                )

                # Dashed road markings
                direction = q - p

                for t in (0.25, 0.65):

                    pygame.draw.line(
                        surface,
                        (150, 155, 155),
                        p + direction * t,
                        p + direction * (t + 0.12),
                        1
                    )

        # ----------------------------------------------------
        # Intersections and blocked roads
        # ----------------------------------------------------

        for a in self.graph:

            pygame.draw.circle(
                surface,
                (55, 64, 75),
                self.xy(a),
                6
            )

            row, col = divmod(a, COLS)

            candidates = []

            if col + 1 < COLS:
                candidates.append(a + 1)

            if row + 1 < ROWS:
                candidates.append(a + COLS)

            for b in candidates:

                if b not in self.graph[a]:

                    p = (
                        self.xy(a)
                        + self.xy(b)
                    ) / 2

                    pygame.draw.line(
                        surface,
                        RED,
                        p + (-4, -4),
                        p + (4, 4),
                        2
                    )

                    pygame.draw.line(
                        surface,
                        RED,
                        p + (-4, 4),
                        p + (4, -4),
                        2
                    )

        return surface


    # ========================================================
    # ROUTE VISUALIZATION
    # ========================================================

    def line_route(
        self,
        route,
        color,
        width
    ):

        if len(route) > 1:

            points = [
                self.xy(node)
                for node in route
            ]

            pygame.draw.lines(
                self.canvas,
                color,
                False,
                points,
                width
            )


    # ========================================================
    # MOTORCYCLE GRAPHICS
    # ========================================================

    def bike(self):

        sprite = pygame.Surface(
            (42, 26),
            pygame.SRCALPHA
        )

        # Shadow
        pygame.draw.ellipse(
            sprite,
            (0, 0, 0, 110),
            (2, 4, 38, 21)
        )

        # Rear wheel
        pygame.draw.rect(
            sprite,
            (10, 15, 22),
            (1, 8, 10, 10),
            border_radius=4
        )

        # Front wheel
        pygame.draw.rect(
            sprite,
            (10, 15, 22),
            (31, 8, 10, 10),
            border_radius=4
        )

        # Motorcycle body
        pygame.draw.rect(
            sprite,
            BLUE,
            (8, 7, 26, 12),
            border_radius=5
        )

        # Delivery box
        pygame.draw.rect(
            sprite,
            GOLD,
            (9, 5, 10, 16),
            border_radius=2
        )

        # Driver helmet
        pygame.draw.circle(
            sprite,
            WHITE,
            (24, 13),
            6
        )

        # Handlebar
        pygame.draw.line(
            sprite,
            WHITE,
            (31, 5),
            (31, 21),
            2
        )

        # Headlight
        pygame.draw.circle(
            sprite,
            GOLD,
            (36, 13),
            3
        )

        # Rotate according to movement direction.
        image = pygame.transform.rotate(
            sprite,
            self.angle
        )

        self.canvas.blit(
            image,
            image.get_rect(
                center=self.pos
            )
        )


    # ========================================================
    # CLICKABLE BUTTONS
    # ========================================================

    def button(
        self,
        label,
        rect,
        action,
        active=False
    ):

        rect = pygame.Rect(rect)

        color = (
            (34, 79, 100)
            if active
            else (39, 53, 73)
        )

        # Mouse hover
        sw, sh = self.screen.get_size()

        mx, my = pygame.mouse.get_pos()

        mouse = (
            mx * W / sw,
            my * H / sh
        )

        if rect.collidepoint(mouse):

            color = tuple(
                min(255, value + 18)
                for value in color
            )

        self.rect(
            rect,
            color,
            6
        )

        image = self.fonts[15].render(
            label,
            True,
            WHITE
        )

        self.canvas.blit(
            image,
            image.get_rect(
                center=rect.center
            )
        )

        self.buttons.append(
            (rect, action)
        )


    # ========================================================
    # GAME CONTROLS
    # ========================================================

    def select(self, delta):

        if self.mode != "PLANNING":

            self.selected = (
                self.selected + delta
            ) % len(ALGORITHMS)


    def change_speed(self, delta):

        self.speed = max(
            0,
            min(
                len(SPEEDS) - 1,
                self.speed + delta
            )
        )


    def toggle_pause(self):

        self.paused = not self.paused


    def toggle_weights(self):

        self.show_weights = (
            not self.show_weights
        )


    def toggle_plan(self):

        self.show_plan = (
            not self.show_plan
        )


    # ========================================================
    # MAIN GAME RENDERING
    # ========================================================

    def draw(self, present=True):

        self.canvas.blit(
            self.city,
            (0, 0)
        )

        self.buttons = []

        # ----------------------------------------------------
        # Header
        # ----------------------------------------------------

        self.text(
            "AI DELIVERY",
            24, 12,
            34
        )

        self.text(
            "ROUTE OPTIMIZER  /  PHASE II",
            270, 30,
            15,
            MUTED
        )

        # ----------------------------------------------------
        # Road weights
        # ----------------------------------------------------

        if self.show_weights:

            for a, neighbors in self.graph.items():

                for b, weight in neighbors.items():

                    if a < b:

                        p = (
                            self.xy(a)
                            + self.xy(b)
                        ) / 2

                        self.text(
                            weight,
                            int(p.x) - 4,
                            int(p.y) - 9,
                            13,
                            GOLD
                        )

        # ----------------------------------------------------
        # Planned and travelled routes
        # ----------------------------------------------------

        if self.mode == "AI" and self.show_plan:

            self.line_route(
                self.ai.route,
                BLUE,
                4
            )

        self.line_route(
            self.route,
            GREEN,
            4
        )

        # ----------------------------------------------------
        # Warehouse and delivery destinations
        # ----------------------------------------------------

        destinations = (
            self.problem.warehouse,
            *self.problem.deliveries
        )

        for i, node in enumerate(destinations):

            p = self.xy(node)

            if i == 0:

                color = BLUE

            elif node in self.completed:

                color = GREEN

            else:

                color = GOLD

            pygame.draw.circle(
                self.canvas,
                BG,
                p,
                13
            )

            pygame.draw.circle(
                self.canvas,
                color,
                p,
                11
            )

            label = self.fonts[13].render(
                "W" if i == 0 else str(i),
                True,
                BG
            )

            self.canvas.blit(
                label,
                label.get_rect(center=p)
            )

        # Motorcycle
        self.bike()

        # ----------------------------------------------------
        # Mission control panel
        # ----------------------------------------------------

        self.rect(
            (790, 78, 432, 755)
        )

        self.text(
            "MISSION CONTROL",
            808, 92,
            28
        )

        mode_label = self.mode

        if self.paused:
            mode_label += " / PAUSED"

        self.text(
            mode_label,
            808, 132,
            17,
            GREEN if self.mode == "AI" else BLUE
        )

        # ----------------------------------------------------
        # Algorithm selection
        # ----------------------------------------------------

        self.text(
            "SELECT ALGORITHM",
            808, 164,
            13,
            MUTED
        )

        self.button(
            "<",
            (808, 185, 38, 36),
            lambda: self.select(-1)
        )

        self.button(
            ALGORITHMS[self.selected],
            (851, 185, 305, 36),
            lambda: self.select(1),
            True
        )

        self.button(
            ">",
            (1161, 185, 43, 36),
            lambda: self.select(1)
        )

        # ----------------------------------------------------
        # Main controls
        # ----------------------------------------------------

        self.button(
            "START AI",
            (808, 232, 194, 38),
            self.start_ai,
            True
        )

        self.button(
            "MANUAL / RESET",
            (1010, 232, 194, 38),
            self.reset
        )

        self.button(
            "RESUME" if self.paused else "PAUSE",
            (808, 278, 194, 34),
            self.toggle_pause
        )

        self.button(
            "ROAD WEIGHTS",
            (1010, 278, 194, 34),
            self.toggle_weights,
            self.show_weights
        )

        # ----------------------------------------------------
        # Animation speed
        # ----------------------------------------------------

        self.text(
            "ANIMATION SPEED",
            808, 325,
            13,
            MUTED
        )

        self.button(
            "-",
            (808, 346, 40, 32),
            lambda: self.change_speed(-1)
        )

        self.text(
            f"{SPEEDS[self.speed]} px/s",
            870, 351,
            17
        )

        self.button(
            "+",
            (1164, 346, 40, 32),
            lambda: self.change_speed(1)
        )

        # ----------------------------------------------------
        # Live mission statistics
        # ----------------------------------------------------

        self.text(
            "LIVE MISSION",
            808, 393,
            22
        )

        metrics = (
            (
                808,
                "TRAVEL COST",
                self.cost
            ),
            (
                1010,
                "STEPS",
                len(self.route) - 1
            )
        )

        for x, label, value in metrics:

            self.rect(
                (x, 428, 194, 76),
                (15, 25, 40)
            )

            self.text(
                label,
                x + 10,
                435,
                13,
                MUTED
            )

            self.text(
                value,
                x + 10,
                455,
                34
            )

        # ----------------------------------------------------
        # Delivery progress
        # ----------------------------------------------------

        self.text(
            f"Deliveries: "
            f"{len(self.completed)} / "
            f"{len(self.problem.deliveries)}",
            808, 515,
            22,
            GREEN
        )

        for i, node in enumerate(
            self.problem.deliveries
        ):

            delivered = (
                node in self.completed
            )

            self.rect(
                (808 + i * 80, 550, 72, 28),
                GREEN if delivered
                else (49, 61, 78)
            )

            self.text(
                f"D{i + 1}",
                830 + i * 80,
                554,
                15,
                BG if delivered else WHITE
            )

        # ----------------------------------------------------
        # AI statistics
        # ----------------------------------------------------

        if self.mode == "AI" and self.ai.result:

            self.text(
                f"Active: {self.ai.algorithm}",
                808, 590,
                17,
                BLUE
            )

            self.text(
                f"Planned cost: "
                f"{self.ai.result['path_cost']}   "
                f"Steps: {self.ai.result['steps']}",
                808, 614,
                17
            )

            self.text(
                f"Planning: "
                f"{self.ai.planning_time * 1000:.2f} ms",
                808, 638,
                15,
                MUTED
            )

            # Progress bar background
            self.rect(
                (808, 663, 396, 8),
                (49, 61, 78),
                4
            )

            width = int(
                396 * self.ai.progress
            )

            if width > 0:

                self.rect(
                    (808, 663, width, 8),
                    GREEN,
                    4
                )

        elif self.mode == "PLANNING":

            self.text(
                "AI is calculating the route...",
                808, 596,
                17,
                GOLD
            )

            self.text(
                "The game remains responsive.",
                808, 622,
                15,
                MUTED
            )

        else:

            self.text(
                f"Optimal reference: {OPTIMAL}",
                808, 596,
                17,
                MUTED
            )

            self.text(
                "Deliver every package, then return to W.",
                808, 622,
                15,
                MUTED
            )

        # ----------------------------------------------------
        # Route visibility button
        # ----------------------------------------------------

        self.button(
            "SHOW / HIDE AI ROUTE",
            (808, 684, 396, 32),
            self.toggle_plan,
            self.show_plan
        )

        # ----------------------------------------------------
        # Keyboard instructions
        # ----------------------------------------------------

        self.text(
            "Arrows / WASD: Drive   TAB: Algorithm",
            808, 731,
            15,
            MUTED
        )

        self.text(
            "SPACE: AI   P: Pause   R/M: Reset   +/-: Speed",
            808, 753,
            15,
            MUTED
        )

        self.text(
            self.message[:53],
            808, 788,
            15,
            GREEN if self.done else WHITE
        )

        # ----------------------------------------------------
        # Mission completion screen
        # ----------------------------------------------------

        if self.done:

            self.draw_completion()

        # Scale canvas when window is resized.
        if present:
            pygame.transform.smoothscale(
                self.canvas,
                self.screen.get_size(),
                self.screen
            )

        pygame.display.flip()


    # ========================================================
    # MISSION COMPLETION SCREEN
    # ========================================================

    def draw_completion(self):

        overlay = pygame.Surface(
            (755, 755),
            pygame.SRCALPHA
        )

        overlay.fill(
            (5, 10, 20, 145)
        )

        self.canvas.blit(
            overlay,
            (18, 78)
        )

        self.rect(
            (145, 290, 505, 245),
            (15, 25, 40),
            14
        )

        pygame.draw.rect(
            self.canvas,
            GREEN,
            (145, 290, 505, 245),
            width=2,
            border_radius=14
        )

        self.text(
            "MISSION COMPLETE",
            220, 310,
            34,
            GREEN
        )

        self.text(
            f"Cost: {self.cost}   |   "
            f"Steps: {len(self.route) - 1}",
            205, 365,
            22
        )

        gap = (
            (self.cost - OPTIMAL)
            / OPTIMAL
            * 100
        )

        self.text(
            f"Optimality gap: {gap:.2f}%",
            205, 402,
            22,
            GREEN if gap == 0 else GOLD
        )

        self.text(
            "All deliveries completed. Warehouse reached.",
            175, 442,
            15,
            MUTED
        )

        self.button(
            "PLAY AGAIN",
            (175, 480, 215, 35),
            self.reset
        )

        self.button(
            "RUN AI",
            (405, 480, 215, 35),
            self.start_ai,
            True
        )


    # ========================================================
    # MAIN GAME LOOP
    # ========================================================

    def run(self):

        running = True

        try:

            while running:

                dt = min(
                    self.clock.tick(FPS) / 1000,
                    0.05
                )

                # --------------------------------------------
                # Event handling
                # --------------------------------------------

                for event in pygame.event.get():

                    if event.type == pygame.QUIT:

                        running = False

                    elif event.type == pygame.KEYDOWN:

                        key = event.key

                        if key == pygame.K_ESCAPE:

                            running = False

                        elif key in (
                            pygame.K_r,
                            pygame.K_m
                        ):

                            self.reset()

                        elif key == pygame.K_SPACE:

                            self.start_ai()

                        elif key == pygame.K_TAB:

                            if event.mod & pygame.KMOD_SHIFT:

                                self.select(-1)

                            else:

                                self.select(1)

                        elif key == pygame.K_p:

                            self.toggle_pause()

                        elif key in (
                            pygame.K_EQUALS,
                            pygame.K_PLUS,
                            pygame.K_KP_PLUS
                        ):

                            self.change_speed(1)

                        elif key in (
                            pygame.K_MINUS,
                            pygame.K_KP_MINUS
                        ):

                            self.change_speed(-1)

                        elif key == pygame.K_v:

                            self.toggle_weights()

                        elif key == pygame.K_h:

                            self.toggle_plan()

                    # ----------------------------------------
                    # Mouse interaction
                    # ----------------------------------------

                    elif (
                        event.type
                        == pygame.MOUSEBUTTONDOWN
                        and event.button == 1
                    ):

                        sw, sh = self.screen.get_size()

                        x, y = event.pos

                        mouse = (
                            x * W / sw,
                            y * H / sh
                        )

                        for rect, action in self.buttons:

                            if rect.collidepoint(mouse):

                                action()

                                break

                if not running:
                    break

                # Update game logic.
                self.update(dt)

                # Render game.
                self.draw()

        finally:

            self.pool.shutdown(
                wait=False,
                cancel_futures=True
            )

            pygame.quit()


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":

    Game().run()
