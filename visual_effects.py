import math
import random
import pygame


# ============================================================
# COLORS
# ============================================================

CYAN = (56, 189, 248)
GREEN = (74, 222, 128)
GOLD = (251, 191, 36)
WHITE = (235, 242, 250)
DARK = (12, 19, 31)


# ============================================================
# PARTICLE
# ============================================================

class Particle:

    def __init__(
        self,
        position,
        velocity,
        color,
        lifetime,
        radius
    ):

        self.position = pygame.Vector2(position)
        self.velocity = pygame.Vector2(velocity)

        self.color = color
        self.lifetime = lifetime
        self.max_lifetime = lifetime
        self.radius = radius

    @property
    def alive(self):

        return self.lifetime > 0

    def update(self, dt):

        self.lifetime -= dt
        self.position += self.velocity * dt

        self.velocity *= math.exp(-2 * dt)

    def draw(self, surface):

        if not self.alive:
            return

        fraction = max(
            0,
            self.lifetime / self.max_lifetime
        )

        radius = max(
            1,
            int(self.radius * fraction)
        )

        alpha = int(255 * fraction)

        image = pygame.Surface(
            (radius * 2 + 2, radius * 2 + 2),
            pygame.SRCALPHA
        )

        pygame.draw.circle(
            image,
            (*self.color, alpha),
            (radius + 1, radius + 1),
            radius
        )

        surface.blit(
            image,
            image.get_rect(center=self.position)
        )


# ============================================================
# FLOATING TEXT
# ============================================================

class FloatingText:

    def __init__(
        self,
        text,
        position,
        color=GREEN,
        lifetime=1.5
    ):

        self.text = text
        self.position = pygame.Vector2(position)

        self.color = color
        self.lifetime = lifetime
        self.max_lifetime = lifetime

    @property
    def alive(self):

        return self.lifetime > 0

    def update(self, dt):

        self.lifetime -= dt
        self.position.y -= 35 * dt

    def draw(self, surface, font):

        if not self.alive:
            return

        image = font.render(
            self.text,
            True,
            self.color
        )

        alpha = int(
            255 * max(
                0,
                self.lifetime / self.max_lifetime
            )
        )

        image.set_alpha(alpha)

        surface.blit(
            image,
            image.get_rect(center=self.position)
        )


# ============================================================
# VISUAL EFFECTS MANAGER
# ============================================================

