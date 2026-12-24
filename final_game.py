import random
import pygame

from search_explorer import SearchExplorer, EXPLORER_MODE

from simulator import (
    W,
    H,
    ROWS,
    COLS,
    BG,
    BLUE,
    GREEN,
    GOLD,
    WHITE,
    MUTED
)

from visual_effects import (
    VisualEffects,
    create_motorcycle_sprite,
    draw_headlight
)


# ============================================================
# FINAL APPLICATION
# ============================================================

class FinalGame(SearchExplorer):

    def __init__(self):

        self.effects = VisualEffects()

        self.motorcycle_sprite = None

        self.fullscreen = False

        self.windowed_size = (W, H)

        self.trail_timer = 0.0

        self.celebration_played = False

        self.effects_enabled = True

        super().__init__()

        # Scale the sprite to fit the existing road width.

        self.motorcycle_sprite = pygame.transform.smoothscale(

            create_motorcycle_sprite(),

            (28, 40)
        )

        pygame.display.set_caption(
            "AI DELIVERY | Route Optimizer - Final Edition"
        )


    # ========================================================
    # RESET
    # ========================================================

    def reset(self):

        self.effects.reset()

        self.trail_timer = 0.0

        self.celebration_played = False

        super().reset()


    # ========================================================
    # ENHANCED CITY GRAPHICS
    # ========================================================

    def make_city(self):

        # Preserve all original roads, obstacles and markings.

        surface = super().make_city()

        rng = random.Random(2026)

        roof_colors = [

            (94, 112, 128),

            (121, 135, 147),

            (145, 135, 118),

            (106, 119, 133),

            (133, 143, 150)
        ]

        for row in range(ROWS - 1):

            for col in range(COLS - 1):

                node = row * COLS + col

                position = self.xy(node)

                x = int(position.x) + 10

                y = int(position.y) + 10

                # Building block shadow.

                pygame.draw.rect(

                    surface,

                    (29, 43, 48),

                    (x, y, 30, 30),

                    border_radius=3
                )

                # Some blocks become small parks.

                if rng.random() < 0.16:

                    self.draw_park(

                        surface,

                        x,

                        y,

                        rng
                    )

                else:

                    self.draw_building(

                        surface,

                        x,

                        y,

                        rng.choice(roof_colors),

                        rng
                    )

        return surface


    # ========================================================
    # BUILDING DETAILS
    # ========================================================

    @staticmethod
    def draw_building(
        surface,
        x,
        y,
        color,
        rng
    ):

        # Main rooftop.

        pygame.draw.rect(

            surface,

            color,

            (x + 1, y + 1, 27, 27),

            border_radius=3
        )

        # Roof border.

        pygame.draw.rect(

            surface,

            (180, 190, 195),

            (x + 2, y + 2, 25, 25),

            width=1,

            border_radius=2
        )

        # Rooftop ventilation.

        pygame.draw.rect(

            surface,

            (57, 72, 86),

            (x + 8, y + 8, 12, 10),

            border_radius=2
        )

        for offset in range(3):

            pygame.draw.line(

                surface,

                (103, 120, 135),

                (x + 10, y + 10 + offset * 2),

                (x + 17, y + 10 + offset * 2),

                1
            )

        # Decorative roof lights.

        for offset in range(3):

            light_color = (

                (240, 211, 130)

                if rng.random() < 0.5

                else (75, 92, 108)
            )

            pygame.draw.rect(

                surface,

                light_color,

                (x + 5 + offset * 8, y + 22, 4, 3),

                border_radius=1
            )


    # ========================================================
    # PARK DETAILS
    # ========================================================

    @staticmethod
    def draw_park(
        surface,
        x,
        y,
        rng
    ):

        pygame.draw.rect(

            surface,

            (48, 90, 65),

            (x + 1, y + 1, 28, 28),

            border_radius=4
        )

        # Walking paths.

        pygame.draw.line(

            surface,

            (145, 147, 125),

            (x + 14, y + 2),

            (x + 14, y + 27),

            3
        )

        pygame.draw.line(

            surface,

            (145, 147, 125),

            (x + 2, y + 14),

            (x + 27, y + 14),

            3
        )

        # Trees.

        for dx, dy in (

            (7, 7),

            (22, 7),

            (7, 22),

            (22, 22)
        ):

            radius = rng.randint(4, 5)

            pygame.draw.circle(

                surface,

                (25, 58, 40),

                (x + dx + 1, y + dy + 2),

                radius
            )

            pygame.draw.circle(

                surface,

                (66, 140, 80),

                (x + dx, y + dy),

                radius
            )

            pygame.draw.circle(

                surface,

                (100, 170, 100),

                (x + dx - 1, y + dy - 1),

                2
            )


    # ========================================================
    # ANIMATED DELIVERY DESTINATIONS
    # ========================================================

    def draw_destination_effects(self):

        if not self.effects_enabled:

            return

        if self.mode == EXPLORER_MODE:

            return

        for index, node in enumerate(

            self.problem.deliveries
        ):

            color = (

                GREEN

                if node in self.completed

                else GOLD
            )

            self.effects.draw_destination_glow(

                self.canvas,

                self.xy(node),

                color=color,

                offset=index * 0.8
            )

        # Warehouse glow.

        warehouse_color = (

            GREEN

            if len(self.completed)
            == len(self.problem.deliveries)

            else BLUE
        )

        self.effects.draw_destination_glow(

            self.canvas,

            self.xy(self.problem.warehouse),

            color=warehouse_color
        )


    # ========================================================
    # ENHANCED MOTORCYCLE
    # ========================================================

    def bike(self):

        # Fallback during parent initialization.

        if self.motorcycle_sprite is None:

            super().bike()

            return

        if self.effects_enabled:

            draw_headlight(

                self.canvas,

                self.pos,

                self.angle
            )

        rotated = pygame.transform.rotate(

            self.motorcycle_sprite,

            self.angle
        )

        self.canvas.blit(

            rotated,

            rotated.get_rect(

                center=self.pos
            )
        )


    # ========================================================
    # DELIVERY AND MOVEMENT EFFECTS
    # ========================================================

    def update(self, dt):

        previous_position = pygame.Vector2(
            self.pos
        )

        previous_deliveries = set(
            self.completed
        )

        # Original application update.
        # All movement and AI decisions remain unchanged.

        super().update(dt)

        self.effects.update(dt)

        if self.mode not in (

            "MANUAL",

            "AI",

            "TRAFFIC"
        ):

            return

        if not self.effects_enabled:

            return

        # ----------------------------------------------------
        # Movement particles
        # ----------------------------------------------------

        direction = (

            self.pos - previous_position
        )

        if direction.length_squared() > 0.01:

            self.trail_timer += dt

            if self.trail_timer >= 0.035:

                self.effects.movement_trail(

                    self.pos,

                    direction
                )

                self.trail_timer = 0.0

        else:

            self.trail_timer = 0.0

        # ----------------------------------------------------
        # Newly completed deliveries
        # ----------------------------------------------------

        new_deliveries = (

            self.completed - previous_deliveries
        )

        for node in new_deliveries:

            delivery_number = (

                list(self.problem.deliveries)
                .index(node) + 1
            )

            self.effects.delivery_completed(

                self.xy(node),

                delivery_number
            )

        # ----------------------------------------------------
        # Mission completion
        # ----------------------------------------------------

        if (

            self.done

            and not self.celebration_played
        ):

            self.celebration_played = True

            self.effects.mission_completed(

                self.xy(self.problem.warehouse)
            )


    # ========================================================
    # EFFECTS TOGGLE
    # ========================================================

    def toggle_effects(self):

        self.effects_enabled = (

            not self.effects_enabled
        )

        if not self.effects_enabled:

            self.effects.reset()

        self.message = (

            "Visual effects enabled"

            if self.effects_enabled

            else "Visual effects disabled"
        )

        print(self.message)


    # ========================================================
    # FULLSCREEN
    # ========================================================

    def toggle_fullscreen(self):

        if self.fullscreen:

            self.screen = pygame.display.set_mode(

                self.windowed_size,

                pygame.RESIZABLE
            )

            self.fullscreen = False

        else:

            self.windowed_size = (

                self.screen.get_size()
            )

            self.screen = pygame.display.set_mode(

                (0, 0),

                pygame.FULLSCREEN
            )

            self.fullscreen = True


    # ========================================================
    # MAIN MENU
    # ========================================================

    def draw_main_menu(self):

        super().draw_main_menu()

        self.menu_text(

            "FINAL EDITION",

            1000,

            190,

            16,

            GOLD,

            center=True
        )

        self.menu_text(

            "F11: Fullscreen | F2: Visual effects",

            620,

            823,

            14,

            MUTED,

            center=True
        )


    # ========================================================
    # DRAW GRAPHICAL EFFECTS
    # ========================================================

    def draw_completion(self):

        # This hook runs during the original drawing
        # process, before the frame is displayed.

        if (

            self.mode != EXPLORER_MODE

            and self.effects_enabled
        ):

            self.effects.draw(

                self.canvas,

                self.fonts[15]
            )

        super().draw_completion()


    # ========================================================
    # DRAW MOTORCYCLE AND DESTINATION EFFECTS
    # ========================================================

    def bike(self):

        if self.motorcycle_sprite is None:

            super().bike()

            return

        if self.effects_enabled:

            self.draw_destination_effects()

            draw_headlight(

                self.canvas,

                self.pos,

                self.angle
            )

        rotated = pygame.transform.rotate(

            self.motorcycle_sprite,

            self.angle
        )

        self.canvas.blit(

            rotated,

            rotated.get_rect(

                center=self.pos
            )
        )

        # Render particles during normal movement.

        if (

            self.effects_enabled

            and self.mode != EXPLORER_MODE

            and not self.done
        ):

            self.effects.draw(

                self.canvas,

                self.fonts[15]
            )


    # ========================================================
    # GLOBAL KEYBOARD SHORTCUTS
    # ========================================================

    def handle_global_event(self, event):

        if event.type != pygame.KEYDOWN:

            return False

        if event.key == pygame.K_F11:

            self.toggle_fullscreen()

            return True

        if event.key == pygame.K_F2:

            self.toggle_effects()

            return True

        return False


    def handle_menu_event(self, event):

        if self.handle_global_event(event):

            return

        super().handle_menu_event(event)


    def handle_game_event(self, event):

        if self.handle_global_event(event):

            return

        super().handle_game_event(event)


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":

    FinalGame().run()
