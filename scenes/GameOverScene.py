import pygame, random, os
from config import FPS, ERRORS_MAX
from context import WIDTH, HEIGHT, screen, FONT, FONT_BIG
from utils import draw_text, check_quit, get_shrek_creep_img
from audio_service import stop_theme, play_theme, play_fail_sound

class GameOverScene:
    def __init__(self, gs):
        self.gs = gs
        # Effets d'horreur pour Game Over
        self.blood_drips = []
        self.horror_particles = []
        self.flicker_timer = 0
        self.red_overlay_alpha = 0
        self.overlay_dir = 1
        self.shake_intensity = 0
        self.shake_duration = 30

        # Initialiser les gouttes de sang
        for i in range(8):
            self.blood_drips.append({
                'x': random.randint(0, WIDTH),
                'y': random.randint(-100, 0),
                'speed': random.uniform(2, 4),
                'size': random.uniform(3, 8),
                'alpha': random.randint(150, 255)
            })

        # Particules d'horreur
        for i in range(25):
            self.horror_particles.append({
                'x': random.randint(0, WIDTH),
                'y': random.randint(0, HEIGHT),
                'speed_x': random.uniform(-1, 1),
                'speed_y': random.uniform(-1.5, -0.5),
                'size': random.uniform(4, 10),
                'alpha': random.randint(80, 200),
                'life': random.uniform(150, 400)
            })

    def run(self):
        stop_theme()
        fail_sound = pygame.mixer.Sound(os.path.join("assets", "song", "Fail.mp3"))
        fail_sound.play()
        duration = fail_sound.get_length()
        start_time = pygame.time.get_ticks()
        shrek_creep_img = get_shrek_creep_img()
        clock = pygame.time.Clock()

        while self.gs.scene_index == 5:
            check_quit()
            win_w, win_h = screen.get_size()

            # Fond du thème
            try:
                bg_img = pygame.image.load("assets/background.jpg").convert()
                bg_img = pygame.transform.smoothscale(bg_img, (win_w, win_h))
                screen.blit(bg_img, (0, 0))
            except:
                screen.fill((5, 0, 0))

            # Recharger l'image si nécessaire
            if shrek_creep_img is not None and (
                shrek_creep_img.get_width() != win_w or shrek_creep_img.get_height() != win_h
            ):
                shrek_creep_img = get_shrek_creep_img()

            # Fond ultra-sombre
            screen.fill((5, 0, 0))

            # Effet de shake intense
            shake_x = 0
            shake_y = 0
            if self.shake_duration > 0:
                shake_x = random.randint(-self.shake_intensity, self.shake_intensity)
                shake_y = random.randint(-self.shake_intensity, self.shake_intensity)
                self.shake_duration -= 1
                self.shake_intensity = max(0, self.shake_intensity - 2)

            # Image Shrek creep avec shake
            if shrek_creep_img is not None:
                shrink_factor = 0.7
                new_w = int(win_w * shrink_factor)
                new_h = int(win_h * shrink_factor)
                shrek_creep_small = pygame.transform.smoothscale(shrek_creep_img, (new_w, new_h))
                x_pos = (win_w - new_w) // 2 + shake_x
                y_pos = (win_h - new_h) // 2 + shake_y
                screen.blit(shrek_creep_small, (x_pos, y_pos))

                # Overlay rouge intense pulsant
                self.red_overlay_alpha += self.overlay_dir * 3
                if self.red_overlay_alpha > 100:
                    self.overlay_dir = -1
                elif self.red_overlay_alpha < 20:
                    self.overlay_dir = 1

                if int(self.red_overlay_alpha) > 0:
                    red_overlay = pygame.Surface((win_w, win_h), pygame.SRCALPHA)
                    red_overlay.fill((200, 0, 0, int(self.red_overlay_alpha)))
                    screen.blit(red_overlay, (0, 0))
            else:
                # Message d'erreur stylisé
                error_rect = pygame.Rect(win_w // 2 - 200, win_h // 2 - 50, 400, 100)
                pygame.draw.rect(screen, (80, 10, 10), error_rect, border_radius=10)
                pygame.draw.rect(screen, (200, 50, 50), error_rect, 3, border_radius=10)
                draw_text(screen, "Erreur : shrek_creep.png introuvable",
                          (win_w // 2, win_h // 2), (255, 100, 100), FONT_BIG, center=True)

            # Mettre à jour les gouttes de sang
            for drip in self.blood_drips[:]:
                drip['y'] += drip['speed']
                if drip['y'] > HEIGHT:
                    drip['y'] = random.randint(-100, -10)
                    drip['x'] = random.randint(0, WIDTH)

            # Dessiner les gouttes de sang
            for drip in self.blood_drips:
                pygame.draw.circle(screen, (drip['alpha'], 0, 0),
                                   (int(drip['x']), int(drip['y'])), int(drip['size']))
                pygame.draw.line(screen, (drip['alpha'] // 2, 0, 0),
                                 (int(drip['x']), int(drip['y'])),
                                 (int(drip['x']), int(drip['y'] - drip['size'] * 5)), 3)

            # Mettre à jour les particules d'horreur
            for particle in self.horror_particles[:]:
                particle['x'] += particle['speed_x']
                particle['y'] += particle['speed_y']
                particle['life'] -= 1
                if particle['life'] <= 0 or particle['y'] < -10:
                    particle['x'] = random.randint(0, WIDTH)
                    particle['y'] = HEIGHT + 10
                    particle['life'] = random.uniform(150, 400)

            # Dessiner les particules d'horreur
            for particle in self.horror_particles:
                if particle['life'] > 0:
                    alpha = int(particle['alpha'] * (particle['life'] / 400))
                    pygame.draw.circle(screen, (alpha // 2, alpha // 4, alpha // 6),
                                       (int(particle['x']), int(particle['y'])), int(particle['size']))

            # Panneau Game Over
            panel_rect = pygame.Rect(50, 50, win_w - 100, 150)
            pygame.draw.rect(screen, (40, 5, 5), panel_rect, border_radius=15)
            pygame.draw.rect(screen, (120, 20, 20), panel_rect, 4, border_radius=15)

            for i in range(5):
                crack_x = 50 + random.randint(0, win_w - 100)
                pygame.draw.line(screen, (60, 10, 10),
                                 (crack_x, 50), (crack_x + random.randint(-30, 30), HEIGHT - 100), 3)

            draw_text(screen, "MORT", (win_w // 2, 80), (255, 50, 50), FONT_BIG, center=True)
            draw_text(screen, "SHREK T'A DÉVORÉ...", (win_w // 2, 120), (200, 0, 0), FONT_BIG, center=True)
            draw_text(screen, "TON ÂME LUI APPARTIENT MAINTENANT",
                      (win_w // 2, 150), (150, 50, 50), FONT, center=True)

            # Bouton restart
            label = "ENTRÉE POUR RENAÎTRE DANS L'ENFER"
            text_w, text_h = FONT_BIG.size(label)
            pad_x, pad_y = 40, 24
            restart_rect = pygame.Rect(
                win_w // 2 - (text_w // 2) - pad_x,
                win_h - 120,
                text_w + 2 * pad_x,
                text_h + 2 * pad_y
            )
            pulse_effect = int(40 * abs(pygame.time.get_ticks() % 2000 - 1000) / 1000)
            button_color = (
                min(255, 60 + pulse_effect),
                max(0, 20 - pulse_effect // 2),
                max(0, 20 - pulse_effect // 2)
            )

            pygame.draw.rect(screen, button_color, restart_rect, border_radius=12)
            pygame.draw.rect(screen, (140, 40, 40), restart_rect, 3, border_radius=12)

            # Texte du bouton
            button_text_color = (
                min(255, 200 + pulse_effect),
                max(100, 150 - pulse_effect),
                max(100, 150 - pulse_effect)
            )
            draw_text(screen, label,
                      (win_w // 2, restart_rect.centery - text_h // 2 + 6),
                      button_text_color, FONT_BIG, center=True)

            # Stats
            stats_y = win_h - 200
            draw_text(screen, f"Niveau de mort: {self.gs.level}",
                      (win_w // 2, stats_y), (180, 100, 100), FONT, center=True)
            draw_text(screen, f"Erreurs fatales: {self.gs.errors}/{ERRORS_MAX}",
                      (win_w // 2, stats_y + 30), (180, 100, 100), FONT, center=True)

            pygame.display.flip()
            clock.tick(FPS)

            if pygame.time.get_ticks() - start_time > duration * 1000:
                if pygame.key.get_pressed()[pygame.K_RETURN]:
                    play_theme()
                    from main import main
                    main()
