import asyncio
import math
import os
import random
import pygame

pygame.init()

W, H = 960, 600
screen = pygame.display.set_mode((W, H))
pygame.display.set_caption("birb")

clock = pygame.time.Clock()
BASE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(BASE, "assets")

FONT = pygame.font.Font(None, 34)
BIG = pygame.font.Font(None, 82)
SMALL = pygame.font.Font(None, 22)

BG = (15, 17, 24)
WHITE = (240, 240, 230)
CYAN = (90, 245, 220)
RED = (255, 90, 110)


# ASSets
def load_image(name):
    path = os.path.join(ASSETS, name)
    try:
        return pygame.image.load(path).convert_alpha()
    except (pygame.error, FileNotFoundError):
        print("Missing asset:", path)
        return None


steven_img = load_image("Peter.png")
pipe_img = load_image("Pipey.png")


try:
    background_img = pygame.image.load(os.path.join(ASSETS, "background.jpg")).convert()
except (pygame.error, FileNotFoundError):
    background_img = None

if steven_img:
    steven_img = pygame.transform.smoothscale(steven_img, (76, 76))

PIPE_W = 82
PIPE_SPEED = 240
START_GAP = 195
BIRD_X = 220


state = "menu"
score = 0
best = 0
elapsed = 0
bird_y = H / 2
bird_phase = 0
spawn_timer = 0
pipes = []
selected = None
pointer_y = None
bg_offset = 0


def draw_text(value, font, color, pos):
    image = font.render(str(value), True, color)
    screen.blit(image, image.get_rect(center=pos))


def draw_background():
    global bg_offset

    if background_img:
        image = pygame.transform.smoothscale(background_img, (W + 80, H))

        bg_offset = (bg_offset + 9 / 60) % 80
        screen.blit(image, (-int(bg_offset), 0))
        screen.blit(image, (W - int(bg_offset), 0))

        shade = pygame.Surface((W, H), pygame.SRCALPHA)
        shade.fill((8, 13, 18, 85))
        screen.blit(shade, (0, 0))

    else:
        screen.fill(BG)
        for x in range(0, W, 48):
            pygame.draw.line(screen, (30, 38, 45), (x, 0), (x, H))
        for y in range(0, H, 48):
            pygame.draw.line(screen, (30, 38, 45), (0, y), (W, y))

    # Film grain
    for _ in range(35):
        x = random.randrange(W)
        y = random.randrange(H)
        pygame.draw.circle(screen, (150, 160, 150), (x, y), 1)


def make_pipe(x):
    gap = max(145, START_GAP - elapsed * 0.9)
    margin = 90 + gap / 2
    center = random.uniform(margin, H - margin)

    return {"x": float(x), "center": center, "gap": gap, "scored": False}


def reset():
    global pipes, score, elapsed, bird_y, bird_phase
    global spawn_timer, selected, bg_offset

    pipes = [make_pipe(W + 180)]
    score = 0
    elapsed = 0
    bird_y = H / 2
    bird_phase = 0
    spawn_timer = 0
    selected = None
    bg_offset = 0


