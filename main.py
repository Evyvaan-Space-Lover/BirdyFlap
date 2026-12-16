import asyncio
import math
import os
import random
import pygame

pygame.init()

W, H = 960, 600
screen = pygame.display.set_mode((W, H))
pygame.display.set_caption("birby flap")
clock = pygame.time.Clock()

BASE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(BASE, "assets")

try: #barbie ahh font
    FONT = pygame.font.Font(os.path.join(ASSETS, "Schoolbell-Regular.ttf"), 36)
    BIG = pygame.font.Font(os.path.join(ASSETS, "Schoolbell-Regular.ttf"), 88)
    SMALL = pygame.font.Font(os.path.join(ASSETS, "Schoolbell-Regular.ttf"), 25)

  
except pygame.error:
    FONT = pygame.font.Font(None, 34)
    BIG = pygame.font.Font(None, 82)
    SMALL = pygame.font.Font(None, 22)

  

BG = (15, 17, 24)
WHITE = (240, 240, 230)
CYAN = (90, 245, 220)
RED = (255, 90, 110)


def load_image(name):
    try:
        return pygame.image.load(os.path.join(ASSETS, name)).convert_alpha()
      
    except (pygame.error, FileNotFoundError):
        print("Missing asset:", name)
        return None


peter_img = load_image("Peter.png")
pipe_img = load_image("Pipey.png")

try:
    background_img = pygame.image.load(os.path.join(ASSETS, "background.jpg")).convert()
    background_img = pygame.transform.smoothscale(background_img, (W, H))
except (pygame.error, FileNotFoundError):
    background_img = None

if peter_img:
    peter_img = pygame.transform.smoothscale(peter_img, (76, 76))

if pipe_img:
    pipe_top_img = pygame.transform.flip(pipe_img, False, True)
else:
    pipe_top_img = None

PIPE_W = 82
PIPE_SPEED = 185
PIPE_GAP = 250
BIRD_X = 220
BIRD_SIZE = 19

state = "menu"
score = 0
best = 0
elapsed = 0

bird_y = H / 2
bird_velocity = 0.0
bird_target_y = H / 2
bird_decision_timer = 0
bird_pause_timer = 0
bird_phase = 0
bird_twitch = 0
bird_twitch_timer = 0

spawn_timer = 0
pipes = []

dragging = False
drag_y = H / 2


def draw_text(value, font, color, pos):
    image = font.render(str(value), True, color)
    screen.blit(image, image.get_rect(center=pos))


def draw_background():
    if background_img:
        screen.blit(background_img, (0, 0))
        shade = pygame.Surface((W, H), pygame.SRCALPHA)
        shade.fill((8, 13, 18, 75))
        screen.blit(shade, (0, 0))
      
    else:
        screen.fill(BG)

        for x in range(0, W, 48):
            pygame.draw.line(screen, (30, 38, 45), (x, 0), (x, H))

        for y in range(0, H, 48):
            pygame.draw.line(screen, (30, 38, 45), (0, y), (W, y))


def make_pipe(x):
    gap = max(215, PIPE_GAP - elapsed * 0.35)

    speed = PIPE_SPEED + min(45, elapsed * 1.2)
    arrival = max(0, (x - BIRD_X) / speed)

    # the pipe knows where peter is by knowing where it isnt
    predicted = bird_y + bird_velocity * arrival * 0.55
    predicted = max(100, min(H - 100, predicted))

    center = predicted + random.uniform(-35, 35)
    margin = 55 + gap / 2
    center = max(margin, min(H - margin, center))

    return {"x": float(x), "center": center, "target": None, "gap": gap, "scored": False}


def reset():
    global pipes, score, elapsed
    global bird_y, bird_velocity, bird_target_y
    global bird_decision_timer, bird_pause_timer
    global bird_phase, bird_twitch, bird_twitch_timer
    global spawn_timer, dragging, drag_y

    pipes = []
    score = 0
    elapsed = 0

    bird_y = H / 2
    bird_velocity = 0
    bird_target_y = H / 2
    bird_decision_timer = 0
    bird_pause_timer = 0
    bird_phase = 0
    bird_twitch = 0
    bird_twitch_timer = 0

    spawn_timer = 0
    dragging = False
    drag_y = H / 2

    pipes.append(make_pipe(W + 180))


def start():
    global state
    reset()
    state = "playing"


def next_pipe():
    upcoming = [p for p in pipes if p["x"] + PIPE_W > BIRD_X + 15]

    return min(upcoming, key=lambda p: p["x"]) if upcoming else None


