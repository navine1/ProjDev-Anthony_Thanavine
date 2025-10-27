import pygame, random, os
from pygame import Rect
from collections import deque

from config import (
    CELL, LEVELS, ERRORS_MAX, OGRE_SPAWN_STEPS, FPS
)
from config import GREEN_BG  # utilisé fallback bg
from context import WIDTH, HEIGHT, screen, clock, FONT, FONT_BIG, shrek_img
from utils import draw_text, draw_errors, check_quit, get_shrek_creep_img
from state import generate_maze

class MazeScene:
    def __init__(self, gs):
        self.gs = gs
        self.cell = CELL
        self.done = False

        # Taille du labyrinthe selon le niveau pour difficulté progressive
        if gs.level == 1:
            size = 17  # Facile
        elif gs.level == 2:
            size = 27  # Moyen
        else:
            size = 37  # Difficile

        # Reprise éventuelle après succès du marais
        if self.gs.resume_maze_grid is not None:
            self.grid = self.gs.resume_maze_grid
            self.gs.resume_maze_grid = None
        else:
            self.grid = generate_maze(size, size)

        self.player = self.find_char("S")
        self.steps = 0
        self.step_limit = 600 + 200 * (gs.level - 1)

        # Ogre
        self.ogre = [1, 1]
        self.ogre_timer = 0
        self.ogre_speed = 16 if gs.level == 1 else 15 if gs.level == 2 else 12.5
        self.cached_path = []
        self.ogre_active = False
        self.moves_before_ogre = 0

        # centrer le labyrinthe
        grid_w = len(self.grid[0]) * self.cell
        grid_h = len(self.grid) * self.cell
        self.offset = ((WIDTH - grid_w) // 2, (HEIGHT - grid_h) // 2)

        # Effets d'horreur pour le labyrinthe
        self.horror_particles = []
        self.blood_stains = []
        self.flicker_timer = 0
        self.red_overlay_alpha = 0
        self.overlay_dir = 1

        # Initialiser les particules d'horreur
        for i in range(15):
            self.horror_particles.append({
                'x': random.randint(0, WIDTH),
                'y': random.randint(0, HEIGHT),
                'speed_x': random.uniform(-0.3, 0.3),
                'speed_y': random.uniform(-0.2, -0.05),
                'size': random.uniform(2, 5),
                'alpha': random.randint(30, 100),
                'life': random.uniform(80, 200)
            })

        # Ajouter des taches de sang sur les murs
        for _ in range(10):
            x = random.randint(0, len(self.grid[0]) - 1)
            y = random.randint(0, len(self.grid) - 1)
            if self.grid[y][x] == "#":  # Seulement sur les murs
                self.blood_stains.append({
                    'x': x, 'y': y,
                    'size': random.uniform(3, 8),
                    'alpha': random.randint(80, 150)
                })

    def find_char(self, ch):
        for y, r in enumerate(self.grid):
            x = r.find(ch)
            if x != -1:
                return [x, y]
        return [1, 1]

    def try_move(self, dx, dy):
        x, y = self.player
        nx, ny = x + dx, y + dy
        if self.grid[ny][nx] == "#":
            self.gs.fail()
            return
        self.player = [nx, ny]
        self.steps += 1
        self.moves_before_ogre += 1
        # apparition de Shrek après X pas
        if not self.ogre_active and self.moves_before_ogre >= OGRE_SPAWN_STEPS:
            self.ogre_active = True
            bx, by = x - dx * 2, y - dy * 2
            if 0 <= by < len(self.grid) and 0 <= bx < len(self.grid[0]) and self.grid[by][bx] != "#":
                self.ogre = [bx, by]
            else:
                # Shrek spawn au coin (1,1) si derrière est bloqué
                self.ogre = [1, 1]
        # MazeScene : transition
        if self.gs.errors >= ERRORS_MAX:
            # Sauvegarde du labyrinthe courant pour reprise après marais (si pas encore utilisé)
            if not self.gs.marsh_used and self.gs.saved_maze_grid is None:
                self.gs.saved_maze_grid = list(self.grid)
                self.gs.saved_level = self.gs.level
            # La destination (marais ou Game Over) est décidée dans GameState.fail
        elif self.grid[self.player[1]][self.player[0]] == "E":
            # Pas de délai: transition immédiate
            if self.gs.level < LEVELS:
                self.gs.level += 1
                # Demande de recharger MazeScene au prochain tick
                self.gs.reload_scene = True
                self.done = True
            else:
                self.gs.scene_index = 2
        elif self.steps > self.step_limit:
            self.gs.fail()

    def shortest_path(self, start, goal):
        q = deque([[start]])
        seen = {tuple(start)}
        while q:
            path = q.popleft()
            x, y = path[-1]
            if [x, y] == goal:
                return path
            for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
                nx, ny = x + dx, y + dy
                if 0 <= ny < len(self.grid) and 0 <= nx < len(self.grid[0]):
                    if self.grid[ny][nx] != "#" and (nx, ny) not in seen:
                        q.append(path + [[nx, ny]])
                        seen.add((nx, ny))
        return [start]

    def update_ogre(self):
        if not self.ogre_active:
            return
        self.ogre_timer += 1
        if self.ogre_timer >= self.ogre_speed:
            self.ogre_timer = 0
            # Shrek recalcul toujours son chemin → il bouge tout le temps
            self.cached_path = self.shortest_path(self.ogre, self.player)
            if len(self.cached_path) > 1:
                self.ogre = self.cached_path[1]
                self.cached_path = self.cached_path[1:]
        if self.ogre == self.player:
            self.gs.scene_index = 5

    def run(self):
        # Afficher le fond du thème
        try:
            bg_img = pygame.transform.smoothscale(bg_img, (WIDTH, HEIGHT))
            screen.blit(bg_img, (0, 0))
        except:
            screen.fill(GREEN_BG)

        while self.gs.scene_index == 1:
            check_quit()
            if self.gs.reload_scene or self.done or self.gs.scene_index != 1:
                return

            # Initialisation de shrek_dist pour éviter l'erreur
            shrek_dist = 999
            if self.ogre_active:
                shrek_dist = abs(self.player[0] - self.ogre[0]) + abs(self.player[1] - self.ogre[1])

            for e in pygame.event.get():
                if e.type == pygame.KEYDOWN:
                    # Ajout des touches w/a/s/d pour les déplacements
                    if e.key in (pygame.K_UP, pygame.K_z, pygame.K_w): self.try_move(0, -1)
                    if e.key in (pygame.K_DOWN, pygame.K_s): self.try_move(0, 1)
                    if e.key in (pygame.K_LEFT, pygame.K_q, pygame.K_a): self.try_move(-1, 0)
                    if e.key in (pygame.K_RIGHT, pygame.K_d): self.try_move(1, 0)
                elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                    # Bouton passer le labyrinthe (debug)
                    pass_btn = pygame.Rect(WIDTH - 220, HEIGHT - 80, 200, 60)
                    if pass_btn.collidepoint(e.pos):
                        self.gs.level = LEVELS
                        self.gs.scene_index = 2
                        return

            self.update_ogre()

            # Fond sombre et lugubre
            screen.fill((15, 10, 10))  # Fond rougeâtre sombre

            # Effet de clignotement aléatoire
            self.flicker_timer += 1
            if random.randint(1, 200) < 3:  # 1.5% de chance de clignoter
                screen.fill((8, 5, 5))  # Plus sombre pendant le clignotement

            # Overlay rouge pulsant pour l'ambiance d'horreur
            self.red_overlay_alpha += self.overlay_dir * 1.5
            if self.red_overlay_alpha > 25:
                self.overlay_dir = -1
            elif self.red_overlay_alpha < 0:
                self.overlay_dir = 1

            if int(self.red_overlay_alpha) > 0:
                red_overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                red_overlay.fill((80, 0, 0, int(self.red_overlay_alpha)))
                screen.blit(red_overlay, (0, 0))

            # Mettre à jour les particules d'horreur
            for particle in self.horror_particles[:]:
                particle['x'] += particle['speed_x']
                particle['y'] += particle['speed_y']
                particle['life'] -= 1

                if particle['life'] <= 0 or particle['y'] < -10:
                    particle['x'] = random.randint(0, WIDTH)
                    particle['y'] = HEIGHT + 10
                    particle['life'] = random.uniform(80, 200)

            # Effet flash rouge si on vient de prendre un dégât (plus intense)
            if hasattr(self.gs, "flash_red") and self.gs.flash_red > 0:
                overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                overlay.fill((255, 0, 0, 150))  # Plus intense
                screen.blit(overlay, (0, 0))
                self.gs.flash_red -= 1

            # Panneau avec thème d'horreur
            pygame.draw.rect(screen, (30, 10, 10), (0, 0, WIDTH, 64))
            pygame.draw.rect(screen, (80, 20, 20), (0, 64, WIDTH, 2))
            draw_text(screen, f"LABYRINTHE DE LA MORT - NIVEAU {self.gs.level}", (16, 18), (255, 100, 100), FONT_BIG)

            ox, oy = self.offset

            # Dessiner le labyrinthe avec thème d'horreur et coins arrondis
            for y, row in enumerate(self.grid):
                for x, ch in enumerate(row):
                    r = Rect(ox + x * self.cell, oy + y * self.cell, self.cell, self.cell)
                    if ch == "#":
                        # Murs avec effet de sang et coins arrondis
                        pygame.draw.rect(screen, (40, 15, 15), r, border_radius=4)
                        pygame.draw.rect(screen, (80, 30, 30), r, 2, border_radius=4)

                        # Ajouter des fissures sur certains murs
                        if random.randint(1, 10) == 1:
                            pygame.draw.line(screen, (60, 20, 20),
                                             (r.left + 2, r.top + 2), (r.right - 2, r.bottom - 2), 1)

                        # Effet d'ombre sur les murs
                        shadow = pygame.Surface((self.cell, self.cell), pygame.SRCALPHA)
                        shadow.fill((0, 0, 0, 30))
                        screen.blit(shadow, (r.left + 2, r.top + 2))
                    else:
                        # Chemins avec ambiance sombre et coins arrondis
                        pygame.draw.rect(screen, (25, 15, 10), r, border_radius=3)

                        # Effet de texture sur les chemins
                        if random.randint(1, 15) == 1:
                            pygame.draw.circle(screen, (30, 20, 15),
                                               (r.centerx, r.centery), random.randint(2, 4))

                        if ch == "E":
                            # Sortie avec effet de lumière sinistre et coins arrondis
                            pygame.draw.rect(screen, (100, 20, 20), r.inflate(-6, -6), border_radius=6)
                            # Effet de pulsation sur la sortie
                            pulse = int(20 * abs(pygame.time.get_ticks() % 1000 - 500) / 500)
                            pygame.draw.rect(screen, (150 + pulse, 50 + pulse // 2, 50 + pulse // 2),
                                             r.inflate(-8, -8), border_radius=8)

                            # Effet de halo autour de la sortie
                            halo_surface = pygame.Surface((self.cell + 10, self.cell + 10), pygame.SRCALPHA)
                            pygame.draw.circle(
                                halo_surface,
                                (200 + pulse, 100 + pulse // 2, 100 + pulse // 2, 50),
                                (self.cell // 2 + 5, self.cell // 2 + 5),
                                self.cell // 2 + 5
                            )
                            screen.blit(halo_surface, (r.left - 5, r.top - 5))

            # Dessiner les taches de sang sur les murs
            for stain in self.blood_stains:
                stain_rect = Rect(ox + stain['x'] * self.cell, oy + stain['y'] * self.cell,
                                  int(stain['size']), int(stain['size']))
                pygame.draw.circle(screen, (stain['alpha'], 0, 0), stain_rect.center, int(stain['size']))

            # Dessiner les particules d'horreur
            for particle in self.horror_particles:
                if particle['life'] > 0:
                    alpha = int(particle['alpha'] * (particle['life'] / 200))
                    pygame.draw.circle(screen, (alpha // 2, alpha // 4, alpha // 6),
                                       (int(particle['x']), int(particle['y'])), int(particle['size']))

            # Joueur avec effet de peur (tremblement léger)
            px, py = self.player
            player_shake_x = random.randint(-1, 1) if self.ogre_active else 0
            player_shake_y = random.randint(-1, 1) if self.ogre_active else 0

            center_x = ox + px * self.cell + self.cell // 2 + player_shake_x
            center_y = oy + py * self.cell + self.cell // 2 + player_shake_y
            radius = (self.cell - 8) // 2
            pygame.draw.circle(screen, (255, 200, 40), (center_x, center_y), radius)
            pygame.draw.circle(screen, (255, 230, 100), (center_x, center_y), radius - 3)

            glow_surface = pygame.Surface((self.cell + 12, self.cell + 12), pygame.SRCALPHA)
            pygame.draw.circle(glow_surface, (255, 220, 80, 60),
                               (self.cell // 2 + 6, self.cell // 2 + 6), self.cell // 2 + 6)
            screen.blit(glow_surface, (center_x - self.cell // 2 - 6, center_y - self.cell // 2 - 6))

            # Shrek si actif
            if self.ogre_active:
                oxg, oyg = self.ogre
                orc = Rect(ox + oxg * self.cell, oy + oyg * self.cell, self.cell, self.cell)
                shrek_dist = abs(self.player[0] - oxg) + abs(self.player[1] - oyg)
                if shrek_dist <= 3:
                    scale = self.cell + 20 + random.randint(-4, 4)
                    shrek_img_effrayant = pygame.transform.smoothscale(shrek_img, (scale, scale))
                    shake_x = random.randint(-4, 4)
                    shake_y = random.randint(-4, 4)
                    halo_radius = scale // 2 + 18
                    halo_surface = pygame.Surface((halo_radius * 2, halo_radius * 2), pygame.SRCALPHA)
                    pygame.draw.circle(
                        halo_surface,
                        (255, 0, 0, 90),
                        (halo_radius, halo_radius),
                        halo_radius
                    )
                    screen.blit(
                        halo_surface,
                        (orc.centerx - halo_radius + shake_x, orc.centery - halo_radius + shake_y)
                    )
                    screen.blit(
                        shrek_img_effrayant,
                        (orc.centerx - scale // 2 + shake_x, orc.centery - scale // 2 + shake_y)
                    )
                else:
                    screen.blit(shrek_img, orc)

            # Infos
            draw_text(screen, f"Pas: {self.steps}/{self.step_limit}", (16, 80), (220, 150, 150))
            if not self.ogre_active:
                draw_text(screen, "(Il dort encore... mais pas pour longtemps...)", (16, 110), (200, 100, 100))
            else:
                draw_text(screen, "(IL TE CHASSE ! FUIS !)", (16, 110), (255, 50, 50))

            # Bouton "Passer le labyrinthe"
            pass_btn = pygame.Rect(WIDTH - 220, HEIGHT - 80, 200, 60)
            pygame.draw.rect(screen, (80, 20, 20), pass_btn, border_radius=10)
            pygame.draw.rect(screen, (200, 80, 80), pass_btn, 3, border_radius=10)
            draw_text(screen, "Passer le labyrinthe",
                      (pass_btn.x + 100, pass_btn.y + 30), (255, 220, 220), FONT, center=True)

            # Afficher la vie
            draw_errors(self.gs.errors)

            # Gestion du son stress.mp3 selon la distance de Shrek
            stress_path = os.path.join("assets", "song", "stress.mp3")
            if shrek_dist <= 4:
                if not hasattr(self, "stress_channel") or not self.stress_channel or not self.stress_channel.get_busy():
                    try:
                        stress_sound = pygame.mixer.Sound(stress_path)
                        self.stress_channel = stress_sound.play(-1)
                    except Exception:
                        self.stress_channel = None
            else:
                if hasattr(self, "stress_channel") and self.stress_channel and self.stress_channel.get_busy():
                    self.stress_channel.stop()

            pygame.display.flip()
            clock.tick(FPS)