class VisualEffects:

    def __init__(self):

        self.particles = []
        self.floating_texts = []

        self.time = 0.0

        # Independent random generator.
        # Does not affect algorithm random seeds.

        self.rng = random.Random(2026)

    def reset(self):

        self.particles.clear()
        self.floating_texts.clear()

        self.time = 0.0

    def update(self, dt):

        self.time += dt

        for particle in self.particles:

            particle.update(dt)

        for text in self.floating_texts:

            text.update(dt)

        self.particles = [
            p for p in self.particles
            if p.alive
        ]

        self.floating_texts = [
            t for t in self.floating_texts
            if t.alive
        ]

    # ========================================================
    # PARTICLE BURST
    # ========================================================

    def burst(
        self,
        position,
        color=GREEN,
        count=30,
        speed=110
    ):

        for _ in range(count):

            angle = self.rng.uniform(
                0,
                math.tau
            )

            magnitude = self.rng.uniform(
                speed * 0.3,
                speed
            )

            velocity = pygame.Vector2(

                math.cos(angle) * magnitude,

                math.sin(angle) * magnitude
            )

            self.particles.append(

                Particle(

                    position=position,

                    velocity=velocity,

                    color=color,

                    lifetime=self.rng.uniform(
                        0.4,
                        1.1
                    ),

                    radius=self.rng.randint(
                        2,
                        5
                    )
                )
            )

    # ========================================================
    # DELIVERY COMPLETED
    # ========================================================

    def delivery_completed(
        self,
        position,
        delivery_number
    ):

        self.burst(

            position,

            GREEN,

            count=35,

            speed=125
        )

        self.floating_texts.append(

            FloatingText(

                f"DELIVERY {delivery_number} COMPLETE",

                pygame.Vector2(position)
                + pygame.Vector2(0, -20),

                GREEN,

                lifetime=1.8
            )
        )

    # ========================================================
    # MISSION COMPLETED
    # ========================================================

    def mission_completed(self, position):

        for color in (
            GREEN,
            CYAN,
            GOLD,
            WHITE
        ):

            self.burst(

                position,

                color,

                count=25,

                speed=180
            )

        self.floating_texts.append(

            FloatingText(

                "MISSION COMPLETE",

                pygame.Vector2(position)
                + pygame.Vector2(0, -35),

                GOLD,

                lifetime=2.5
            )
        )

    # ========================================================
    # MOTORCYCLE MOVEMENT TRAIL
    # ========================================================

    def movement_trail(
        self,
        position,
        direction
    ):

        direction = pygame.Vector2(direction)

        if direction.length_squared() == 0:
            return

        direction = direction.normalize()

        position = (

            pygame.Vector2(position)

            - direction * 14
        )

        velocity = (

            -direction
            * self.rng.uniform(10, 35)

            + pygame.Vector2(

                self.rng.uniform(-8, 8),

                self.rng.uniform(-8, 8)
            )
        )

        self.particles.append(

            Particle(

                position,

                velocity,

                CYAN,

                lifetime=0.35,

                radius=3
            )
        )

    # ========================================================
    # PULSING DESTINATION MARKER
    # ========================================================

    def draw_destination_glow(
        self,
        surface,
        position,
        color=GOLD,
        offset=0.0
    ):

        pulse = (

            math.sin(
                self.time * 4 + offset
            ) + 1

        ) / 2

        radius = 15 + int(pulse * 8)

        alpha = 35 + int(pulse * 65)

        glow = pygame.Surface(

            (radius * 2 + 4, radius * 2 + 4),

            pygame.SRCALPHA
        )

        center = (
            radius + 2,
            radius + 2
        )

        pygame.draw.circle(

            glow,

            (*color, alpha),

            center,

            radius,

            2
        )

        pygame.draw.circle(

            glow,

            (*color, 18),

            center,

            radius - 3
        )

        surface.blit(

            glow,

            glow.get_rect(center=position)
        )

    # ========================================================
    # DRAW ALL EFFECTS
    # ========================================================

    def draw(self, surface, font):

        for particle in self.particles:

            particle.draw(surface)

        for text in self.floating_texts:

            text.draw(surface, font)


# ============================================================
# PROCEDURAL MOTORCYCLE SPRITE
# ============================================================

def create_motorcycle_sprite():

    surface = pygame.Surface(
        (48, 68),
        pygame.SRCALPHA
    )

    # Soft shadow.

    pygame.draw.ellipse(
        surface,
        (0, 0, 0, 80),
        (5, 5, 38, 58)
    )

    # Front and rear tires.

    pygame.draw.rect(
        surface,
        (8, 12, 18),
        (18, 2, 12, 19),
        border_radius=5
    )

    pygame.draw.rect(
        surface,
        (8, 12, 18),
        (18, 49, 12, 17),
        border_radius=5
    )

    # Wheel highlights.

    pygame.draw.line(
        surface,
        (75, 85, 99),
        (24, 4),
        (24, 18),
        2
    )

    pygame.draw.line(
        surface,
        (75, 85, 99),
        (24, 51),
        (24, 63),
        2
    )

    # Main body.

    pygame.draw.rect(
        surface,
        (15, 110, 150),
        (12, 15, 24, 39),
        border_radius=9
    )

    pygame.draw.rect(
        surface,
        CYAN,
        (15, 17, 18, 23),
        border_radius=7
    )

    # Handlebars.

    pygame.draw.line(
        surface,
        (185, 195, 205),
        (8, 21),
        (40, 21),
        4
    )

    pygame.draw.circle(
        surface,
        DARK,
        (8, 21),
        4
    )

    pygame.draw.circle(
        surface,
        DARK,
        (40, 21),
        4
    )

    # Rider.

    pygame.draw.ellipse(
        surface,
        (30, 41, 59),
        (14, 25, 20, 24)
    )

    # Helmet.

    pygame.draw.circle(
        surface,
        WHITE,
        (24, 30),
        10
    )

    pygame.draw.ellipse(
        surface,
        (30, 65, 90),
        (17, 23, 14, 8)
    )

    # Delivery cargo box.

    pygame.draw.rect(
        surface,
        (150, 105, 25),
        (11, 43, 26, 17),
        border_radius=3
    )

    pygame.draw.rect(
        surface,
        GOLD,
        (13, 44, 22, 13),
        border_radius=3
    )

    pygame.draw.line(
        surface,
        (190, 135, 30),
        (24, 44),
        (24, 57),
        2
    )

    # Headlight.

    pygame.draw.ellipse(
        surface,
        (255, 250, 200),
        (17, 12, 14, 6)
    )

    # Rear light.

    pygame.draw.rect(
        surface,
        (248, 113, 113),
        (18, 59, 12, 4),
        border_radius=2
    )

    return surface