def move_gap(pipe, y):
    margin = 55 + pipe["gap"] / 2
    pipe["target"] = max(margin, min(H - margin, y))


def draw_pipe(pipe):
    x = int(pipe["x"])
    center = int(pipe["center"])
    gap = int(pipe["gap"])

    top_h = max(1, center - gap // 2)
    bottom_y = center + gap // 2
    bottom_h = max(1, H - bottom_y)

    top_rect = pygame.Rect(x, 0, PIPE_W, top_h)
    bottom_rect = pygame.Rect(x, bottom_y, PIPE_W, bottom_h)

    if pipe_img:
        top = pygame.transform.smoothscale(pipe_top_img, (PIPE_W, top_h))
        bottom = pygame.transform.smoothscale(pipe_img, (PIPE_W, bottom_h))

        screen.blit(top, top_rect)
        screen.blit(bottom, bottom_rect)
    else:
        pygame.draw.rect(screen, (35, 160, 65), top_rect)
        pygame.draw.rect(screen, (35, 160, 65), bottom_rect)
        pygame.draw.rect(screen, (100, 255, 110), top_rect, 4)
        pygame.draw.rect(screen, (100, 255, 110), bottom_rect, 4)
      

    pygame.draw.line(screen, (100, 180, 160), (x + 15, center), (x + PIPE_W - 15, center), 2)


def draw_peter():
    global bird_twitch, bird_twitch_timer

    bird_twitch_timer -= clock.get_time() / 1000

    if bird_twitch_timer <= 0:
        bird_twitch = random.uniform(-8, 8)
        bird_twitch_timer = random.uniform(0.1, 0.35)

    angle = max(-28, min(28, -bird_velocity * 0.11))
    angle += bird_twitch

    if peter_img:
        width = int(76 * (1 + math.sin(bird_phase * 12) * 0.04))
        height = int(76 * (1 - math.sin(bird_phase * 12) * 0.025))

        sprite = pygame.transform.smoothscale(peter_img, (width, height))

        sprite = pygame.transform.rotate(sprite, angle)

        rect = sprite.get_rect(center=(BIRD_X, int(bird_y)))

        screen.blit(sprite, rect)
    else:
        pygame.draw.circle(screen, (255, 205, 80), (BIRD_X, int(bird_y)), 20)


def pointer_down(x, y):
    global dragging, drag_y

    if state in ("menu", "over"):
        start()
        return

    if state == "playing":
        dragging = True
        drag_y = y

        pipe = next_pipe()
        if pipe:
            move_gap(pipe, drag_y)


def pointer_move(x, y):
    global drag_y

    if state == "playing" and dragging:
        drag_y = y


def pointer_up():
    global dragging
    dragging = False

    for pipe in pipes:
        pipe["target"] = None


def end_game():
    global state, best, dragging

    state = "over"
    best = max(best, score)
    dragging = False


def update_bird(dt):
    global bird_y, bird_velocity, bird_target_y
    global bird_decision_timer, bird_pause_timer


  
    global bird_phase

    bird_phase += dt
    bird_decision_timer -= dt
    bird_pause_timer = max(0, bird_pause_timer - dt)

    # 
    if bird_decision_timer <= 0:
        mood = random.random()

        if mood < 0.17:
            
            bird_target_y = random.choice([random.uniform(95, 160), random.uniform(H - 160, H - 95)])

        elif mood < 0.32:
        
            bird_target_y = bird_y + random.uniform(-35, 35)
            bird_pause_timer = random.uniform(0.1, 0.25)

        elif mood < 0.48:
            
            bird_target_y = bird_y + random.uniform(-175, 175)

        else:
            
            bird_target_y = bird_y + random.uniform(-115, 115)

        bird_target_y = max(90, min(H - 90, bird_target_y))

        bird_decision_timer = random.uniform(0.35, 1.15)

    if bird_pause_timer > 0:
        bird_velocity *= max(0, 1 - dt * 7)
    else:
        acceleration = (bird_target_y - bird_y) * 4.5
        acceleration -= bird_velocity * 2.6
        bird_velocity += acceleration * dt

    bird_velocity = max(-190, min(190, bird_velocity))

    bird_y += bird_velocity * dt

    if bird_y < 25:
        bird_y = 25
        bird_velocity = abs(bird_velocity) * 0.5

    elif bird_y > H - 25:
        bird_y = H - 25
        bird_velocity = -abs(bird_velocity) * 0.5


def update(dt):
    global elapsed, spawn_timer, score

    if state != "playing":
        return

    elapsed += dt
    update_bird(dt)

    speed = PIPE_SPEED + min(45, elapsed * 1.2)

    if dragging:
        pipe = next_pipe()
        if pipe:
            move_gap(pipe, drag_y)

    for pipe in pipes:
        pipe["x"] -= speed * dt

        if pipe["target"] is not None:
            difference = pipe["target"] - pipe["center"]
            pipe["center"] += difference * min(1, dt * 5)

        if pipe["x"] + PIPE_W < BIRD_X and not pipe["scored"]:
            pipe["scored"] = True
            score += 1

    spawn_timer += dt
    interval = max(2.35, 2.8 - elapsed * 0.002)

    if spawn_timer >= interval:
        spawn_timer = 0
        pipes.append(make_pipe(W + 30))

    pipes[:] = [p for p in pipes if p["x"] > -PIPE_W]

    bird_rect = pygame.Rect(BIRD_X - BIRD_SIZE, int(bird_y) - BIRD_SIZE, BIRD_SIZE * 2, BIRD_SIZE * 2)

    if bird_rect.top < 0 or bird_rect.bottom > H:
        end_game()
        return

    for pipe in pipes:
        if pipe["x"] < BIRD_X + BIRD_SIZE and pipe["x"] + PIPE_W > BIRD_X - BIRD_SIZE:
            top = pipe["center"] - pipe["gap"] / 2
            bottom = pipe["center"] + pipe["gap"] / 2

            if bird_rect.top < top or bird_rect.bottom > bottom:
                end_game()
                return


def draw_ui():
    draw_text("birby flap", FONT, CYAN, (105, 28))
    draw_text(f"score {score:03}", FONT, WHITE, (W - 140, 28))
    draw_text(f"best {best:03}", SMALL, WHITE, (W - 140, 58))

    if state == "playing":
        draw_text("HOLD + DRAG ANYWHERE TO MOVE THE NEXT GAP", SMALL, WHITE, (W // 2, H - 25))


def draw():
    draw_background()

    if state == "menu":
        draw_peter()

        draw_text("birby flap", BIG, CYAN, (W // 2, 180))
        draw_text("peter is not yo fren", FONT, WHITE, (W // 2, 260))
        draw_text("you control the pipes", FONT, WHITE, (W // 2, 305))
        draw_text("CLICK / TAP TO BEGIN", FONT, CYAN, (W // 2, 410))
        draw_text("hold and drag anywhere to move the gaps", SMALL, WHITE, (W // 2, 460))

        pygame.display.flip()
        return

    for pipe in pipes:
        draw_pipe(pipe)

    draw_peter()
    draw_ui()

    if dragging:
        pygame.draw.circle(screen, CYAN, (W - 35, 95), 8, 2)

    if state == "over":
        overlay = pygame.Surface((W, H), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        screen.blit(overlay, (0, 0))

        draw_text("gone", BIG, RED, (W // 2, 230))
        draw_text(f"score: {score}", FONT, WHITE, (W // 2, 320))
        draw_text(f"PERSONAL BEST: {best}", SMALL, WHITE, (W // 2, 365))
        draw_text("CLICK / TAP to restart", FONT, CYAN, (W // 2, 430))

    pygame.display.flip()


async def main():
    global dragging, drag_y

    running = True

    while running:
        dt = min(clock.tick(60) / 1000, 0.04)

        for event in pygame.event.get():

            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    pointer_down(*event.pos)

            elif event.type == pygame.MOUSEMOTION:
                if event.buttons[0]:
                    pointer_move(*event.pos)

            elif event.type == pygame.MOUSEBUTTONUP:
                if event.button == 1:
                    pointer_up()

            elif event.type == pygame.FINGERDOWN:
                pointer_down(int(event.x * W), int(event.y * H))

            elif event.type == pygame.FINGERMOTION:
                pointer_move(int(event.x * W), int(event.y * H))

            elif event.type == pygame.FINGERUP:
                pointer_up()

            elif event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    if state != "playing":
                        start()

                elif event.key == pygame.K_UP:
                    dragging = True
                    drag_y = max(100, drag_y - 35)

                elif event.key == pygame.K_DOWN:
                    dragging = True
                    drag_y = min(H - 100, drag_y + 35)

            elif event.type == pygame.KEYUP:
                if event.key in (pygame.K_UP, pygame.K_DOWN):
                    pointer_up()

        update(dt)
        draw()
        await asyncio.sleep(0)

    pygame.quit()


if __name__ == "__main__":
    asyncio.run(main())
