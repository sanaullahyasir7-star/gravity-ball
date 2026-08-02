import pygame
import sys
import random
import math
import json
import os

# --- 1. INITIALIZE PYGAME & MIXER ---
pygame.init()
try:
    pygame.mixer.init()
    MIXER_OK = True
except Exception:
    MIXER_OK = False

# --- 2. SCREEN SETUP ---
WIDTH, HEIGHT = 800, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Gravity Ball: Skybound")
clock = pygame.time.Clock()
FPS = 60

world_surface = pygame.Surface((WIDTH, HEIGHT))

# --- 3. LOAD MUSIC & SFX ---
music_playing = True
if MIXER_OK:
    try:
        pygame.mixer.music.load("bg_music.mp3")
        pygame.mixer.music.set_volume(0.5)
        pygame.mixer.music.play(-1)
        print("[OK] Music loaded and playing!")
    except Exception as e:
        print(f"[WARNING] Could not load music: {e}")
        music_playing = False
else:
    music_playing = False


def load_sound(path, volume=0.6):
    """Load a sound effect if available; fail silently if missing."""
    if not MIXER_OK:
        return None
    try:
        snd = pygame.mixer.Sound(path)
        snd.set_volume(volume)
        return snd
    except Exception:
        return None


sfx_jump = load_sound("jump.wav", 0.4)
sfx_score = load_sound("score.wav", 0.5)
sfx_hit = load_sound("hit.wav", 0.6)
sfx_powerup = load_sound("powerup.wav", 0.5)
sfx_achievement = load_sound("achievement.wav", 0.5)


def play_sfx(snd):
    if snd is not None:
        try:
            snd.play()
        except Exception:
            pass


# --- 4. FONTS ---
try:
    title_font = pygame.font.Font("fancy_font.ttf", 72)
    ui_font = pygame.font.Font("fancy_font.ttf", 32)
    small_font = pygame.font.Font("fancy_font.ttf", 24)
except Exception:
    title_font = pygame.font.SysFont("impact", 72)
    ui_font = pygame.font.SysFont("georgia", 32)
    small_font = pygame.font.SysFont("georgia", 24)

death_font = pygame.font.SysFont("impact", 140)
combo_font = pygame.font.SysFont("georgia", 26, bold=True)
toast_font = pygame.font.SysFont("georgia", 22, bold=True)
tiny_font = pygame.font.SysFont("georgia", 18)

# --- 5. COLORS ---
SKY_TOP = (20, 30, 80)
SKY_BOTTOM = (255, 120, 80)
SUN_COLOR = (255, 220, 150)
MOUNTAIN_FAR = (60, 50, 100)
MOUNTAIN_NEAR = (30, 20, 60)
CLOUD_COLOR = (255, 255, 255, 180)
NEON_CYAN = (0, 255, 255)
NEON_RED = (255, 50, 80)
NEON_GOLD = (255, 210, 90)
NEON_PURPLE = (190, 100, 255)
TEXT_COLOR = (255, 255, 255)

# --- 6. GAME STATES ---
MENU, PLAYING, PAUSED, GAME_OVER = 0, 1, 2, 3
current_state = MENU

# --- 7. HIGH SCORE PERSISTENCE ---
SAVE_FILE = "gravity_ball_save.json"


def load_save_data():
    default = {"high_score": 0, "best_combo": 0, "games_played": 0, "unlocked": []}
    if os.path.exists(SAVE_FILE):
        try:
            with open(SAVE_FILE, "r") as f:
                data = json.load(f)
                for k, v in default.items():
                    data.setdefault(k, v)
                return data
        except Exception:
            return default
    return default


def save_save_data():
    try:
        with open(SAVE_FILE, "w") as f:
            json.dump(save_data, f)
    except Exception:
        pass


save_data = load_save_data()
high_score = save_data.get("high_score", 0)
best_combo = save_data.get("best_combo", 0)