def start():
    global state
    reset()
    state = "playing"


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
        # The pipes cap must face the opening
        top = pygame.transform.flip(pipe_img, False, True)
        top = pygame.transform.smoothscale(top, (PIPE_W, top_h))

        bottom = pygame.transform.smoothscale(pipe_img, (PIPE_W, bottom_h))

        screen.blit(top, top_rect)
        screen.blit(bottom, bottom_rect)

    else:
        pygame.draw.rect(screen, (35, 160, 65), top_rect)
        pygame.draw.rect(screen, (35, 160, 65), bottom_rect)
        pygame.draw.rect(screen, (100, 255, 110), top_rect, 4)
        pygame.draw.rect(screen, (100, 255, 110), bottom_rect, 4)

    # Pipe gap highlight cuz c
    pygame.draw.line(screen, CYAN, (x, center - gap // 2), (x + PIPE_W, center - gap // 2), 2)

    pygame.draw.line(screen, CYAN, (x, center + gap // 2), (x + PIPE_W, center + gap // 2), 2)


def draw_steven():
    global bird_phase

    bob = math.sin(bird_phase * 8) * 5

    # s q u a s h
    width = int(76 * (1 + math.sin(bird_phase * 12) * 0.055))
    height = int(76 * (1 - math.sin(bird_phase * 12) * 0.035))

    if steven_img:
        sprite = pygame.transform.smoothscale(steven_img, (width, height))

        angle = math.sin(bird_phase * 5) * 11
        sprite = pygame.transform.rotate(sprite, angle)

        rect = sprite.get_rect(center=(BIRD_X, int(bird_y + bob)))
        screen.blit(sprite, rect)

    else:
        pygame.draw.circle(screen, (255, 205, 80), (BIRD_X, int(bird_y + bob)), 20)

    for i in range(3):
        pygame.draw.circle(screen, (170, 190, 170), (BIRD_X - 30 - i * 10, int(bird_y + bob)), max(1, 4 - i))


def move_selected(y):
    if selected is None or selected >= len(pipes):
        return

    pipe = pipes[selected]
    margin = 55 + pipe["gap"] / 2

    pipe["center"] = max(margin, min(H - margin, y))


def pointer_down(x, y):
    global selected, state, pointer_y

    if state in ("menu", "over"):
        start()
        return

    if state == "playing":
        pointer_y = y

        if not pipes:
            return

        closest = min(range(len(pipes)), key=lambda i: abs(pipes[i]["x"] + PIPE_W / 2 - x))

        if abs(pipes[closest]["x"] + PIPE_W / 2 - x) < 180:
            selected = closest
            move_selected(y)


def pointer_move(x, y):
    global pointer_y

    if state == "playing" and selected is not None:
        pointer_y = y
        move_selected(y)


def pointer_up():
    global selected, pointer_y
    selected = None
    pointer_y = None


def end_game():
    global state, best, selected

    state = "over"
    best = max(best, score)
    selected = None


def update(dt):
    global elapsed, bird_y, bird_phase
    global spawn_timer, score

    if state != "playing":
        return

    elapsed += dt
    bird_phase += dt

    # government controlling the birbs system
    bird_y = H / 2 + math.sin(elapsed * 1.65) * 90 + math.sin(elapsed * 0.55) * 35

    speed = PIPE_SPEED + min(150, elapsed * 3)

    for pipe in pipes:
        pipe["x"] -= speed * dt

        if pipe["x"] + PIPE_W < BIRD_X and not pipe["scored"]:
            pipe["scored"] = True
            score += 1

    spawn_timer += dt
    interval = max(1.35, 2.05 - elapsed * 0.006)

    if spawn_timer >= interval:
        spawn_timer = 0
        pipes.append(make_pipe(W + 30))

    pipes[:] = [p for p in pipes if p["x"] > -PIPE_W]

    # collision kaboon
    if bird_y - 25 < 0 or bird_y + 25 > H:
        end_game()
        return

    # pipe
    bird_rect = pygame.Rect(BIRD_X - 20, int(bird_y) - 20, 40, 40)

    for pipe in pipes:
        if pipe["x"] < BIRD_X + 20 and pipe["x"] + PIPE_W > BIRD_X - 20:

            top = pipe["center"] - pipe["gap"] / 2
            bottom = pipe["center"] + pipe["gap"] / 2

            if bird_rect.top < top or bird_rect.bottom > bottom:
                end_game()
                return


def draw_ui():
    draw_text("Birby Flap", FONT, CYAN, (100, 28))
    draw_text(f"scöre {score:03}", FONT, WHITE, (W - 140, 28))
    draw_text(f"ßest {best:03}", SMALL, WHITE, (W - 140, 58))

    if state == "playing":
        draw_text("drag the pipes pwease", SMALL, WHITE, (W // 2, 30))


def draw():
    draw_background()

    if state == "menu":
        draw_steven()

        draw_text("birby flap", BIG, CYAN, (W // 2, 180))
        draw_text("peter is not yo fren", FONT, WHITE, (W // 2, 260))
        draw_text("pipes are", FONT, WHITE, (W // 2, 305))
        draw_text("CLICK / TAP to begin", FONT, CYAN, (W // 2, 410))
        draw_text("drag the gaps between pipes to move em", SMALL, WHITE, (W // 2, 460))

        pygame.display.flip()
        return

    for pipe in pipes:
        draw_pipe(pipe)

    draw_steven()
    draw_ui()

    if selected is not None and selected < len(pipes):
        pipe = pipes[selected]
        pygame.draw.circle(screen, CYAN, (int(pipe["x"] + PIPE_W / 2), int(pipe["center"])), 10, 2)

    if state == "over":
        overlay = pygame.Surface((W, H), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        screen.blit(overlay, (0, 0))

        draw_text("gone", BIG, RED, (W // 2, 230))
        draw_text(f"score: {score}", FONT, WHITE, (W // 2, 320))
        draw_text(f"PERSONAL BEST: {best}", SMALL, WHITE, (W // 2, 365))
        draw_text("CLICK / TAP for a restarr", FONT, CYAN, (W // 2, 430))

    pygame.display.flip()


async def main():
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

        update(dt)
        draw()
        await asyncio.sleep(0)

    pygame.quit()


if __name__ == "__main__":
    asyncio.run(main())
