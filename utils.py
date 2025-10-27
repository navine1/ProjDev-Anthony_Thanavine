import pygame, sys, random
from pygame import Rect
from config import TEXT, WHITE, YELLOW, ERRORS_MAX
from context import WIDTH, HEIGHT, screen, FONT, FONT_BIG

def draw_text(surf, text, pos, color=TEXT, font=FONT, center=False):
    img = font.render(text, True, color)
    r = img.get_rect()
    if center:
        r.center = pos
    else:
        r.topleft = pos
    surf.blit(img, r)

def wrap_text(text, width, font):
    words = text.split()
    lines, line = [], []
    for w in words:
        test = " ".join(line + [w])
        if font.size(test)[0] <= width:
            line.append(w)
        else:
            lines.append(" ".join(line))
            line = [w]
    if line:
        lines.append(" ".join(line))
    return lines

def draw_panel(title, color=(30, 70, 50)):
    pygame.draw.rect(screen, color, (0, 0, WIDTH, 64))
    pygame.draw.rect(screen, (40, 90, 60), (0, 64, WIDTH, 2))
    draw_text(screen, title, (16, 18), WHITE, FONT_BIG)

def draw_ogre(centerx, bottom):
    body = (70, 50, 50)
    pygame.draw.ellipse(screen, body, Rect(centerx - 70, bottom - 220, 140, 180))
    pygame.draw.circle(screen, body, (centerx, bottom - 250), 48)
    pygame.draw.polygon(screen, body,
                        [(centerx - 35, bottom - 285), (centerx - 55, bottom - 305), (centerx - 40, bottom - 260)])
    pygame.draw.polygon(screen, body,
                        [(centerx + 35, bottom - 285), (centerx + 55, bottom - 305), (centerx + 40, bottom - 260)])
    pygame.draw.circle(screen, YELLOW, (centerx - 15, bottom - 255), 6)
    pygame.draw.circle(screen, YELLOW, (centerx + 15, bottom - 255), 6)

def draw_errors(errs):
    label = "Vie restante:"
    label_w, _ = FONT_BIG.size(label)
    icon_w = 18
    gap = 16
    total_w = label_w + gap + ERRORS_MAX * icon_w
    margin_right = 24
    base_y = 18
    start_x = WIDTH - margin_right - total_w
    draw_text(screen, label, (start_x, base_y), (255, 255, 255), FONT_BIG)
    icons_x = start_x + label_w + gap
    alive_color = (180, 50, 60)
    lost_color = (60, 20, 20)
    for i in range(ERRORS_MAX):
        c = alive_color if i < ERRORS_MAX - errs else lost_color
        xi = icons_x + i * icon_w
        pygame.draw.polygon(screen, c, [(xi, 20), (xi + 8, 12), (xi + 18, 20), (xi + 8, 34)])

def check_quit():
    for e in pygame.event.get():
        if e.type == pygame.QUIT:
            pygame.quit()
            sys.exit(0)
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_ESCAPE:
                pygame.quit()
                sys.exit(0)
        pygame.event.post(e)

def get_shrek_creep_img():
    from context import screen  # éviter boucle d'import
    win_w, win_h = screen.get_size()
    try:
        img = pygame.image.load("assets/characters/shrek_creep.png").convert_alpha()
        return pygame.transform.smoothscale(img, (win_w, win_h))
    except Exception as e:
        print(f"Erreur chargement shrek_creep.png : {e}")
        return None
