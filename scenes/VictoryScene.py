import pygame, random, os
from config import FPS
from context import WIDTH, HEIGHT, screen, FONT, FONT_BIG
from utils import draw_text, check_quit

class VictoryScene:
    def __init__(self, gs):
        self.gs = gs

    def run(self):
        blood_drips = []
        horror_particles = []
        red_overlay_alpha = 0
        overlay_dir = 1

        # Fond horreur
        bg_path = os.path.join("assets", "background.jpg")
        bg_img = None
        if os.path.exists(bg_path):
            bg_img = pygame.image.load(bg_path)
            bg_img = pygame.transform.smoothscale(bg_img, (WIDTH, HEIGHT))

        # Gouttes de sang
        for i in range(6):
            blood_drips.append({
                'x': random.randint(0, WIDTH),
                'y': random.randint(-80, 0),
                'speed': random.uniform(1, 2),
                'size': random.uniform(2, 6),
                'alpha': random.randint(120, 200)
            })

        # Particules d'horreur
        for i in range(18):
            horror_particles.append({
                'x': random.randint(0, WIDTH),
                'y': random.randint(0, HEIGHT),
                'speed_x': random.uniform(-0.5, 0.5),
                'speed_y': random.uniform(-0.3, -0.1),
                'size': random.uniform(3, 8),
                'alpha': random.randint(50, 120),
                'life': random.uniform(100, 250)
            })

        clock = pygame.time.Clock()
        while self.gs.scene_index == 4:
            check_quit()

            if bg_img:
                screen.blit(bg_img, (0, 0))
            else:
                screen.fill((30, 10, 10))

            # Overlay rouge pulsant
            red_overlay_alpha += overlay_dir * 2
            if red_overlay_alpha > 40:
                overlay_dir = -1
            elif red_overlay_alpha < 0:
                overlay_dir = 1
            if int(red_overlay_alpha) > 0:
                red_overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                red_overlay.fill((120, 0, 0, int(red_overlay_alpha)))
                screen.blit(red_overlay, (0, 0))

            # Gouttes de sang
            for drip in blood_drips:
                drip['y'] += drip['speed']
                if drip['y'] > HEIGHT:
                    drip['y'] = random.randint(-80, -10)
                    drip['x'] = random.randint(0, WIDTH)
                pygame.draw.circle(screen, (drip['alpha'], 0, 0),
                                   (int(drip['x']), int(drip['y'])), int(drip['size']))
                pygame.draw.line(screen, (drip['alpha'] // 2, 0, 0),
                                 (int(drip['x']), int(drip['y'])),
                                 (int(drip['x']), int(drip['y'] - drip['size'] * 3)), 2)

            # Particules d'horreur
            for particle in horror_particles:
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
            line1_y = 170
            line2_y = 210
            line3_y = 260
            bottom_y = line3_y + FONT.get_height()
            padding_bottom = 28
            panel_rect = pygame.Rect(80, 80, WIDTH - 160, (bottom_y + padding_bottom) - 80)

            pygame.draw.rect(screen, (30, 10, 10), panel_rect, border_radius=15)
            pygame.draw.rect(screen, (120, 40, 40), panel_rect, 4, border_radius=15)

            for i in range(4):
                crack_x = 80 + random.randint(0, WIDTH - 160)
                pygame.draw.line(screen, (60, 10, 10),
                                 (crack_x, 80), (crack_x + random.randint(-20, 20), HEIGHT - 100), 2)

            draw_text(screen, "VICTOIRE MAUDITE !", (WIDTH // 2, title_y), (255, 60, 60), FONT_BIG, center=True)
            draw_text(screen, "Tu as trouvé tous les objets maudits du marais.",
                      (WIDTH // 2, line1_y), (220, 120, 120), FONT_BIG, center=True)
            draw_text(screen, "Mais le marais te hantera à jamais...",
                      (WIDTH // 2, line2_y), (180, 80, 80), FONT, center=True)
            draw_text(screen, "Entrée pour rejouer.",
                      (WIDTH // 2, line3_y), (255, 180, 180), FONT, center=True)

            if pygame.key.get_pressed()[pygame.K_RETURN]:
                # Réinitialise l'état et relance le labyrinthe sans relancer tout le script
                self.gs.errors = 0
                self.gs.level = 1
                self.gs.flash_red = 0
                self.gs.scene_index = 1

            pygame.display.flip()
            clock.tick(FPS)