# --- 8. BACKGROUND CLASSES ---
class Cloud:
    def __init__(self):
        self.x = random.randint(WIDTH, WIDTH + 400)
        self.y = random.randint(50, 250)
        self.speed = random.uniform(0.2, 0.8)
        self.size = random.randint(30, 60)

    def update(self):
        self.x -= self.speed
        if self.x < -100:
            self.x = WIDTH + 100
            self.y = random.randint(50, 250)

    def draw(self, surface):
        s = self.size
        pygame.draw.circle(surface, CLOUD_COLOR, (int(self.x), int(self.y)), s)
        pygame.draw.circle(surface, CLOUD_COLOR, (int(self.x - s * 0.6), int(self.y + s * 0.2)), int(s * 0.7))
        pygame.draw.circle(surface, CLOUD_COLOR, (int(self.x + s * 0.6), int(self.y + s * 0.2)), int(s * 0.7))


class Bird:
    def __init__(self):
        self.x = random.randint(WIDTH, WIDTH + 200)
        self.y = random.randint(100, 300)
        self.speed = random.uniform(1.5, 3.0)
        self.flap_speed = random.uniform(0.1, 0.2)
        self.flap_angle = 0

    def update(self):
        self.x -= self.speed
        self.flap_angle += self.flap_speed
        if self.x < -50:
            self.x = WIDTH + 50
            self.y = random.randint(100, 300)

    def draw(self, surface):
        flap = math.sin(self.flap_angle) * 5
        pygame.draw.line(surface, (20, 20, 30), (int(self.x), int(self.y)), (int(self.x - 10), int(self.y - 5 + flap)), 2)
        pygame.draw.line(surface, (20, 20, 30), (int(self.x), int(self.y)), (int(self.x + 10), int(self.y - 5 + flap)), 2)


clouds = [Cloud() for _ in range(6)]
birds = [Bird() for _ in range(4)]

# --- 9. PARTICLE SYSTEM ---
class Particle:
    __slots__ = ("x", "y", "vx", "vy", "life", "max_life", "color", "radius", "gravity")

    def __init__(self, x, y, vx, vy, life, color, radius, gravity=0.0):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.life = life
        self.max_life = life
        self.color = color
        self.radius = radius
        self.gravity = gravity

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += self.gravity
        self.vx *= 0.98
        self.life -= 1
        return self.life > 0

    def draw(self, surface):
        t = max(0.0, self.life / self.max_life)
        r = max(1, int(self.radius * t))
        alpha = int(255 * t)
        s = pygame.Surface((r * 2 + 2, r * 2 + 2), pygame.SRCALPHA)
        pygame.draw.circle(s, (*self.color, alpha), (r + 1, r + 1), r)
        surface.blit(s, (int(self.x - r), int(self.y - r)))


particles = []


def spawn_burst(x, y, color, count=18, speed_range=(1.5, 5.5), life_range=(20, 45), gravity=0.15):
    for _ in range(count):
        ang = random.uniform(0, math.tau)
        spd = random.uniform(*speed_range)
        vx, vy = math.cos(ang) * spd, math.sin(ang) * spd
        life = random.randint(*life_range)
        particles.append(Particle(x, y, vx, vy, life, color, random.randint(3, 6), gravity))


def spawn_sparkle_trail(x, y, color):
    particles.append(
        Particle(
            x + random.uniform(-4, 4),
            y + random.uniform(-4, 4),
            random.uniform(-0.5, 0.5),
            random.uniform(0.3, 1.2),
            random.randint(12, 22),
            color,
            random.randint(2, 4),
            0.02,
        )
    )


# --- 10. FLOATING TEXT (score popups / toasts) ---
class PopupText:
    def __init__(self, x, y, text, color, font=combo_font, vy=-1.1, life=50):
        self.x, self.y = x, y
        self.text = text
        self.color = color
        self.font = font
        self.vy = vy
        self.life = life
        self.max_life = life

    def update(self):
        self.y += self.vy
        self.vy *= 0.97
        self.life -= 1
        return self.life > 0

    def draw(self, surface):
        t = max(0.0, self.life / self.max_life)
        surf = self.font.render(self.text, True, self.color)
        surf.set_alpha(int(255 * t))
        rect = surf.get_rect(center=(int(self.x), int(self.y)))
        surface.blit(surf, rect)


popups = []


