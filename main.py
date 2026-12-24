import math
import webbrowser

from pathlib import Path

import pygame

from traffic_game import TrafficGame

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
    RED
)


# ============================================================
# CONFIGURATION
# ============================================================

PROJECT_DIR = Path(__file__).resolve().parent

DASHBOARD_FILE = (
    PROJECT_DIR / "phase2_dashboard.html"
)

MENU_BACKGROUND = (10, 17, 29)

MENU_CARD = (23, 37, 54)

MENU_HOVER = (34, 52, 73)

MENU_BORDER = (45, 63, 83)

CYAN = (56, 189, 248)

PURPLE = (167, 139, 250)

FPS = 60


# ============================================================
# MAIN APPLICATION
# ============================================================

class DeliveryApplication(TrafficGame):

    def __init__(self):

        self.screen_state = "MENU"

        self.menu_time = 0.0

        self.menu_message = ""

        self.running = True

        super().__init__()

        pygame.display.set_caption(
            "AI DELIVERY | Route Optimizer"
        )

        self.menu_fonts = {

            size: pygame.font.SysFont(
                "Segoe UI",
                size,
                bold=True
            )

            for size in (
                14, 16, 18, 20,
                24, 28, 36, 48, 64
            )
        }

        self.menu_background = (
            self.create_menu_background()
        )


    # ========================================================
    # MENU TEXT
    # ========================================================

    def menu_text(
        self,
        value,
        x,
        y,
        size=20,
        color=WHITE,
        center=False
    ):

        image = self.menu_fonts[size].render(
            str(value),
            True,
            color
        )

        if center:

            rect = image.get_rect(
                midtop=(x, y)
            )

        else:

            rect = image.get_rect(
                topleft=(x, y)
            )

        self.canvas.blit(image, rect)


    # ========================================================
    # SCALED MOUSE POSITION
    # ========================================================

    def menu_mouse(self):

        mouse_x, mouse_y = (
            pygame.mouse.get_pos()
        )

        screen_w, screen_h = (
            self.screen.get_size()
        )

        return (

            mouse_x * W / screen_w,

            mouse_y * H / screen_h
        )


    # ========================================================
    # CREATE BACKGROUND
    # ========================================================

    def create_menu_background(self):

        surface = pygame.Surface(
            (W, H)
        )

        surface.fill(
            MENU_BACKGROUND
        )

        # Vertical gradient.

        for y in range(H):

            factor = y / H

            color = (

                int(10 + 8 * factor),

                int(17 + 12 * factor),

                int(29 + 18 * factor)
            )

            pygame.draw.line(
                surface,
                color,
                (0, y),
                (W, y)
            )

        # Decorative grid.

        spacing = 48

        for x in range(0, W, spacing):

            pygame.draw.line(
                surface,
                (20, 31, 46),
                (x, 0),
                (x, H)
            )

        for y in range(0, H, spacing):

            pygame.draw.line(
                surface,
                (20, 31, 46),
                (0, y),
                (W, y)
            )

        return surface


    # ========================================================
    # MENU CARD
    # ========================================================

    def menu_card(
        self,
        bounds,
        number,
        heading,
        description,
        accent,
        action
    ):

        rect = pygame.Rect(bounds)

        hovered = rect.collidepoint(
            self.menu_mouse()
        )

        background = (
            MENU_HOVER
            if hovered
            else MENU_CARD
        )

        pygame.draw.rect(
            self.canvas,
            background,
            rect,
            border_radius=12
        )

        pygame.draw.rect(
            self.canvas,
            accent if hovered else MENU_BORDER,
            rect,
            width=2 if hovered else 1,
            border_radius=12
        )

        # Accent line.

        pygame.draw.rect(
            self.canvas,
            accent,
            (
                rect.x + 8,
                rect.y + 12,
                4,
                rect.height - 24
            ),
            border_radius=2
        )

        # Number indicator.

        pygame.draw.circle(
            self.canvas,
            (15, 25, 39),
            (
                rect.x + 43,
                rect.centery
            ),
            23
        )

        self.menu_text(
            number,
            rect.x + 43,
            rect.centery - 12,
            20,
            accent,
            center=True
        )

        # Heading and description.

        self.menu_text(
            heading,
            rect.x + 82,
            rect.y + 13,
            24,
            accent if hovered else WHITE
        )

        self.menu_text(
            description,
            rect.x + 82,
            rect.y + 46,
            14,
            MUTED
        )

        # Arrow indicator.

        arrow_x = rect.right - 30

        arrow_y = rect.centery

        pygame.draw.lines(
            self.canvas,
            accent if hovered else MUTED,
            False,
            [
                (arrow_x - 5, arrow_y - 7),
                (arrow_x + 2, arrow_y),
                (arrow_x - 5, arrow_y + 7)
            ],
            3
        )

        self.buttons.append(
            (rect, action)
        )


    # ========================================================
    # SMALL MENU BUTTON
    # ========================================================

    def small_menu_button(
        self,
        bounds,
        label,
        action,
        color=WHITE
    ):

        rect = pygame.Rect(bounds)

        hovered = rect.collidepoint(
            self.menu_mouse()
        )

        pygame.draw.rect(
            self.canvas,
            MENU_HOVER if hovered else MENU_CARD,
            rect,
            border_radius=8
        )

        pygame.draw.rect(
            self.canvas,
            color if hovered else MENU_BORDER,
            rect,
            width=1,
            border_radius=8
        )

        self.menu_text(
            label,
            rect.centerx,
            rect.centery - 11,
            18,
            color,
            center=True
        )

        self.buttons.append(
            (rect, action)
        )


    # ========================================================
    # ANIMATED CITY PREVIEW
    # ========================================================

    def draw_city_preview(self):

        preview_rect = pygame.Rect(
            755, 220, 420, 420
        )

        pygame.draw.rect(
            self.canvas,
            (17, 30, 43),
            preview_rect,
            border_radius=15
        )

        pygame.draw.rect(
            self.canvas,
            MENU_BORDER,
            preview_rect,
            width=1,
            border_radius=15
        )

        origin_x = 785

        origin_y = 250

        spacing = 45

        grid_size = 9

        # Draw decorative buildings.

        building_colors = (

            (48, 68, 81),

            (57, 78, 89),

            (66, 84, 96)
        )

        for row in range(grid_size - 1):

            for col in range(grid_size - 1):

                x = origin_x + col * spacing

                y = origin_y + row * spacing

                color = building_colors[
                    (row + col * 3) % 3
                ]

                pygame.draw.rect(
                    self.canvas,
                    color,
                    (
                        x + 8,
                        y + 8,
                        spacing - 16,
                        spacing - 16
                    ),
                    border_radius=3
                )

        # Draw roads.

        for i in range(grid_size):

            x = origin_x + i * spacing

            y = origin_y + i * spacing

            pygame.draw.line(
                self.canvas,
                (45, 57, 71),
                (x, origin_y),
                (
                    x,
                    origin_y
                    + (grid_size - 1) * spacing
                ),
                9
            )

            pygame.draw.line(
                self.canvas,
                (45, 57, 71),
                (origin_x, y),
                (
                    origin_x
                    + (grid_size - 1) * spacing,
                    y
                ),
                9
            )

        # Decorative animated route.

        route = [

            (0, 0),

            (3, 0),

            (3, 3),

            (6, 3),

            (6, 6),

            (8, 6),

            (8, 8),

            (2, 8),

            (2, 5),

            (0, 5),

            (0, 0)
        ]

        points = [

            pygame.Vector2(

                origin_x + col * spacing,

                origin_y + row * spacing
            )

            for col, row in route
        ]

        pygame.draw.lines(
            self.canvas,
            (25, 76, 96),
            False,
            points,
            8
        )

        pygame.draw.lines(
            self.canvas,
            CYAN,
            False,
            points,
            3
        )

        # Draw delivery destinations.

        destinations = [

            (3, 0),

            (6, 3),

            (8, 8),

            (2, 8),

            (0, 5)
        ]

        for i, (col, row) in enumerate(
            destinations,
            start=1
        ):

            x = origin_x + col * spacing

            y = origin_y + row * spacing

            pygame.draw.circle(
                self.canvas,
                (80, 65, 25),
                (x, y),
                13
            )

            pygame.draw.circle(
                self.canvas,
                GOLD,
                (x, y),
                9
            )

            self.menu_text(
                i,
                x,
                y - 9,
                14,
                MENU_BACKGROUND,
                center=True
            )

        # Warehouse.

        pygame.draw.rect(
            self.canvas,
            CYAN,
            (
                origin_x - 10,
                origin_y - 10,
                20,
                20
            ),
            border_radius=4
        )

        self.menu_text(
            "W",
            origin_x,
            origin_y - 9,
            14,
            MENU_BACKGROUND,
            center=True
        )

        # Calculate motorcycle position along route.

        lengths = [

            points[i].distance_to(
                points[i + 1]
            )

            for i in range(len(points) - 1)
        ]

        total_length = sum(lengths)

        distance = (

            self.menu_time * 95

        ) % total_length

        position = points[0]

        direction = pygame.Vector2(1, 0)

        for i, length in enumerate(lengths):

            if distance <= length:

                direction = (

                    points[i + 1]
                    - points[i]

                ).normalize()

                position = (

                    points[i]

                    + direction * distance
                )

                break

            distance -= length

        # Draw animated motorcycle.

        pulse = (

            15 + int(
                3 * math.sin(
                    self.menu_time * 5
                )
            )
        )

        pygame.draw.circle(
            self.canvas,
            (30, 90, 105),
            position,
            pulse
        )

        bike = pygame.Surface(
            (32, 18),
            pygame.SRCALPHA
        )

        pygame.draw.rect(
            bike,
            (8, 15, 23),
            (0, 5, 10, 8),
            border_radius=3
        )

        pygame.draw.rect(
            bike,
            (8, 15, 23),
            (22, 5, 10, 8),
            border_radius=3
        )

        pygame.draw.rect(
            bike,
            GREEN,
            (7, 3, 18, 12),
            border_radius=5
        )

        pygame.draw.circle(
            bike,
            WHITE,
            (17, 9),
            4
        )

        pygame.draw.circle(
            bike,
            GOLD,
            (28, 9),
            3
        )

        angle = -math.degrees(
            math.atan2(
                direction.y,
                direction.x
            )
        )

        rotated = pygame.transform.rotate(
            bike,
            angle
        )

        self.canvas.blit(
            rotated,
            rotated.get_rect(
                center=position
            )
        )

        self.menu_text(
            "INTELLIGENT ROUTE SIMULATION",
            965,
            655,
            16,
            MUTED,
            center=True
        )


    # ========================================================
    # START MANUAL GAME
    # ========================================================

    def launch_manual(self):

        self.reset()

        self.screen_state = "GAME"

        self.message = (
            "Manual mode - complete all deliveries"
        )


    # ========================================================
    # START AI AUTOPILOT
    # ========================================================

    def launch_autopilot(self):

        self.reset()

        self.screen_state = "GAME"

        self.message = (
            "Select an AI algorithm and press SPACE"
        )


    # ========================================================
    # START ADVERSARIAL TRAFFIC
    # ========================================================

    def launch_adversarial(self):

        self.screen_state = "GAME"

        self.open_traffic_menu()


    # ========================================================
    # OPEN PERFORMANCE DASHBOARD
    # ========================================================

    def open_dashboard(self):

        if not DASHBOARD_FILE.exists():

            self.menu_message = (
                "Dashboard missing. "
                "Run python plot_comparison.py"
            )

            return

        try:

            opened = webbrowser.open(
                DASHBOARD_FILE.as_uri()
            )

            if opened:

                self.menu_message = (
                    "Performance dashboard opened"
                )

            else:

                self.menu_message = (
                    "Could not open the browser"
                )

        except Exception as exc:

            self.menu_message = str(exc)


    # ========================================================
    # ABOUT PROJECT
    # ========================================================

    def open_about(self):

        self.screen_state = "ABOUT"


    # ========================================================
    # RETURN TO MAIN MENU
    # ========================================================

    def return_to_menu(self):

        self.reset()

        self.screen_state = "MENU"

        self.menu_message = ""


    # ========================================================
    # EXIT APPLICATION
    # ========================================================

    def exit_application(self):

        self.running = False


    # ========================================================
    # DRAW MAIN MENU
    # ========================================================

    def draw_main_menu(self):

        self.buttons.clear()

        self.canvas.blit(
            self.menu_background,
            (0, 0)
        )

        # Header.

        self.menu_text(
            "AI DELIVERY",
            65,
            42,
            64,
            CYAN
        )

        self.menu_text(
            "ROUTE OPTIMIZER",
            69,
            119,
            36,
            WHITE
        )

        self.menu_text(
            "PHASE II  /  INTELLIGENT TRANSPORTATION",
            70,
            171,
            16,
            MUTED
        )

        # Project status.

        pygame.draw.circle(
            self.canvas,
            GREEN,
            (980, 65),
            5
        )

        self.menu_text(
            "SYSTEM ONLINE",
            995,
            54,
            16,
            GREEN
        )

        # Main menu options.

        self.menu_card(

            (65, 230, 650, 86),

            "01",

            "MANUAL / HUMAN VS AI",

            "Drive and discover your closest AI algorithm.",

            GREEN,

            self.launch_manual
        )

        self.menu_card(

            (65, 330, 650, 86),

            "02",

            "AI AUTOPILOT",

            "Explore nine algorithms and eleven configurations.",

            CYAN,

            self.launch_autopilot
        )

        self.menu_card(

            (65, 430, 650, 86),

            "03",

            "ADVERSARIAL TRAFFIC",

            "Minimax and Alpha-Beta pruning.",

            RED,

            self.launch_adversarial
        )

        self.menu_card(

            (65, 530, 650, 86),

            "04",

            "PERFORMANCE DASHBOARD",

            "View benchmark experiments and comparisons.",

            GOLD,

            self.open_dashboard
        )

        # Secondary options.

        self.small_menu_button(

            (65, 638, 315, 48),

            "ABOUT PROJECT",

            self.open_about,

            PURPLE
        )

        self.small_menu_button(

            (400, 638, 315, 48),

            "EXIT GAME",

            self.exit_application,

            RED
        )

        # Decorative city.

        self.draw_city_preview()

        # Footer.

        pygame.draw.line(
            self.canvas,
            MENU_BORDER,
            (65, 725),
            (1175, 725),
            1
        )

        self.menu_text(
            "ZEWAIL CITY",
            65,
            746,
            24,
            WHITE
        )

        self.menu_text(
            "Data Science and Artificial Intelligence",
            65,
            781,
            14,
            MUTED
        )

        self.menu_text(
            "9 Search Algorithms | 2 Heuristics",
            800,
            750,
            16,
            CYAN
        )

        self.menu_text(
            "Human vs AI | Adversarial Search",
            800,
            778,
            14,
            MUTED
        )

        if self.menu_message:

            self.menu_text(
                self.menu_message,
                W // 2,
                698,
                14,
                GOLD,
                center=True
            )


    # ========================================================
    # DRAW ABOUT PAGE
    # ========================================================

    def draw_about(self):

        self.buttons.clear()

        self.canvas.blit(
            self.menu_background,
            (0, 0)
        )

        self.menu_text(
            "ABOUT THE PROJECT",
            W // 2,
            45,
            48,
            CYAN,
            center=True
        )

        self.menu_text(
            "AI Delivery Route Optimizer - Phase II",
            W // 2,
            110,
            24,
            WHITE,
            center=True
        )

        sections = [

            (
                "01  UNINFORMED SEARCH",
                "BFS, DFS, UCS and IDS",
                GREEN
            ),

            (
                "02  INFORMED SEARCH",
                "Greedy Best-First and A* with two heuristics",
                CYAN
            ),

            (
                "03  LOCAL SEARCH",
                "Hill Climbing, Simulated Annealing and Genetic Algorithm",
                GOLD
            ),

            (
                "04  HUMAN VS ARTIFICIAL INTELLIGENCE",
                "Route, cost, delivery order and movement similarity",
                PURPLE
            ),

            (
                "05  ADVERSARIAL SEARCH",
                "Minimax and Alpha-Beta pruning with dynamic traffic",
                RED
            )
        ]

        for i, (
            heading,
            description,
            color
        ) in enumerate(sections):

            y = 175 + i * 100

            pygame.draw.rect(
                self.canvas,
                MENU_CARD,
                (150, y, 940, 85),
                border_radius=10
            )

            self.menu_text(
                heading,
                175,
                y + 12,
                24,
                color
            )

            self.menu_text(
                description,
                175,
                y + 48,
                16,
                MUTED
            )

        self.small_menu_button(

            (420, 705, 400, 50),

            "BACK TO MAIN MENU",

            self.return_to_menu,

            CYAN
        )

        self.menu_text(
            "Zewail City | Data Science and Artificial Intelligence",
            W // 2,
            790,
            16,
            MUTED,
            center=True
        )


    # ========================================================
    # PRESENT MENU FRAME
    # ========================================================

    def present_menu(self):

        pygame.transform.smoothscale(

            self.canvas,

            self.screen.get_size(),

            self.screen
        )

        pygame.display.flip()


    # ========================================================
    # HANDLE MENU EVENTS
    # ========================================================

    def handle_menu_event(self, event):

        if event.type == pygame.KEYDOWN:

            if event.key == pygame.K_ESCAPE:

                if self.screen_state == "ABOUT":

                    self.return_to_menu()

                else:

                    self.exit_application()

            elif self.screen_state == "MENU":

                shortcuts = {

                    pygame.K_1: self.launch_manual,

                    pygame.K_2: self.launch_autopilot,

                    pygame.K_3: self.launch_adversarial,

                    pygame.K_4: self.open_dashboard,

                    pygame.K_5: self.open_about
                }

                action = shortcuts.get(
                    event.key
                )

                if action is not None:

                    action()

        elif (

            event.type == pygame.MOUSEBUTTONDOWN

            and event.button == 1
        ):

            self.handle_mouse_click(
                event.pos
            )


    # ========================================================
    # HANDLE MOUSE CLICK
    # ========================================================

    def handle_mouse_click(self, position):

        screen_w, screen_h = (
            self.screen.get_size()
        )

        mouse = (

            position[0] * W / screen_w,

            position[1] * H / screen_h
        )

        for rect, action in reversed(
            self.buttons
        ):

            if rect.collidepoint(mouse):

                action()

                break


    # ========================================================
    # HANDLE GAME EVENTS
    # ========================================================

    def handle_game_event(self, event):

        if event.type == pygame.KEYDOWN:

            key = event.key

            if key in (

                pygame.K_ESCAPE,

                pygame.K_F1
            ):

                self.return_to_menu()

            elif key == pygame.K_t:

                self.open_traffic_menu()

            elif key in (

                pygame.K_r,

                pygame.K_m
            ):

                self.reset()

            elif key == pygame.K_p:

                self.toggle_pause()

            elif key == pygame.K_SPACE:

                if self.mode == "TRAFFIC":

                    if self.traffic_menu:

                        self.start_traffic()

                    else:

                        self.toggle_pause()

                else:

                    self.start_ai()

            elif key == pygame.K_TAB:

                if self.mode == "TRAFFIC":

                    self.toggle_traffic_algorithm()

                else:

                    direction = (

                        -1

                        if pygame.key.get_mods()

                        & pygame.KMOD_SHIFT

                        else 1
                    )

                    self.select(direction)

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

        elif (

            event.type == pygame.MOUSEBUTTONDOWN

            and event.button == 1
        ):

            self.handle_mouse_click(
                event.pos
            )


    # ========================================================
    # MAIN APPLICATION LOOP
    # ========================================================

    def run(self):

        clock = pygame.time.Clock()

        try:

            while self.running:

                dt = min(

                    clock.tick(FPS) / 1000.0,

                    0.05
                )

                self.menu_time += dt

                # Process events.

                for event in pygame.event.get():

                    if event.type == pygame.QUIT:

                        self.running = False

                        break

                    elif event.type == pygame.VIDEORESIZE:

                        self.screen = pygame.display.set_mode(

                            event.size,

                            pygame.RESIZABLE
                        )

                    elif self.screen_state == "GAME":

                        self.handle_game_event(
                            event
                        )

                    else:

                        self.handle_menu_event(
                            event
                        )

                if not self.running:

                    break

                # Update and render active screen.

                if self.screen_state == "MENU":

                    self.poll_references()

                    self.draw_main_menu()

                    self.present_menu()

                elif self.screen_state == "ABOUT":

                    self.poll_references()

                    self.draw_about()

                    self.present_menu()

                elif self.screen_state == "GAME":

                    self.update(dt)

                    # TrafficGame.draw() already
                    # presents the completed frame.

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

    DeliveryApplication().run()
