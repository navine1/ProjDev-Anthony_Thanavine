import random
import pygame
from config import OGRE_SPAWN_STEPS, FPS
from context import WIDTH, HEIGHT, screen, FONT, FONT_BIG
from utils import draw_text, draw_ogre, check_quit

class IntroScene:
    def __init__(self, gs):
        self.gs = gs
        # Charger l'image de fond si elle existe
        try:
            self.bg_img = pygame.transform.smoothscale(self.bg_img, (WIDTH, HEIGHT))
        except:
            self.bg_img = None

        # Animations d'horreur
        self.title_glow = 0
        self.title_glow_dir = 1
        self.blood_drips = []  # Gouttes de sang qui tombent
        self.horror_particles = []  # Particules d'horreur
        self.flicker_timer = 0
        self.red_overlay_alpha = 0
        self.overlay_dir = 1

        # Initialiser quelques gouttes de sang
        for i in range(5):
            self.blood_drips.append({
                'x': random.randint(0, WIDTH),
                'y': random.randint(-100, 0),
                'speed': random.uniform(1, 3),
                'size': random.uniform(2, 6),
                'alpha': random.randint(100, 255)
            })

        # Particules d'horreur (brume, cendres)
        for i in range(20):
            self.horror_particles.append({
                'x': random.randint(0, WIDTH),
                'y': random.randint(0, HEIGHT),
                'speed_x': random.uniform(-0.5, 0.5),
                'speed_y': random.uniform(-0.3, -0.1),
                'size': random.uniform(3, 8),
                'alpha': random.randint(50, 150),
                'life': random.uniform(100, 300)
            })

    def run(self):
        clock = pygame.time.Clock()
        while self.gs.scene_index == 0:
            check_quit()

            # Fond sombre et lugubre
            screen.fill((10, 10, 15))  # Fond très sombre

            # Effet de clignotement aléatoire (comme des lumières qui s'éteignent)
            self.flicker_timer += 1
            if random.randint(1, 100) < 5:  # 5% de chance de clignoter
                screen.fill((5, 5, 8))  # Plus sombre pendant le clignotement

            # Overlay rouge pulsant pour l'ambiance d'horreur
            self.red_overlay_alpha += self.overlay_dir * 2
            if self.red_overlay_alpha > 30:
                self.overlay_dir = -1
            elif self.red_overlay_alpha < 0:
                self.overlay_dir = 1

            if int(self.red_overlay_alpha) > 0:
                red_overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                red_overlay.fill((150, 0, 0, int(self.red_overlay_alpha)))
                screen.blit(red_overlay, (0, 0))

            # Mettre à jour les gouttes de sang
            for drip in self.blood_drips[:]:
                drip['y'] += drip['speed']
                if drip['y'] > HEIGHT:
                    drip['y'] = random.randint(-100, -10)
                    drip['x'] = random.randint(0, WIDTH)

            # Dessiner les gouttes de sang
            for drip in self.blood_drips:
                pygame.draw.circle(screen, (drip['alpha'], 0, 0), (int(drip['x']), int(drip['y'])), int(drip['size']))
                # Traînée de sang
                pygame.draw.line(screen, (drip['alpha'] // 2, 0, 0),
                                 (int(drip['x']), int(drip['y'])),
                                 (int(drip['x']), int(drip['y'] - drip['size'] * 3)), 2)

            # Mettre à jour les particules d'horreur
            for particle in self.horror_particles[:]:
                particle['x'] += particle['speed_x']
                particle['y'] += particle['speed_y']
                particle['life'] -= 1

                if particle['life'] <= 0 or particle['y'] < -10:
                    particle['x'] = random.randint(0, WIDTH)
                    particle['y'] = HEIGHT + 10
                    particle['life'] = random.uniform(100, 300)

            # Dessiner les particules d'horreur (brume/cendres)
            for particle in self.horror_particles:
                if particle['life'] > 0:
                    alpha = int(particle['alpha'] * (particle['life'] / 300))
                    pygame.draw.circle(screen, (alpha, alpha // 2, alpha // 3),
                                       (int(particle['x']), int(particle['y'])), int(particle['size']))

            # Animation du titre avec effet de sang
            self.title_glow += self.title_glow_dir * 4
            if self.title_glow > 150:
                self.title_glow_dir = -1
            elif self.title_glow < -50:
                self.title_glow_dir = 1

            # Panneau principal avec effet de fissures
            panel_rect = pygame.Rect(50, 50, WIDTH - 100, HEIGHT - 100)
            pygame.draw.rect(screen, (20, 10, 10), panel_rect, border_radius=15)
            pygame.draw.rect(screen, (80, 20, 20), panel_rect, 3, border_radius=15)

            # Effet de fissures sur le panneau
            for i in range(3):
                crack_x = 50 + random.randint(0, WIDTH - 100)
                pygame.draw.line(screen, (40, 10, 10),
                                 (crack_x, 50), (crack_x + random.randint(-20, 20), HEIGHT - 50), 2)

            # Titre principal avec effet de sang qui coule
            title_color = (min(255, 150 + self.title_glow), max(0, 20 + self.title_glow // 4),
                           max(0, 20 + self.title_glow // 4))
            draw_text(screen, "LABYRINTHE DE SHREK", (WIDTH // 2, 120), title_color, FONT_BIG, center=True)

            # Effet de gouttes de sang sur le titre
            for i in range(3):
                drip_x = WIDTH // 2 + random.randint(-100, 100)
                pygame.draw.line(screen, (120, 0, 0),
                                 (drip_x, 120), (drip_x + random.randint(-5, 5), 140), 2)

            # Sous-titre effrayant
            draw_text(screen, "TU N'EN SORTIRAS PAS VIVANT...", (WIDTH // 2, 160), (200, 50, 50), FONT, center=True)

            # Instructions dans des boîtes sombres
            instructions = [
                f"• Shrek apparaîtra {OGRE_SPAWN_STEPS} pas après ton premier mouvement",
                "• Évite les murs et trouve la sortie rouge",
                "• 5 erreurs ou être attrapé = MORT",
                "• Utilise les flèches directionnelles ou WASD pour te déplacer",
            ]

            y_offset = 220
            for i, instruction in enumerate(instructions):
                # Boîte pour chaque instruction avec effet sombre
                box_rect = pygame.Rect(80, y_offset + i * 35, WIDTH - 160, 30)
                box_color = (30, 10, 10) if i % 2 == 0 else (25, 15, 15)
                pygame.draw.rect(screen, box_color, box_rect, border_radius=8)
                pygame.draw.rect(screen, (80, 30, 30), box_rect, 2, border_radius=8)
                draw_text(screen, instruction, (90, y_offset + i * 35 + 5), (220, 150, 150), FONT)

            # Bouton de démarrage avec effet de pulsation rouge (dimension dynamique)
            start_y = HEIGHT - 150
            label = "ENTRÉE POUR ENTRER EN ENFER"
            text_w, text_h = FONT_BIG.size(label)
            pad_x, pad_y = 40, 16
            start_rect = pygame.Rect(WIDTH // 2 - (text_w // 2) - pad_x,
                                     start_y,
                                     text_w + 2 * pad_x,
                                     text_h + 2 * pad_y)

            # Effet de pulsation rouge
            pulse_effect = int(30 * abs(pygame.time.get_ticks() % 3000 - 1500) / 1500)
            button_color = (min(255, 80 + pulse_effect), max(0, 20 - pulse_effect // 2), max(0, 20 - pulse_effect // 2))

            pygame.draw.rect(screen, button_color, start_rect, border_radius=12)
            pygame.draw.rect(screen, (120, 40, 40), start_rect, 3, border_radius=12)

            # Texte du bouton avec effet de sang
            button_text_color = (min(255, 200 + pulse_effect), max(100, 150 - pulse_effect),
                                 max(100, 150 - pulse_effect))
            draw_text(screen, label, (WIDTH // 2, start_rect.centery - text_w // 2 + 4), button_text_color,
                      FONT_BIG, center=True)

            # Ogre décoratif en arrière-plan avec effet de rougeoiement
            ogre_glow = int(20 * abs(pygame.time.get_ticks() % 2000 - 1000) / 1000)
            draw_ogre(WIDTH - 150, HEIGHT - 50)

            # Effet de rougeoiement autour de l'ogre
            for i in range(3):
                glow_radius = 100 + ogre_glow + i * 20
                glow_surface = pygame.Surface((glow_radius * 2, glow_radius * 2), pygame.SRCALPHA)
                pygame.draw.circle(glow_surface, (100 - ogre_glow, 0, 0, 30), (glow_radius, glow_radius), glow_radius)
                screen.blit(glow_surface, (WIDTH - 150 - glow_radius, HEIGHT - 50 - glow_radius))

            # Démarrer le jeu quand on appuie sur Entrée
            for e in pygame.event.get():
                if e.type == pygame.KEYDOWN and e.key == pygame.K_RETURN:
                    self.gs.scene_index = 1

            pygame.display.flip()
            clock.tick(FPS)
