import pygame, random, os
from pygame import Rect
from config import FPS
from context import WIDTH, HEIGHT, screen, FONT, FONT_BIG
from utils import draw_text, wrap_text, draw_panel, draw_errors, check_quit
from riddles_data import RIDDLES

class RiddleScene:
    def __init__(self, gs):
        self.gs = gs
        self.order = random.sample(RIDDLES, 2)
        self.current = 0
        self.input = ""

    def handle_char(self, e):
        if e.key == pygame.K_BACKSPACE:
            self.input = self.input[:-1]
        elif e.key == pygame.K_RETURN:
            self.validate()
        else:
            ch = e.unicode
            if ch.isprintable():
                self.input += ch

    def validate(self):
        q, ans = self.order[self.current]
        if self.input.strip().lower() in ans:
            self.current += 1
            self.input = ""
            if self.current >= len(self.order):
                self.gs.scene_index = 6  # Nouvelle victoire horreur
        else:
            self.gs.fail()
            self.input = ""

    def run(self):
        clock = pygame.time.Clock()
        while self.gs.scene_index == 2:
            check_quit()
            for e in pygame.event.get():
                if e.type == pygame.KEYDOWN:
                    self.handle_char(e)

            # --- Thème horreur ---
            try:
                bg_img = pygame.image.load(os.path.join("assets", "background.jpg")).convert()
                bg_img = pygame.transform.smoothscale(bg_img, (WIDTH, HEIGHT))
                screen.blit(bg_img, (0, 0))
            except:
                screen.fill((30, 10, 10))  # fond sombre si image manquante

            draw_panel("ÉPREUVE 2 : DEVINETTES", color=(60, 20, 20))

            if self.current < len(self.order):
                q, _ = self.order[self.current]
                y = 100
                for line in wrap_text(q, WIDTH - 32, FONT_BIG):
                    draw_text(screen, line, (16, y), (220, 220, 220), FONT_BIG)
                    y += 36
                pygame.draw.rect(screen, (60, 20, 20), Rect(16, y + 8, WIDTH - 32, 44), border_radius=8)
                draw_text(screen, self.input or "Réponse...", (24, y + 16), (220, 220, 220))

            draw_errors(self.gs.errors)
            pygame.display.flip()
            clock.tick(FPS)