class Toast:
    """Achievement-style banner that slides in from the top."""

    def __init__(self, title, subtitle):
        self.title = title
        self.subtitle = subtitle
        self.timer = 150
        self.y = -60

    def update(self):
        if self.timer > 120:
            self.y += (30 - self.y) * 0.2
        elif self.timer < 30:
            self.y += (-60 - self.y) * 0.2
        self.timer -= 1
        return self.timer > 0

    def draw(self, surface):
        box = pygame.Surface((300, 56), pygame.SRCALPHA)
        pygame.draw.rect(box, (20, 20, 35, 220), (0, 0, 300, 56), border_radius=12)
        pygame.draw.rect(box, NEON_GOLD, (0, 0, 300, 56), width=2, border_radius=12)
        t = toast_font.render(self.title, True, NEON_GOLD)
        s = tiny_font.render(self.subtitle, True, TEXT_COLOR)
        box.blit(t, (14, 8))
        box.blit(s, (14, 32))
        surface.blit(box, (WIDTH // 2 - 150, int(self.y)))


toasts = []
ACHIEVEMENTS = {
    5: ("First Flight", "Reached a score of 5"),
    10: ("Getting Airborne", "Reached a score of 10"),
    25: ("Skybound", "Reached a score of 25"),
    50: ("Storm Rider", "Reached a score of 50"),
    100: ("Legend of the Skies", "Reached a score of 100"),
}
achieved_this_run = set()


def check_achievements(current_score):
    if current_score in ACHIEVEMENTS and current_score not in achieved_this_run:
        achieved_this_run.add(current_score)
        title, subtitle = ACHIEVEMENTS[current_score]
        toasts.append(Toast(title, subtitle))
        play_sfx(sfx_achievement)
        if title not in save_data["unlocked"]:
            save_data["unlocked"].append(title)


# --- 11. GAME VARIABLES (FLOATY PHYSICS) ---
ball_x = 150
ball_y = HEIGHT // 2
ball_radius = 15
velocity = 0
gravity = 0.25
jump_strength = -7.0
max_fall_speed = 7

trail_positions = []
max_trail_length = 12
ball_angle = 0

score = 0
level = 1
combo = 0
combo_timer = 0
COMBO_WINDOW = 90  # frames to keep a combo alive between scoring pipes

obstacle_width = 65
base_obstacle_speed = 4
base_obstacle_gap = 200
spawn_timer = 0
spawn_delay = 90

shake_intensity = 0
shake_x, shake_y = 0, 0
flash_alpha = 0
flash_color = (255, 255, 255)

death_timer = 0
death_y = -200
death_velocity = 0
death_cause = ""

# Shield power-up
shield_active = False
shield_timer = 0
SHIELD_DURATION = 240  # frames (~4s)
powerups = []  # list of pygame.Rect-like dicts: {"rect":Rect, "kind":"shield"}
powerup_spawn_chance = 0.012  # per frame while playing

obstacles = []


# --- 12. HELPER FUNCTIONS ---
def draw_gradient_sky(surface):
    for y in range(HEIGHT):
        ratio = y / HEIGHT
        r = int(SKY_TOP[0] + (SKY_BOTTOM[0] - SKY_TOP[0]) * ratio)
        g = int(SKY_TOP[1] + (SKY_BOTTOM[1] - SKY_TOP[1]) * ratio)
        b = int(SKY_TOP[2] + (SKY_BOTTOM[2] - SKY_TOP[2]) * ratio)
        pygame.draw.line(surface, (r, g, b), (0, y), (WIDTH, y))


def draw_sun(surface):
    pygame.draw.circle(surface, (255, 200, 100), (650, 200), 80)
    pygame.draw.circle(surface, SUN_COLOR, (650, 200), 50)


def draw_mountains(surface):
    points_far = [(0, 600), (0, 450), (150, 350), (300, 420), (500, 300), (700, 400), (800, 350), (800, 600)]
    pygame.draw.polygon(surface, MOUNTAIN_FAR, points_far)
    points_near = [(0, 600), (0, 500), (200, 400), (400, 480), (600, 380), (800, 450), (800, 600)]
    pygame.draw.polygon(surface, MOUNTAIN_NEAR, points_near)


def draw_perfect_pipe(surface, rect, is_top):
    x, y, w, h = rect
    if h <= 0:
        return
    cap_height = 30
    cap_width = w + 16
    cap_x = x - 8
    if is_top:
        cap_y = y + h - cap_height
        body_y = y
        body_h = h - cap_height
    else:
        cap_y = y
        body_y = y + cap_height
        body_h = h - cap_height

    pygame.draw.rect(surface, (180, 30, 50), (x, body_y, w, body_h))
    pygame.draw.line(surface, (220, 80, 100), (x + 5, body_y), (x + 5, body_y + body_h), 4)
    pygame.draw.line(surface, (100, 10, 20), (x + w - 5, body_y), (x + w - 5, body_y + body_h), 4)

    pygame.draw.rect(surface, (220, 40, 60), (cap_x, cap_y, cap_width, cap_height), border_radius=8)
    pygame.draw.line(surface, (255, 100, 120), (cap_x + 6, cap_y + 5), (cap_x + 6, cap_y + cap_height - 5), 3)
    pygame.draw.line(surface, (120, 20, 30), (cap_x + cap_width - 6, cap_y + 5), (cap_x + cap_width - 6, cap_y + cap_height - 5), 3)

    border_color = (255, 150, 160)
    if is_top:
        pygame.draw.line(surface, border_color, (cap_x, cap_y), (cap_x + cap_width, cap_y), 2)
    else:
        pygame.draw.line(surface, border_color, (cap_x, cap_y + cap_height), (cap_x + cap_width, cap_y + cap_height), 2)


def draw_mine(surface, rect, pulse):
    cx, cy = rect.centerx, rect.centery
    radius = 12 + pulse * 2
    glow = pygame.Surface((60, 60), pygame.SRCALPHA)
    pygame.draw.circle(glow, (255, 50, 50, 90), (30, 30), int(radius + 8))
    surface.blit(glow, (cx - 30, cy - 30))
    pygame.draw.circle(surface, (200, 0, 0), (cx, cy), int(radius))
    pygame.draw.circle(surface, (255, 200, 200), (cx, cy), int(radius - 5))
    for angle in range(0, 360, 45):
        rad = math.radians(angle + pulse * 50)
        x1 = cx + int(math.cos(rad) * (radius - 2))
        y1 = cy + int(math.sin(rad) * (radius - 2))
        x2 = cx + int(math.cos(rad) * (radius + 5))
        y2 = cy + int(math.sin(rad) * (radius + 5))
        pygame.draw.line(surface, (255, 100, 100), (x1, y1), (x2, y2), 3)


def draw_shield_powerup(surface, rect, pulse):
    cx, cy = rect.centerx, rect.centery
    radius = 14 + pulse * 2
    glow = pygame.Surface((70, 70), pygame.SRCALPHA)
    pygame.draw.circle(glow, (100, 220, 255, 90), (35, 35), int(radius + 10))
    surface.blit(glow, (cx - 35, cy - 35))
    pygame.draw.circle(surface, (60, 180, 255), (cx, cy), int(radius))
    pygame.draw.circle(surface, (220, 250, 255), (cx, cy), int(radius - 6))
    # small shield glyph
    pts = [(cx, cy - 7), (cx + 6, cy - 3), (cx + 6, cy + 3), (cx, cy + 8), (cx - 6, cy + 3), (cx - 6, cy - 3)]
    pygame.draw.polygon(surface, (30, 90, 160), pts)


def draw_ball_shield(surface, x, y, radius, ticks):
    alpha = 140 + int(60 * math.sin(ticks * 0.3))
    s = pygame.Surface((radius * 4, radius * 4), pygame.SRCALPHA)
    pygame.draw.circle(s, (100, 220, 255, alpha), (radius * 2, radius * 2), radius + 10, width=4)
    surface.blit(s, (int(x - radius * 2), int(y - radius * 2)))


def reset_game():
    global ball_y, velocity, score, obstacles, spawn_timer, trail_positions, level
    global shake_intensity, flash_alpha, death_timer, death_y, death_velocity, death_cause
    global combo, combo_timer, shield_active, shield_timer, powerups, particles, popups
    global achieved_this_run

    ball_y = HEIGHT // 2
    velocity = 0
    score = 0
    level = 1
    obstacles = []
    spawn_timer = 0
    trail_positions = []
    shake_intensity = 0
    flash_alpha = 0
    death_timer = 0
    death_y = -200
    death_velocity = 0
    death_cause = ""
    combo = 0
    combo_timer = 0
    shield_active = False
    shield_timer = 0
    powerups = []
    particles = []
    popups = []
    achieved_this_run = set()


def spawn_obstacle(current_gap, current_level):
    base_center_y = random.randint(150, HEIGHT - 150)
    phase = random.uniform(0, 6.28)

    top_rect = pygame.Rect(WIDTH, 0, obstacle_width, 0)
    bottom_rect = pygame.Rect(WIDTH, 0, obstacle_width, 0)

    has_mine = current_level >= 3
    mine_rect = pygame.Rect(WIDTH + 20, 0, 30, 30)

    obstacles.append([top_rect, bottom_rect, phase, has_mine, mine_rect, False, base_center_y])


def maybe_spawn_powerup(current_gap):
    if random.random() < powerup_spawn_chance and not shield_active:
        center_y = random.randint(120, HEIGHT - 120)
        rect = pygame.Rect(WIDTH + 40, center_y - 14, 28, 28)
        powerups.append({"rect": rect, "kind": "shield"})


def draw_button(surface, text, x, y, w, h, color, hover_color):
    mouse = pygame.mouse.get_pos()
    click = pygame.mouse.get_pressed()
    is_hover = x < mouse[0] < x + w and y < mouse[1] < y + h
    current_color = hover_color if is_hover else color
    pygame.draw.rect(surface, (0, 0, 0), (x + 3, y + 3, w, h), border_radius=12)
    pygame.draw.rect(surface, current_color, (x, y, w, h), border_radius=12)
    text_surf = ui_font.render(text, True, TEXT_COLOR)
    text_rect = text_surf.get_rect(center=(x + w // 2, y + h // 2))
    surface.blit(text_surf, text_rect)
    if is_hover and click[0] == 1:
        return True
    return False


def trigger_death(cause):
    """Ends the run. Callers must check shield_active themselves before calling this."""
    global current_state, death_timer, shake_intensity, flash_alpha, flash_color
    global death_y, death_velocity, high_score, death_cause, best_combo

    current_state = GAME_OVER
    death_timer = 180
    shake_intensity = 60
    flash_alpha = 255
    flash_color = (255, 255, 255)
    death_y = -200
    death_velocity = 0
    death_cause = cause
    spawn_burst(ball_x, ball_y, NEON_CYAN, count=28, speed_range=(2, 7), life_range=(25, 55))
    play_sfx(sfx_hit)
    if score > high_score:
        high_score = score
    if combo > best_combo:
        best_combo = combo
    save_data["high_score"] = high_score
    save_data["best_combo"] = best_combo
    save_data["games_played"] = save_data.get("games_played", 0) + 1
    save_save_data()
    return True


# --- 13. MAIN GAME LOOP ---
running = True
while running:
    current_speed = min(base_obstacle_speed + (score * 0.15), 10)
    current_gap = max(150, base_obstacle_gap - int(score * 0.5))
    level = 1 + (score // 10)

    if shake_intensity > 0:
        shake_x = random.uniform(-shake_intensity, shake_intensity)
        shake_y = random.uniform(-shake_intensity, shake_intensity)
        shake_intensity *= 0.90
        if shake_intensity < 0.5:
            shake_intensity = 0
            shake_x, shake_y = 0, 0
    else:
        shake_x, shake_y = 0, 0

    if flash_alpha > 0:
        flash_alpha -= 15
        if flash_alpha < 0:
            flash_alpha = 0

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_m:
                if MIXER_OK:
                    if music_playing:
                        pygame.mixer.music.pause()
                        music_playing = False
                    else:
                        pygame.mixer.music.unpause()
                        music_playing = True
            if event.key == pygame.K_p:
                if current_state == PLAYING:
                    current_state = PAUSED
                elif current_state == PAUSED:
                    current_state = PLAYING
            if event.key == pygame.K_SPACE:
                if current_state == PLAYING:
                    velocity = jump_strength
                    play_sfx(sfx_jump)
                    spawn_burst(ball_x, ball_y, NEON_CYAN, count=6, speed_range=(0.5, 2), life_range=(10, 20), gravity=0.05)
                elif current_state == GAME_OVER and death_timer <= 0:
                    current_state = PLAYING
                    reset_game()
                elif current_state == MENU:
                    current_state = PLAYING
                    reset_game()
            if event.key == pygame.K_ESCAPE:
                if current_state == PAUSED:
                    current_state = PLAYING

    # --- UPDATE LOGIC ---
    if current_state == PLAYING:
        trail_positions.append((ball_x, ball_y))
        if len(trail_positions) > max_trail_length:
            trail_positions.pop(0)
        if random.random() < 0.5:
            spawn_sparkle_trail(ball_x, ball_y, NEON_CYAN)

        velocity += gravity
        if velocity > max_fall_speed:
            velocity = max_fall_speed
        ball_y += velocity
        ball_angle += velocity * 2

        if combo_timer > 0:
            combo_timer -= 1
        else:
            combo = 0

        if shield_active:
            shield_timer -= 1
            if shield_timer <= 0:
                shield_active = False

        if ball_y - ball_radius <= 0 or ball_y + ball_radius >= HEIGHT:
            ball_y = max(ball_radius, min(HEIGHT - ball_radius, ball_y))
            trigger_death("You clipped the edge of the sky.")

        spawn_timer += 1
        if spawn_timer >= spawn_delay:
            spawn_obstacle(current_gap, level)
            spawn_timer = 0

        maybe_spawn_powerup(current_gap)

        hit_radius = ball_radius - 3  # slightly forgiving hitbox so a round ball doesn't die on square-rect corners
        ball_rect = pygame.Rect(ball_x - hit_radius, ball_y - hit_radius, hit_radius * 2, hit_radius * 2)

        # Update power-ups
        for p in powerups:
            p["rect"].x -= current_speed
        for p in powerups[:]:
            if p["rect"].right < 0:
                powerups.remove(p)
                continue
            if ball_rect.colliderect(p["rect"]):
                if p["kind"] == "shield":
                    shield_active = True
                    shield_timer = SHIELD_DURATION
                    play_sfx(sfx_powerup)
                    spawn_burst(ball_x, ball_y, (100, 220, 255), count=16, speed_range=(1, 4), life_range=(20, 35))
                    popups.append(PopupText(ball_x, ball_y - 25, "SHIELD UP!", (100, 220, 255)))
                powerups.remove(p)

        # Update Obstacles
        for obs in obstacles:
            top_rect, bottom_rect, phase, has_mine, mine_rect, scored, base_center_y = obs

            top_rect.x -= current_speed
            bottom_rect.x -= current_speed
            if has_mine:
                mine_rect.x -= current_speed

            phase += 0.03

            offset = 0
            if level >= 2:
                offset = math.sin(phase) * 40

            new_center_y = base_center_y + offset

            min_pipe_h = 50
            max_center = HEIGHT - (current_gap // 2) - min_pipe_h
            min_center = (current_gap // 2) + min_pipe_h
            new_center_y = max(min_center, min(max_center, new_center_y))

            top_rect.h = new_center_y - (current_gap // 2)
            bottom_rect.y = new_center_y + (current_gap // 2)
            bottom_rect.h = HEIGHT - bottom_rect.y

            if has_mine:
                mine_rect.y = new_center_y - 15

            obs[2] = phase

            hit_pipe = ball_rect.colliderect(top_rect) or ball_rect.colliderect(bottom_rect)
            hit_mine = False
            if has_mine:
                mine_hitbox = mine_rect.inflate(-12, -12)
                hit_mine = ball_rect.colliderect(mine_hitbox)

            if hit_pipe or hit_mine:
                cause = "A mine caught you." if hit_mine else "You clipped a pipe."
                if shield_active:
                    # Shield absorbs the hit instead of ending the run.
                    shield_active = False
                    shield_timer = 0
                    spawn_burst(ball_x, ball_y, (100, 220, 255), count=20, speed_range=(2, 5), life_range=(20, 35))
                    popups.append(PopupText(ball_x, ball_y - 25, "SHIELD BROKEN", (100, 220, 255)))
                    if has_mine:
                        obs[3] = False  # remove the mine that hit us
                    else:
                        # push the ball back out of the pipe so it doesn't immediately re-collide
                        ball_x = max(60, ball_x - 10)
                else:
                    trigger_death(cause)

            if not scored and top_rect.right < ball_x:
                obs[5] = True
                score += 1
                combo += 1
                combo_timer = COMBO_WINDOW
                play_sfx(sfx_score)
                gained = 1 + (combo // 5)
                popup_color = NEON_GOLD if combo >= 5 else TEXT_COLOR
                popup_text = f"+{gained}" if combo < 5 else f"+{gained}  COMBO x{combo}"
                popups.append(PopupText(ball_x + 20, ball_y - 10, popup_text, popup_color))
                check_achievements(score)

        obstacles = [obs for obs in obstacles if obs[0].right > 0]

    # --- CINEMATIC DEATH ANIMATION LOGIC ---
    if current_state == GAME_OVER:
        if death_timer > 0:
            death_timer -= 1
            shake_intensity = 25 + math.sin(death_timer * 0.3) * 15
            target_y = HEIGHT // 2 - 70
            force = (target_y - death_y) * 0.15
            death_velocity += force
            death_velocity *= 0.75
            death_y += death_velocity
        else:
            shake_intensity = 0
            shake_x, shake_y = 0, 0

    if current_state != PAUSED:
        for cloud in clouds:
            cloud.update()
        for bird in birds:
            bird.update()
        particles[:] = [p for p in particles if p.update()]
        popups[:] = [p for p in popups if p.update()]
    toasts[:] = [t for t in toasts if t.update()]

    # --- DRAWING ---
    world_surface.fill((0, 0, 0))
    draw_gradient_sky(world_surface)
    draw_sun(world_surface)
    for cloud in clouds:
        cloud.draw(world_surface)
    draw_mountains(world_surface)
    for bird in birds:
        bird.draw(world_surface)

    if current_state in (PLAYING, PAUSED, GAME_OVER):
        for i, (tx, ty) in enumerate(trail_positions):
            alpha = i / max_trail_length
            pygame.draw.circle(world_surface, (0, int(255 * alpha), int(255 * alpha)), (int(tx), int(ty)), int(ball_radius * alpha))

        for p in particles:
            p.draw(world_surface)

        pulse = math.sin(pygame.time.get_ticks() * 0.01)

        for p in powerups:
            draw_shield_powerup(world_surface, p["rect"], pulse)

        ball_surf = pygame.Surface((ball_radius * 2 + 8, ball_radius * 2 + 8), pygame.SRCALPHA)
        pygame.draw.circle(ball_surf, (0, 150, 150), (ball_radius + 4, ball_radius + 4), ball_radius + 4)
        pygame.draw.circle(ball_surf, NEON_CYAN, (ball_radius + 4, ball_radius + 4), ball_radius)
        pygame.draw.circle(ball_surf, (255, 255, 255), (ball_radius + 4, ball_radius + 4), ball_radius - 5)
        rotated_ball = pygame.transform.rotate(ball_surf, ball_angle)
        new_rect = rotated_ball.get_rect(center=(ball_x, int(ball_y)))
        world_surface.blit(rotated_ball, new_rect)

        if shield_active:
            draw_ball_shield(world_surface, ball_x, ball_y, ball_radius, pygame.time.get_ticks() * 0.05)

        for obs in obstacles:
            top_rect, bottom_rect, phase, has_mine, mine_rect, scored, base_center_y = obs
            draw_perfect_pipe(world_surface, top_rect, is_top=True)
            draw_perfect_pipe(world_surface, bottom_rect, is_top=False)
            if has_mine:
                draw_mine(world_surface, mine_rect, pulse)

        for p in popups:
            p.draw(world_surface)

    # UI Overlays
    if current_state == MENU:
        title = title_font.render("GRAVITY BALL", True, TEXT_COLOR)
        world_surface.blit(title, (WIDTH // 2 - title.get_width() // 2, 90))
        subtitle = ui_font.render("Skybound Edition", True, (255, 220, 150))
        world_surface.blit(subtitle, (WIDTH // 2 - subtitle.get_width() // 2, 165))
        hs = small_font.render(f"High Score: {high_score}   |   Best Combo: {best_combo}", True, TEXT_COLOR)
        world_surface.blit(hs, (WIDTH // 2 - hs.get_width() // 2, 215))
        music_status = "Music: ON (M)" if music_playing else "Music: OFF (M)"
        controls = f"{music_status}   |   Pause: P   |   Jump: SPACE"
        controls_surf = tiny_font.render(controls, True, (255, 255, 100))
        world_surface.blit(controls_surf, (WIDTH // 2 - controls_surf.get_width() // 2, 250))
        if draw_button(world_surface, "START GAME", WIDTH // 2 - 120, 320, 240, 60, NEON_CYAN, (0, 200, 200)):
            current_state = PLAYING
            reset_game()
        if draw_button(world_surface, "QUIT", WIDTH // 2 - 120, 400, 240, 60, NEON_RED, (200, 30, 60)):
            running = False

    elif current_state == PLAYING:
        world_surface.blit(ui_font.render(f"Score: {score}", True, TEXT_COLOR), (20, 20))
        level_surf = small_font.render(f"Level: {level} | Speed: {current_speed:.1f}x", True, (255, 220, 150))
        world_surface.blit(level_surf, (WIDTH // 2 - level_surf.get_width() // 2, 15))
        if combo >= 2:
            combo_surf = combo_font.render(f"Combo x{combo}", True, NEON_GOLD)
            world_surface.blit(combo_surf, (WIDTH - combo_surf.get_width() - 20, 20))
        if shield_active:
            shield_surf = small_font.render("SHIELD", True, (100, 220, 255))
            world_surface.blit(shield_surf, (20, 55))
        pause_hint = tiny_font.render("P to pause", True, (255, 255, 255, 150))
        world_surface.blit(pause_hint, (WIDTH - pause_hint.get_width() - 20, HEIGHT - 30))

    elif current_state == PAUSED:
        world_surface.blit(ui_font.render(f"Score: {score}", True, TEXT_COLOR), (20, 20))
        overlay = pygame.Surface((WIDTH, HEIGHT))
        overlay.fill((0, 0, 0))
        overlay.set_alpha(160)
        world_surface.blit(overlay, (0, 0))
        pause_text = title_font.render("PAUSED", True, TEXT_COLOR)
        world_surface.blit(pause_text, (WIDTH // 2 - pause_text.get_width() // 2, 200))
        hint = small_font.render("Press P or ESC to resume", True, (255, 220, 150))
        world_surface.blit(hint, (WIDTH // 2 - hint.get_width() // 2, 280))

    elif current_state == GAME_OVER:
        if death_timer > 0:
            text = "DEATH"
            for i in range(3):
                glow_surf = death_font.render(text, True, (200, 0, 0))
                jx = random.randint(-8, 8)
                jy = random.randint(-8, 8)
                glow_rect = glow_surf.get_rect(center=(WIDTH // 2 + jx, int(death_y) + jy))
                world_surface.blit(glow_surf, glow_rect)
            core_surf = death_font.render(text, True, (255, 255, 255))
            core_rect = core_surf.get_rect(center=(WIDTH // 2, int(death_y)))
            world_surface.blit(core_surf, core_rect)

        if death_timer <= 0:
            overlay = pygame.Surface((WIDTH, HEIGHT))
            overlay.fill((0, 0, 0))
            overlay.set_alpha(150)
            world_surface.blit(overlay, (0, 0))
            go_text = title_font.render("GAME OVER", True, NEON_RED)
            world_surface.blit(go_text, (WIDTH // 2 - go_text.get_width() // 2, 120))
            if death_cause:
                cause_surf = small_font.render(death_cause, True, (255, 200, 200))
                world_surface.blit(cause_surf, (WIDTH // 2 - cause_surf.get_width() // 2, 190))
            world_surface.blit(ui_font.render(f"Score: {score}", True, TEXT_COLOR), (WIDTH // 2 - 60, 230))
            new_best = " (NEW BEST!)" if score >= high_score and score > 0 else ""
            best_surf = small_font.render(f"Best: {high_score}{new_best}", True, (255, 220, 150))
            world_surface.blit(best_surf, (WIDTH // 2 - best_surf.get_width() // 2, 275))
            if draw_button(world_surface, "TRY AGAIN", WIDTH // 2 - 120, 350, 240, 60, NEON_CYAN, (0, 200, 200)):
                current_state = PLAYING
                reset_game()
            if draw_button(world_surface, "MAIN MENU", WIDTH // 2 - 120, 430, 240, 60, (100, 100, 100), (150, 150, 150)):
                current_state = MENU

    for t in toasts:
        t.draw(world_surface)

    # --- FINAL BLIT ---
    screen.fill((0, 0, 0))
    screen.blit(world_surface, (int(shake_x), int(shake_y)))
    if flash_alpha > 0:
        flash_surf = pygame.Surface((WIDTH, HEIGHT))
        flash_surf.fill(flash_color)
        flash_surf.set_alpha(int(flash_alpha))
        screen.blit(flash_surf, (0, 0))
    pygame.display.flip()
    clock.tick(FPS)

pygame.quit()
sys.exit()