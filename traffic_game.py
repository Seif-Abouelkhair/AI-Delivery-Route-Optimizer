import pygame

from human_game import HumanGame

from simulator import (
    W,
    H,
    BG,
    PANEL,
    WHITE,
    MUTED,
    BLUE,
    GREEN,
    GOLD,
    RED,
    SPEEDS
)

from traffic_controller import TrafficController
from minimax import TRAFFIC_PENALTY


# ============================================================
# CONFIGURATION
# ============================================================

TRAFFIC_DEPTHS = (2, 4, 6, 8)

TRAFFIC_MODE = "TRAFFIC"


# ============================================================
# ADVERSARIAL TRAFFIC GAME
# ============================================================

class TrafficGame(HumanGame):

    def __init__(self):

        self.traffic = None

        self.traffic_depth_index = 1

        self.traffic_pruning = True

        self.traffic_menu = False

        self.traffic_error = None

        self.traffic_pending = None

        self.traffic_wait = 0.0

        self.traffic_finished_logged = False

        super().__init__()

        pygame.display.set_caption(
            "AI Delivery Route Optimizer | Adversarial AI"
        )


    # ========================================================
    # RESET GAME
    # ========================================================

    def reset(self):

        self.traffic = None

        self.traffic_pending = None

        self.traffic_error = None

        self.traffic_wait = 0.0

        self.traffic_menu = False

        self.traffic_finished_logged = False

        super().reset()


    # ========================================================
    # TRAFFIC CONFIGURATION
    # ========================================================

    @property
    def traffic_depth(self):

        return TRAFFIC_DEPTHS[
            self.traffic_depth_index
        ]


    @property
    def traffic_algorithm(self):

        return (
            "Alpha-Beta"
            if self.traffic_pruning
            else "Minimax"
        )


    def open_traffic_menu(self):

        self.reset()

        self.traffic_menu = True

        self.mode = TRAFFIC_MODE


    def change_traffic_depth(self, delta):

        if self.traffic is not None:
            return

        self.traffic_depth_index = (
            self.traffic_depth_index + delta
        ) % len(TRAFFIC_DEPTHS)


    def toggle_traffic_algorithm(self):

        if self.traffic is not None:
            return

        self.traffic_pruning = (
            not self.traffic_pruning
        )


    # ========================================================
    # START ADVERSARIAL MISSION
    # ========================================================

    def start_traffic(self):

        self.reset()

        try:

            controller = TrafficController(
                depth=self.traffic_depth,
                pruning=self.traffic_pruning
            )

            if (
                controller.problem.graph
                != self.graph

                or controller.problem.warehouse
                != self.problem.warehouse

                or set(controller.problem.deliveries)
                != set(self.problem.deliveries)
            ):

                raise ValueError(
                    "Traffic city differs from game city"
                )

            self.traffic = controller

            self.mode = TRAFFIC_MODE

            self.traffic_menu = False

            self.message = (
                "Adversarial mission started"
            )

            print("\n" + "=" * 65)

            print("ADVERSARIAL TRAFFIC MODE")

            print(
                "Algorithm:",
                self.traffic_algorithm
            )

            print(
                "Search depth:",
                self.traffic_depth
            )

            print("=" * 65)

        except Exception as exc:

            self.traffic_error = str(exc)

            self.mode = TRAFFIC_MODE

            self.traffic_menu = True


    # ========================================================
    # PREPARE NEXT TRAFFIC DECISION
    # ========================================================

    def prepare_traffic_move(self):

        if self.traffic is None:
            return

        if self.traffic.finished:
            return

        if self.traffic.failed:
            return

        if self.target is not None:
            return

        try:

            decision = self.traffic.step()

            if decision is None:
                return

            if decision["from_node"] != self.node:

                raise RuntimeError(
                    "Controller and motorcycle are out of sync"
                )

            destination = decision["to_node"]

            if destination not in self.graph[self.node]:

                raise RuntimeError(
                    "Controller selected an invalid road"
                )

            self.traffic_pending = decision

            self.target = destination

            direction = (
                self.xy(destination) - self.pos
            )

            if direction.length_squared() > 0:

                self.angle = direction.angle_to(
                    pygame.Vector2(0, -1)
                )

            # Display congestion briefly before movement.
            self.traffic_wait = 0.18

            if decision["fallback_used"]:

                self.message = (
                    "Cycle prevention activated"
                )

            elif decision["traffic_penalty"] > 0:

                self.message = (
                    "Congested road selected"
                )

            elif decision["congested_edge"] is not None:

                self.message = (
                    "Traffic successfully avoided"
                )

            else:

                self.message = "Road is clear"

        except Exception as exc:

            self.traffic_error = str(exc)

            self.target = None

            self.paused = True

            print(
                "Traffic decision failed:",
                exc
            )


    # ========================================================
    # ANIMATE MOTORCYCLE MOVEMENT
    # ========================================================

    def animate_traffic_move(self, dt):

        if self.target is None:
            return

        if self.traffic_pending is None:
            return

        if self.traffic_wait > 0:

            self.traffic_wait = max(
                0.0,
                self.traffic_wait - dt
            )

            return

        end = self.xy(self.target)

        delta = end - self.pos

        distance = delta.length()

        movement = SPEEDS[self.speed] * dt

        if distance > movement:

            self.pos += (
                delta.normalize() * movement
            )

            return

        # Motorcycle arrived at the next node.

        self.pos = end

        self.node = self.target

        self.target = None

        decision = self.traffic_pending

        self.traffic_pending = None

        self.route.append(self.node)

        self.cost = decision["total_cost"]

        if decision["delivery_completed"]:

            self.completed.add(self.node)

            self.delivery_order.append(self.node)

            self.message = (
                f"Package delivered: "
                f"{len(self.completed)}/"
                f"{len(self.problem.deliveries)}"
            )

        print(
            f"Step {decision['step']:03d} | "
            f"{decision['from_node']} -> "
            f"{decision['to_node']} | "
            f"Cost: {self.cost} | "
            f"Traffic: +{decision['traffic_penalty']} | "
            f"Nodes: {decision['nodes']}"
        )

        if self.traffic.finished:

            self.finish_traffic_mission()


    # ========================================================
    # MISSION COMPLETION
    # ========================================================

    def finish_traffic_mission(self):

        if self.traffic_finished_logged:
            return

        self.traffic_finished_logged = True

        result = self.traffic.summary()

        assert self.route == result["route"]

        assert self.cost == result["total_cost"]

        assert self.node == self.problem.warehouse

        assert set(self.completed) == set(
            self.problem.deliveries
        )

        self.message = (
            "Adversarial mission complete"
        )

        print("\n" + "=" * 65)

        print("ADVERSARIAL MISSION COMPLETE")

        print("=" * 65)

        for key in (
            "algorithm",
            "depth",
            "deliveries",
            "steps",
            "base_cost",
            "traffic_cost",
            "total_cost",
            "traffic_hits",
            "traffic_avoided",
            "total_nodes",
            "pruned_branches",
            "cycle_interventions"
        ):

            print(
                f"{key:<25}: {result[key]}"
            )

        print(
            f"{'Search time':<25}: "
            f"{result['search_time'] * 1000:.3f} ms"
        )

        print("=" * 65)


    # ========================================================
    # UPDATE GAME
    # ========================================================

    def update(self, dt):

        # Preserve original game modes.

        if self.mode != TRAFFIC_MODE:

            super().update(dt)

            return

        self.poll_references()

        if self.traffic_menu:
            return

        if self.traffic is None:
            return

        if self.paused:
            return

        if self.traffic_error:
            return

        # Finish the current movement first.

        if self.target is not None:

            self.animate_traffic_move(dt)

            return

        if self.traffic.finished:
            return

        if self.traffic.failed:

            self.message = (
                self.traffic.failure_reason
            )

            return

        self.prepare_traffic_move()


    # ========================================================
    # DRAW CONGESTED ROAD
    # ========================================================

    def draw_congestion(self):

        decision = self.traffic_pending

        if decision is None:
            return

        edge = decision["congested_edge"]

        if edge is not None:

            a, b = edge

            start = self.xy(a)

            end = self.xy(b)

            pygame.draw.line(
                self.canvas,
                (90, 20, 30),
                start,
                end,
                14
            )

            pygame.draw.line(
                self.canvas,
                RED,
                start,
                end,
                7
            )

            midpoint = (start + end) / 2

            self.rect(
                (
                    int(midpoint.x) - 23,
                    int(midpoint.y) - 27,
                    46,
                    20
                ),
                (120, 25, 35),
                5
            )

            self.centered_text(
                f"+{TRAFFIC_PENALTY}",
                int(midpoint.x),
                int(midpoint.y) - 26,
                13,
                WHITE
            )

        # Draw selected motorcycle movement.

        start = self.xy(
            decision["from_node"]
        )

        end = self.xy(
            decision["to_node"]
        )

        pygame.draw.line(
            self.canvas,
            BLUE,
            start,
            end,
            3
        )


    # ========================================================
    # DRAW TRAFFIC SETTINGS MENU
    # ========================================================

    def draw_traffic_menu(self):

        self.rect(
            (95, 210, 600, 420),
            (15, 25, 40),
            14
        )

        self.centered_text(
            "ADVERSARIAL TRAFFIC",
            395,
            235,
            34,
            BLUE
        )

        self.centered_text(
            "MINIMAX VS ALPHA-BETA PRUNING",
            395,
            280,
            15,
            MUTED
        )

        self.centered_text(
            "MAX: Delivery motorcycle",
            395,
            325,
            22,
            GREEN
        )

        self.centered_text(
            "MIN: Adversarial traffic",
            395,
            360,
            22,
            RED
        )

        self.button(
            self.traffic_algorithm,
            (195, 410, 400, 38),
            self.toggle_traffic_algorithm,
            True
        )

        self.button(
            "-",
            (195, 465, 60, 38),
            lambda: self.change_traffic_depth(-1)
        )

        self.centered_text(
            f"Search depth: {self.traffic_depth}",
            395,
            471,
            22
        )

        self.button(
            "+",
            (535, 465, 60, 38),
            lambda: self.change_traffic_depth(1)
        )

        self.button(
            "START ADVERSARIAL MISSION",
            (195, 520, 400, 40),
            self.start_traffic,
            True
        )

        self.button(
            "BACK TO NORMAL GAME",
            (195, 575, 400, 32),
            self.reset
        )

        if self.traffic_error:

            self.fitted_text(
                self.traffic_error,
                110,
                610,
                570,
                13,
                RED
            )


    # ========================================================
    # DRAW LIVE TRAFFIC PANEL
    # ========================================================

    def draw_traffic_panel(self):

        self.rect(
            (780, 85, 440, 745),
            PANEL,
            12
        )

        self.text(
            "ADVERSARIAL AI",
            800,
            102,
            28,
            BLUE
        )

        self.text(
            self.traffic_algorithm,
            800,
            145,
            22,
            WHITE
        )

        self.text(
            f"Search depth: {self.traffic_depth}",
            800,
            180,
            17,
            MUTED
        )

        self.rect(
            (800, 215, 400, 36),
            (25, 75, 55),
            7
        )

        self.text(
            "MAX: DELIVERY AGENT",
            815,
            223,
            17,
            GREEN
        )

        self.rect(
            (800, 260, 400, 36),
            (85, 35, 45),
            7
        )

        self.text(
            "MIN: TRAFFIC AGENT",
            815,
            268,
            17,
            RED
        )

        if self.traffic is not None:

            t = self.traffic

            pending = self.traffic_pending

            base_cost = t.base_cost

            traffic_cost = t.traffic_cost

            hits = t.traffic_hits

            avoided = t.traffic_avoided

            # Only display costs for completed movements.

            if pending is not None:

                base_cost -= pending["base_cost"]

                traffic_cost -= pending["traffic_penalty"]

                if pending["traffic_penalty"] > 0:

                    hits -= 1

                elif pending["congested_edge"] is not None:

                    avoided -= 1

            rows = [

                ("Base road cost", base_cost, WHITE),

                ("Traffic penalties", traffic_cost, RED),

                ("Total mission cost", self.cost, GOLD),

                (
                    "Movement steps",
                    len(self.route) - 1,
                    WHITE
                ),

                (
                    "Deliveries",
                    f"{len(self.completed)}/"
                    f"{len(self.problem.deliveries)}",
                    GREEN
                ),

                ("Traffic hits", hits, RED),

                ("Traffic avoided", avoided, GREEN),

                (
                    "Nodes searched",
                    f"{t.total_nodes:,}",
                    WHITE
                ),

                (
                    "Pruned branches",
                    f"{t.total_pruned:,}",
                    BLUE
                ),

                (
                    "Cycle interventions",
                    t.cycle_interventions,
                    GOLD
                ),

                (
                    "Search time",
                    f"{t.total_search_time * 1000:.1f} ms",
                    WHITE
                )
            ]

            for i, (label, value, color) in enumerate(rows):

                y = 310 + i * 27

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
                        topright=(1195, y)
                    )
                )

            last = t.last_decision

            if last is not None:

                self.fitted_text(
                    f"Utility: {last['delivery_utility']:.1f}"
                    f" | Nodes: {last['nodes']}",
                    800,
                    615,
                    400,
                    15,
                    BLUE
                )

        # Do not show mission controls in settings mode.

        if self.traffic_menu:
            return

        self.button(
            "RESUME" if self.paused else "PAUSE",
            (800, 650, 195, 36),
            self.toggle_pause
        )

        self.button(
            "RESTART",
            (1005, 650, 195, 36),
            self.start_traffic
        )

        self.button(
            "SPEED -",
            (800, 695, 125, 32),
            lambda: self.change_speed(-1)
        )

        self.centered_text(
            f"{self.speed + 1}/{len(SPEEDS)}",
            1000,
            700,
            17
        )

        self.button(
            "SPEED +",
            (1075, 695, 125, 32),
            lambda: self.change_speed(1)
        )

        self.button(
            "TRAFFIC SETTINGS",
            (800, 738, 400, 32),
            self.open_traffic_menu
        )

        self.button(
            "BACK TO NORMAL GAME",
            (800, 780, 400, 32),
            self.reset
        )


    # ========================================================
    # DRAW MISSION RESULTS
    # ========================================================

    def draw_traffic_completion(self):

        result = self.traffic.summary()

        self.rect(
            (65, 180, 660, 570),
            (15, 25, 40),
            14
        )

        self.centered_text(
            "MISSION COMPLETE",
            395,
            200,
            34,
            GREEN
        )

        self.centered_text(
            f"{self.traffic_algorithm} | "
            f"Depth {self.traffic_depth}",
            395,
            248,
            22,
            BLUE
        )

        rows = [

            (
                "Packages delivered",
                result["deliveries"]
            ),

            (
                "Movement steps",
                result["steps"]
            ),

            (
                "Base road cost",
                result["base_cost"]
            ),

            (
                "Traffic penalties",
                result["traffic_cost"]
            ),

            (
                "Total mission cost",
                result["total_cost"]
            ),

            (
                "Traffic avoided",
                result["traffic_avoided"]
            ),

            (
                "Nodes searched",
                f"{result['total_nodes']:,}"
            ),

            (
                "Pruned branches",
                f"{result['pruned_branches']:,}"
            ),

            (
                "Search time",
                f"{result['search_time'] * 1000:.2f} ms"
            ),

            (
                "Static reference gap",
                f"{result['static_reference_gap']:.2f}%"
            )
        ]

        for i, (label, value) in enumerate(rows):

            y = 290 + i * 32

            self.text(
                label,
                95,
                y,
                17,
                MUTED
            )

            image = self.fonts[17].render(
                str(value),
                True,
                WHITE
            )

            self.canvas.blit(
                image,
                image.get_rect(
                    topright=(695, y)
                )
            )

        self.button(
            "PLAY AGAIN",
            (95, 675, 290, 40),
            self.start_traffic,
            True
        )

        self.button(
            "CHANGE ALGORITHM",
            (405, 675, 290, 40),
            self.open_traffic_menu
        )


    # ========================================================
    # OVERRIDE NORMAL COMPLETION SCREEN
    # ========================================================

    def draw_completion(self):

        if self.mode == TRAFFIC_MODE:

            return

        super().draw_completion()


    # ========================================================
    # DRAW GAME - FLICKERING FIX
    # ========================================================

    def draw(self):

        # IMPORTANT:
        # Draw the original simulator onto the canvas
        # WITHOUT refreshing the physical display.

        super().draw(present=False)

        if self.mode != TRAFFIC_MODE:

            self.button(
                "ADVERSARIAL TRAFFIC [T]",
                (800, 812, 400, 30),
                self.open_traffic_menu,
                True
            )

        else:

            # Remove hidden original buttons.

            self.buttons.clear()

            if self.traffic_menu:

                self.draw_traffic_panel()

                # Dim the city behind the settings menu.

                overlay = pygame.Surface(
                    (755, 755),
                    pygame.SRCALPHA
                )

                overlay.fill(
                    (5, 10, 20, 160)
                )

                self.canvas.blit(
                    overlay,
                    (18, 78)
                )

                self.draw_traffic_menu()

            else:

                self.draw_congestion()

                self.bike()

                self.draw_traffic_panel()

                if (
                    self.traffic is not None
                    and self.traffic.finished
                    and self.target is None
                ):

                    self.draw_traffic_completion()

                elif self.traffic_error:

                    self.fitted_text(
                        self.traffic_error,
                        55,
                        80,
                        700,
                        15,
                        RED
                    )

                elif (
                    self.traffic is not None
                    and self.traffic.failed
                ):

                    self.centered_text(
                        "MISSION FAILED",
                        395,
                        400,
                        28,
                        RED
                    )

        # ====================================================
        # SINGLE DISPLAY REFRESH
        #
        # The entire frame is now ready.
        # Present it only once.
        # ====================================================

        pygame.transform.smoothscale(
            self.canvas,
            self.screen.get_size(),
            self.screen
        )

        pygame.display.flip()


    # ========================================================
    # MAIN EVENT LOOP
    # ========================================================

    def run(self):

        clock = pygame.time.Clock()

        running = True

        try:

            while running:

                dt = min(
                    clock.tick(60) / 1000.0,
                    0.05
                )

                for event in pygame.event.get():

                    # ----------------------------------------
                    # CLOSE WINDOW
                    # ----------------------------------------

                    if event.type == pygame.QUIT:

                        running = False

                    # ----------------------------------------
                    # WINDOW RESIZE
                    # ----------------------------------------

                    elif event.type == pygame.VIDEORESIZE:

                        self.screen = pygame.display.set_mode(
                            event.size,
                            pygame.RESIZABLE
                        )

                    # ----------------------------------------
                    # KEYBOARD INPUT
                    # ----------------------------------------

                    elif event.type == pygame.KEYDOWN:

                        if event.key == pygame.K_ESCAPE:

                            running = False

                        elif event.key == pygame.K_t:

                            self.open_traffic_menu()

                        elif event.key in (
                            pygame.K_r,
                            pygame.K_m
                        ):

                            self.reset()

                        elif event.key == pygame.K_p:

                            self.toggle_pause()

                        elif event.key == pygame.K_SPACE:

                            if self.mode == TRAFFIC_MODE:

                                if self.traffic_menu:

                                    self.start_traffic()

                                else:

                                    self.toggle_pause()

                            else:

                                self.start_ai()

                        elif event.key == pygame.K_TAB:

                            if self.mode == TRAFFIC_MODE:

                                self.toggle_traffic_algorithm()

                            else:

                                direction = (
                                    -1
                                    if pygame.key.get_mods()
                                    & pygame.KMOD_SHIFT
                                    else 1
                                )

                                self.select(direction)

                        elif event.key in (
                            pygame.K_EQUALS,
                            pygame.K_PLUS,
                            pygame.K_KP_PLUS
                        ):

                            self.change_speed(1)

                        elif event.key in (
                            pygame.K_MINUS,
                            pygame.K_KP_MINUS
                        ):

                            self.change_speed(-1)

                        elif event.key == pygame.K_v:

                            self.toggle_weights()

                        elif event.key == pygame.K_h:

                            self.toggle_plan()

                    # ----------------------------------------
                    # MOUSE INPUT
                    # ----------------------------------------

                    elif (
                        event.type == pygame.MOUSEBUTTONDOWN
                        and event.button == 1
                    ):

                        screen_w, screen_h = (
                            self.screen.get_size()
                        )

                        mouse = (
                            event.pos[0] * W / screen_w,
                            event.pos[1] * H / screen_h
                        )

                        for rect, action in reversed(
                            self.buttons
                        ):

                            if rect.collidepoint(mouse):

                                action()

                                break

                if not running:
                    break

                # Update game logic.

                self.update(dt)

                # Draw and present exactly one frame.

                self.draw()

        finally:

            self.pool.shutdown(
                wait=False,
                cancel_futures=True
            )

            self.analysis_pool.shutdown(
                wait=False,
                cancel_futures=True
            )

            pygame.quit()


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":

    TrafficGame().run()
