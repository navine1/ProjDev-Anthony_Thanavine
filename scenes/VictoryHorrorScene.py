import pygame, random
from config import FPS
from context import WIDTH, HEIGHT, screen, FONT, FONT_BIG
from utils import draw_text, check_quit

class VictoryHorrorScene:
    def __init__(self, gs):
        self.gs = gs
        self.blood_drips = []
        self.horror_particles = []
        self.red_overlay_alpha = 0
        self.overlay_dir = 1

        for i in range(8):
            self.blood_drips.append({
                'x': random.randint(0, WIDTH),
                'y': random.randint(-100, 0),
                'speed': random.uniform(1, 2),
                'size': random.uniform(3, 8),
                'alpha': random.randint(120, 200)
            })
        for i in range(20):
            self.horror_particles.append({
                'x': random.randint(0, WIDTH),
                'y': random.randint(0, HEIGHT),
                'speed_x': random.uniform(-0.5, 0.5),
                'speed_y': random.uniform(-0.3, -0.1),
                'size': random.uniform(3, 8),
                'alpha': random.randint(50, 120),
                'life': random.uniform(100, 250)
            })

    def run(self):
        clock = pygame.time.Clock()
        while self.gs.scene_index == 6:
            check_quit()
            for e in pygame.event.get():
                if e.type == pygame.KEYDOWN:
                    if e.key == pygame.K_RETURN:
                        # Retour à l'accueil
                        self.gs.errors = 0
                        self.gs.level = 1
                        self.gs.flash_red = 0
                        self.gs.scene_index = 0
                    elif e.key == pygame.K_q:
                        pygame.quit()
                        import sys
                        sys.exit(0)

            screen.fill((20, 10, 10))
            self.red_overlay_alpha += self.overlay_dir * 2
            if self.red_overlay_alpha > 40:
                self.overlay_dir = -1
            elif self.red_overlay_alpha < 0:
                self.overlay_dir = 1
            if int(self.red_overlay_alpha) > 0:
                red_overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                red_overlay.fill((120, 0, 0, int(self.red_overlay_alpha)))
                screen.blit(red_overlay, (0, 0))

            for drip in self.blood_drips:
                drip['y'] += drip['speed']
                if drip['y'] > HEIGHT:
                    drip['y'] = random.randint(-100, -10)
                    drip['x'] = random.randint(0, WIDTH)
                pygame.draw.circle(screen, (drip['alpha'], 0, 0),
                                   (int(drip['x']), int(drip['y'])), int(drip['size']))
                pygame.draw.line(screen, (drip['alpha'] // 2, 0, 0),
                                 (int(drip['x']), int(drip['y'])),
                                 (int(drip['x']), int(drip['y'] - drip['size'] * 3)), 2)

            for particle in self.horror_particles:
                particle['x'] += particle['speed_x']
                particle['y'] += particle['speed_y']
                particle['life'] -= 1
                if particle['life'] <= 0 or particle['y'] < -10:
                    particle['x'] = random.randint(0, WIDTH)
                    particle['y'] = HEIGHT + 10
                    particle['life'] = random.uniform(100, 250)
                alpha = int(particle['alpha'] * (particle['life'] / 250))
                pygame.draw.circle(screen, (alpha // 2, alpha // 4, alpha // 6),
                                   (int(particle['x']), int(particle['y'])), int(particle['size']))

            # Panneau dimensionné dynamiquement
            title_y = 120
            subtitle_y = 170
            hint1_y = 210
            hint2_y = 260
            bottom_y = hint2_y + FONT.get_height()
            padding_bottom = 28
            panel_rect = pygame.Rect(80, 80, WIDTH - 160, (bottom_y + padding_bottom) - 80)

            pygame.draw.rect(screen, (30, 10, 10), panel_rect, border_radius=15)
            pygame.draw.rect(screen, (120, 40, 40), panel_rect, 4, border_radius=15)
            for i in range(4):
                crack_x = 80 + random.randint(0, WIDTH - 160)
                pygame.draw.line(screen, (60, 10, 10),
                                 (crack_x, 80), (crack_x + random.randint(-20, 20), HEIGHT - 100), 2)

            draw_text(screen, "VICTOIRE !", (WIDTH // 2, title_y), (255, 60, 60), FONT_BIG, center=True)
            draw_text(screen, "Tu as survécu à l'enfer du labyrinthe...",
                      (WIDTH // 2, subtitle_y), (220, 120, 120), FONT_BIG, center=True)
            draw_text(screen, "Mais ce souvenir te hantera à jamais...",
                      (WIDTH // 2, hint1_y), (180, 80, 80), FONT, center=True)

            enter_label = "Entrée pour aller à l'accueil"
            quit_label = "Q pour quitter"
            base_y = hint2_y
            draw_text(screen, enter_label, (WIDTH // 2, base_y),
                      (255, 180, 180), FONT, center=True)
            draw_text(screen, quit_label, (WIDTH // 2, base_y + 32),
                      (255, 150, 150), FONT, center=True)

            pygame.display.flip()
            clock.tick(FPS)