# ============================================================
# MOTORCYCLE HEADLIGHT
# ============================================================

def draw_headlight(
    surface,
    position,
    angle
):

    direction = pygame.Vector2(
        0,
        -1
    ).rotate(-angle)

    side = direction.rotate(90)

    position = pygame.Vector2(position)

    start = position + direction * 12

    end = start + direction * 38

    glow = pygame.Surface(
        (100, 100),
        pygame.SRCALPHA
    )

    center = pygame.Vector2(50, 50)

    points = [

        center + start - position,

        center + end - position + side * 18,

        center + end - position - side * 18
    ]

    pygame.draw.polygon(
        glow,
        (255, 245, 180, 28),
        points
    )

    surface.blit(
        glow,
        glow.get_rect(center=position)
    )


# ============================================================
# STANDALONE EFFECTS DEMO
# ============================================================

def demo():

    pygame.init()

    screen = pygame.display.set_mode(
        (900, 650)
    )

    pygame.display.set_caption(
        "AI Delivery - Visual Effects Test"
    )

    clock = pygame.time.Clock()

    font = pygame.font.SysFont(
        "Segoe UI",
        18,
        bold=True
    )

    effects = VisualEffects()

    motorcycle = create_motorcycle_sprite()

    position = pygame.Vector2(
        450,
        325
    )

    angle = 0

    running = True

    trail_timer = 0

    destinations = [

        (150, 150),

        (750, 150),

        (150, 500),

        (750, 500)
    ]

    try:

        while running:

            dt = min(
                clock.tick(60) / 1000,
                0.05
            )

            for event in pygame.event.get():

                if event.type == pygame.QUIT:

                    running = False

                elif event.type == pygame.KEYDOWN:

                    if event.key == pygame.K_ESCAPE:

                        running = False

                    elif event.key == pygame.K_SPACE:

                        effects.delivery_completed(
                            position,
                            1
                        )

                    elif event.key == pygame.K_c:

                        effects.mission_completed(
                            position
                        )

            keys = pygame.key.get_pressed()

            direction = pygame.Vector2(

                int(keys[pygame.K_RIGHT])
                - int(keys[pygame.K_LEFT]),

                int(keys[pygame.K_DOWN])
                - int(keys[pygame.K_UP])
            )

            if direction.length_squared() > 0:

                direction = direction.normalize()

                position += direction * 220 * dt

                angle = direction.angle_to(
                    pygame.Vector2(0, -1)
                )

                trail_timer += dt

                if trail_timer >= 0.025:

                    effects.movement_trail(
                        position,
                        direction
                    )

                    trail_timer = 0

            position.x = max(
                35,
                min(865, position.x)
            )

            position.y = max(
                65,
                min(615, position.y)
            )

            effects.update(dt)

            screen.fill(DARK)

            # Decorative road grid.

            for x in range(50, 900, 100):

                pygame.draw.line(

                    screen,

                    (35, 48, 64),

                    (x, 65),

                    (x, 650),

                    35
                )

            for y in range(100, 650, 100):

                pygame.draw.line(

                    screen,

                    (35, 48, 64),

                    (0, y),

                    (900, y),

                    35
                )

            # Destination markers.

            for i, destination in enumerate(
                destinations
            ):

                effects.draw_destination_glow(

                    screen,

                    destination,

                    GOLD,

                    offset=i
                )

                pygame.draw.circle(

                    screen,

                    GOLD,

                    destination,

                    10
                )

            draw_headlight(

                screen,

                position,

                angle
            )

            rotated = pygame.transform.rotate(

                motorcycle,

                angle
            )

            screen.blit(

                rotated,

                rotated.get_rect(
                    center=position
                )
            )

            effects.draw(
                screen,
                font
            )

            header = font.render(

                "ARROWS: Drive | SPACE: Delivery | C: Complete | ESC: Exit",

                True,

                WHITE
            )

            screen.blit(
                header,
                (20, 20)
            )

            pygame.display.flip()

    finally:

        pygame.quit()


if __name__ == "__main__":

    demo()
