# puzzle_du_marais_pygame.py
import pygame, sys, random
from pygame import Rect
from collections import deque
import os

# ---------- Config ----------
WIDTH, HEIGHT = 880, 560
FPS = 60
CELL = 22  # Réduit la taille des cases pour afficher de plus grands labyrinthes
LEVELS = 3
ERRORS_MAX = 7
OGRE_SPAWN_STEPS = 4  # pas avant apparition de Shrek

# Couleurs
GREEN_BG = (18, 44, 28)
TEXT = (230, 240, 230)
ACCENT = (130, 200, 140)
DARK = (8, 20, 12)
YELLOW = (245, 210, 100)
WHITE = (255, 255, 255)
WALL = (30, 70, 50)
PATH = (34, 85, 55)
EXIT_COLOR = (120, 180, 120)

pygame.init()
info = pygame.display.Info()
WIDTH, HEIGHT = info.current_w, info.current_h
screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)
pygame.display.set_caption("Puzzle du marais")
clock = pygame.time.Clock()

FONT = pygame.font.SysFont("consolas", 22)
FONT_BIG = pygame.font.SysFont("consolas", 32, bold=True)

# ---------- Musique & Sons ----------
pygame.mixer.init()
# Musique de fond
THEME_PATH = "assets/song/theme_horreur.mp3"
FAIL_SOUND_PATH = "assets/song/Fail.mp3"
CLOCHE_SOUND_PATH = "assets/cloche.mp3"


def play_theme():
    pygame.mixer.music.load(THEME_PATH)
    pygame.mixer.music.play(-1)  # boucle infinie


def stop_theme():
    pygame.mixer.music.stop()


def play_fail_sound():
    fail_sound = pygame.mixer.Sound(FAIL_SOUND_PATH)
    fail_sound.play()


# ---------- Charger image Shrek ----------
shrek_img = pygame.image.load("assets/tete_shrek.png").convert_alpha()
shrek_img = pygame.transform.smoothscale(shrek_img, (CELL + 10, CELL + 10))  # Shrek plus grand que la case


# Charger image Shrek creep
# Toujours charger l'image à la taille de l'écran courant
def get_shrek_creep_img():
    win_w, win_h = screen.get_size()
    try:
        img = pygame.image.load("assets/characters/shrek_creep.png").convert_alpha()
        return pygame.transform.smoothscale(img, (win_w, win_h))
    except Exception as e:
        # Retourne None si l'image ne peut pas être chargée
        print(f"Erreur chargement shrek_creep.png : {e}")
        return None


# ---------- Utils ----------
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
            lines.append(" ".join(line)); line = [w]
    if line: lines.append(" ".join(line))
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
    # Aligne à droite, calcule la position du bloc (libellé + icônes) pour éviter tout chevauchement
    label = "Vie restante:"
    label_w, _ = FONT_BIG.size(label)
    icon_w = 18
    gap = 16
    total_w = label_w + gap + ERRORS_MAX * icon_w
    margin_right = 24
    base_y = 18
    start_x = WIDTH - margin_right - total_w
    draw_text(screen, label, (start_x, base_y), WHITE, FONT_BIG)
    icons_x = start_x + label_w + gap
    # Couleurs adaptées au thème horreur
    alive_color = (180, 50, 60)
    lost_color = (60, 20, 20)
    for i in range(ERRORS_MAX):
        c = alive_color if i < ERRORS_MAX - errs else lost_color
        xi = icons_x + i * icon_w
        pygame.draw.polygon(screen, c, [(xi, 20), (xi + 8, 12), (xi + 18, 20), (xi + 8, 34)])


def check_quit():
    for e in pygame.event.get():
        if e.type == pygame.QUIT: pygame.quit(); sys.exit(0)
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_ESCAPE: pygame.quit(); sys.exit(0)
        pygame.event.post(e)


# ---------- Etat ----------
class GameState:
    def __init__(self):
        self.errors = 0;
        self.scene_index = 0
        self.level = 1
        self.flash_red = 0  # Durée du flash rouge en frames
        self.reload_scene = False  # Demande de recharger la même scène (ex: labyrinthe niveau suivant)
        # Gestion du marais (utilisable une seule fois)
        self.marsh_used = False
        # Sauvegarde du labyrinthe au moment de la mort (avant envoi au marais)
        self.saved_maze_grid = None
        self.saved_level = None
        # Reprise: si défini, MazeScene utilisera cette grille au lieu d'en générer une
        self.resume_maze_grid = None

    def fail(self):
        self.errors += 1
        self.flash_red = 10  # 0,5s à 60 FPS
        # Atteinte du seuil d'erreurs: envoie au marais si pas encore utilisé, sinon Game Over
        if self.errors >= ERRORS_MAX:
            if self.marsh_used:
                self.scene_index = 5
            else:
                self.scene_index = 3


# ---------- Génération labyrinthe ----------
def generate_maze(cols, rows):
    # Génère un labyrinthe plus difficile en augmentant la densité et la taille
    grid = [["#" for _ in range(cols)] for _ in range(rows)]

    def in_bounds(x, y):
        return 0 <= x < cols and 0 <= y < rows

    dirs = [(2, 0), (-2, 0), (0, 2), (0, -2)]
    start = (1, 1);
    grid[start[1]][start[0]] = "S";
    stack = [start]
    random.shuffle(dirs)  # Mélange initial pour plus de variété
    while stack:
        x, y = stack[-1]
        neigh = []
        for dx, dy in dirs:
            nx, ny = x + dx, y + dy
            if in_bounds(nx, ny) and grid[ny][nx] == "#": neigh.append((nx, ny))
        if neigh:
            random.shuffle(neigh)  # Mélange pour complexifier le chemin
            nx, ny = neigh[0]
            grid[ny][nx] = "."
            grid[y + (ny - y) // 2][x + (nx - x) // 2] = "."
            stack.append((nx, ny))
        else:
            stack.pop()
    grid[rows - 2][cols - 2] = "E"
    return ["".join(r) for r in grid]


# ---------- Scènes ----------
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
                blood_color = (drip['alpha'], 0, 0, drip['alpha'])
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
                    fog_color = (alpha, alpha // 2, alpha // 3, alpha)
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
            draw_text(screen, label, (WIDTH // 2, start_rect.centery - text_h // 2 + 4), button_text_color,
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

            # Démarrer le jeu seulement sur un nouvel appui (évite le saut auto depuis une autre scène)
            for e in pygame.event.get():
                if e.type == pygame.KEYDOWN and e.key == pygame.K_RETURN:
                    self.gs.scene_index = 1

            pygame.display.flip()
            clock.tick(FPS)


class MazeScene:
    def __init__(self, gs):
        self.gs = gs;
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
        self.player = self.find_char("S");
        self.steps = 0;
        self.step_limit = 600 + 200 * (gs.level - 1)
        # Ogre
        self.ogre = [1, 1]
        self.ogre_timer = 0
#        self.ogre_speed = 16  # Shrek avance toutes les ~0.33s (vitesse)
        self.ogre_speed = 16 if gs.level == 1 else 15 if gs.level == 2 else 12.5  # Vitesse de Shrek selon le niveau
        self.cached_path = []
        self.ogre_active = False
        self.moves_before_ogre = 0
        # centrer le labyrinthe
        grid_w = len(self.grid[0]) * self.cell
        grid_h = len(self.grid) * self.cell
        self.offset = ((WIDTH - grid_w) // 2, (HEIGHT - grid_h) // 2)

        # Effets d'horreur pour le labyrinthe
        self.horror_particles = []  # Particules d'horreur dans le labyrinthe
        self.blood_stains = []  # Taches de sang sur les murs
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
            if x != -1: return [x, y]
        return [1, 1]

    def try_move(self, dx, dy):
        x, y = self.player;
        nx, ny = x + dx, y + dy
        if self.grid[ny][nx] == "#": self.gs.fail(); return
        self.player = [nx, ny];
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
        q = deque([[start]]);
        seen = {tuple(start)}
        while q:
            path = q.popleft();
            x, y = path[-1]
            if [x, y] == goal: return path
            for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
                nx, ny = x + dx, y + dy
                if 0 <= ny < len(self.grid) and 0 <= nx < len(self.grid[0]):
                    if self.grid[ny][nx] != "#" and (nx, ny) not in seen:
                        q.append(path + [[nx, ny]]);
                        seen.add((nx, ny))
        return [start]

    def update_ogre(self):
        if not self.ogre_active: return
        self.ogre_timer += 1
        if self.ogre_timer >= self.ogre_speed:
            self.ogre_timer = 0
            # Shrek recalcul toujours son chemin → il bouge tout le temps
            self.cached_path = self.shortest_path(self.ogre, self.player)
            if len(self.cached_path) > 1:
                self.ogre = self.cached_path[1]
                self.cached_path = self.cached_path[1:]
        if self.ogre == self.player: self.gs.scene_index = 5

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
                            pygame.draw.rect(screen, (150 + pulse, 50 + pulse // 2, 50 + pulse // 2), r.inflate(-8, -8),
                                             border_radius=8)

                            # Effet de halo autour de la sortie
                            halo_surface = pygame.Surface((self.cell + 10, self.cell + 10), pygame.SRCALPHA)
                            pygame.draw.circle(halo_surface, (200 + pulse, 100 + pulse // 2, 100 + pulse // 2, 50),
                                               (self.cell // 2 + 5, self.cell // 2 + 5), self.cell // 2 + 5)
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

            # Joueur avec effet de peur (tremblement léger) et coins arrondis
            px, py = self.player
            player_shake_x = random.randint(-1, 1) if self.ogre_active else 0
            player_shake_y = random.randint(-1, 1) if self.ogre_active else 0
            pr = Rect(ox + px * self.cell + 6 + player_shake_x, oy + py * self.cell + 6 + player_shake_y,
                      self.cell - 12, self.cell - 12)

            # Nouveau style : joueur en cercle jaune/orange avec lueur
            center_x = ox + px * self.cell + self.cell // 2 + player_shake_x
            center_y = oy + py * self.cell + self.cell // 2 + player_shake_y
            radius = (self.cell - 8) // 2
            pygame.draw.circle(screen, (255, 200, 40), (center_x, center_y), radius)  # Cercle principal
            pygame.draw.circle(screen, (255, 230, 100), (center_x, center_y), radius - 3)  # Intérieur plus clair
            # Effet de lueur autour du joueur
            glow_surface = pygame.Surface((self.cell + 12, self.cell + 12), pygame.SRCALPHA)
            pygame.draw.circle(glow_surface, (255, 220, 80, 60), (self.cell // 2 + 6, self.cell // 2 + 6), self.cell // 2 + 6)
            screen.blit(glow_surface, (center_x - self.cell // 2 - 6, center_y - self.cell // 2 - 6))

            # Shrek si actif avec effet de rougeoiement
            if self.ogre_active:
                oxg, oyg = self.ogre
                orc = Rect(ox + oxg * self.cell, oy + oyg * self.cell, self.cell, self.cell)
                shrek_dist = abs(self.player[0] - oxg) + abs(self.player[1] - oyg)
                # Effet spécial si Shrek est à 4 cases ou moins
                if shrek_dist <= 3:
                    scale = self.cell + 20 + random.randint(-4, 4)
                    shrek_img_effrayant = pygame.transform.smoothscale(shrek_img, (scale, scale))
                    shake_x = random.randint(-4, 4)
                    shake_y = random.randint(-4, 4)
                    halo_radius = scale // 2 + 18
                    halo_surface = pygame.Surface((halo_radius * 2, halo_radius * 2), pygame.SRCALPHA)
                    pygame.draw.circle(halo_surface, (255, 0, 0, 90), (halo_radius, halo_radius), halo_radius)
                    screen.blit(halo_surface, (orc.centerx - halo_radius + shake_x, orc.centery - halo_radius + shake_y))
                    screen.blit(shrek_img_effrayant, (orc.centerx - scale // 2 + shake_x, orc.centery - scale // 2 + shake_y))
                else:
                    # Affichage normal sans vibration
                    screen.blit(shrek_img, orc)
            # Informations avec thème d'horreur
            draw_text(screen, f"Pas: {self.steps}/{self.step_limit}", (16, 80), (220, 150, 150))
            if not self.ogre_active:
                draw_text(screen, "(Il dort encore... mais pas pour longtemps...)", (16, 110), (200, 100, 100))
            else:
                draw_text(screen, "(IL TE CHASSE ! FUIS !)", (16, 110), (255, 50, 50))

            # Dessin du bouton "Passer le labyrinthe" (test)
            pass_btn = pygame.Rect(WIDTH - 220, HEIGHT - 80, 200, 60)
            pygame.draw.rect(screen, (80, 20, 20), pass_btn, border_radius=10)
            pygame.draw.rect(screen, (200, 80, 80), pass_btn, 3, border_radius=10)
            draw_text(screen, "Passer le labyrinthe", (pass_btn.x + 100, pass_btn.y + 30), (255, 220, 220), FONT, center=True)

            # Afficher la vie uniquement dans les scènes de jeu
            # Afficher la vie uniquement dans les scènes de jeu
            # Afficher la vie uniquement dans les scènes de jeu
            # (Pas d'affichage dans IntroScene, VictoryScene, VictoryHorrorScene)
            # Ici: HiddenScene est un mini-jeu donc on l'affiche
            draw_errors(self.gs.errors)

            # Gestion du son stress.mp3 selon la distance de Shrek
            stress_path = os.path.join("assets", "song", "stress.mp3")
            if shrek_dist <= 4:
                if not hasattr(self, "stress_channel") or not self.stress_channel or not self.stress_channel.get_busy():
                    try:
                        stress_sound = pygame.mixer.Sound(stress_path)
                        self.stress_channel = stress_sound.play(-1)
                    except Exception as e:
                        self.stress_channel = None
            else:
                if hasattr(self, "stress_channel") and self.stress_channel and self.stress_channel.get_busy():
                    self.stress_channel.stop()

            pygame.display.flip();
            clock.tick(FPS)


# ---------- Devinettes / Objets / Fin identiques ----------
RIDDLES = [
    ("Plus je sèche, plus je deviens mouillée. Qui suis-je ?", ["serviette", "Serviette", "Torchon", "torchon"]),
    ("On me casse avant de m'utiliser et je sors d'une paire de fesses. Qui suis-je ?", ["oeuf", "œuf", "Oeuf"]),
    ("Je commence la nuit, je finis la matinée, je brille mais je ne chauffe pas. Qui suis-je ?", ["lune", "Lune"]),
    ("Je suis toujours devant toi mais tu ne peux jamais m'atteindre. Qui suis-je ?", ["horizon", "Horizon"]),
    ("Je suis plein de trous mais je retiens l'eau. Qui suis-je ?", ["eponge", "éponge", "Eponge", "Éponge"]),
    ("Je suis là le jour, je disparais la nuit, je suis chaud mais je ne brûle pas. Qui suis-je ?", ["soleil", "Soleil"]),
    ("Je suis léger comme une plume, mais même le plus fort ne peut me tenir plus de quelques minutes. Qui suis-je ?", ["souffle", "Souffle"]),
    ("Je suis invisible, je peux remplir une pièce ou la vider, je peux être chaud ou froid. Qui suis-je ?", ["air", "Air"]),
    ("Je suis blanc, parfois noir si je suis impur, je tombe du ciel mais ne fait pas de bruit. Qui suis-je ?", ["neige", "Neige"]),
    ("Je suis une ombre qui suit partout, mais je disparais dans le noir. Qui suis-je ?", ["ombre", "Ombre"]),
]


class RiddleScene:
    def __init__(self, gs):
        self.gs = gs; self.order = random.sample(RIDDLES, 2); self.current = 0; self.input = ""

    def handle_char(self, e):
        if e.key == pygame.K_BACKSPACE:
            self.input = self.input[:-1]
        elif e.key == pygame.K_RETURN:
            self.validate()
        else:
            ch = e.unicode
            if ch.isprintable(): self.input += ch

    def validate(self):
        q, ans = self.order[self.current]
        if self.input.strip().lower() in ans:
            self.current += 1;
            self.input = ""
            if self.current >= len(self.order): self.gs.scene_index = 6  # Nouvelle victoire horreur
        else:
            self.gs.fail(); self.input = ""

    def run(self):
        while self.gs.scene_index == 2:
            check_quit()
            for e in pygame.event.get():
                if e.type == pygame.KEYDOWN: self.handle_char(e)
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
            # sinon, la transition est gérée dans validate() vers la scène 6
            draw_errors(self.gs.errors)
            pygame.display.flip()
            clock.tick(FPS)


class HiddenScene:
    def __init__(self, gs):
        self.gs = gs;
        self.targets = [];
        self.bg = pygame.Surface((WIDTH, HEIGHT));
        self.draw_bg(self.bg)
        # Image de fond marais si disponible
        self.bg_img = None
        try:
            img_path = os.path.join("assets", "marais.jpg")
            if os.path.exists(img_path):
                self.bg_img = pygame.image.load(img_path).convert()
        except Exception as e:
            self.bg_img = None

        # Charger les images des objets (chauve-souris, crâne, patte de singe)
        self.item_images = {}
        self.item_images_fallback_size = (32, 32)
        def load_item(name, filename):
            try:
                path = os.path.join("assets", filename)
                if os.path.exists(path):
                    img = pygame.image.load(path).convert_alpha()
                    # Mise à l'échelle raisonnable
                    img = pygame.transform.smoothscale(img, (48, 48))
                    self.item_images[name] = img
            except Exception:
                pass

        load_item("chauve_souris", "chauve_souris.png")
        load_item("crane", "crane.png")
        load_item("patte_singe", "patte_singe.png")
        # Assombrir les éléments trop visibles (chauve-souris, crâne)
        for name in ("chauve_souris", "crane"):
            if name in self.item_images:
                try:
                    img = self.item_images[name].copy()
                    # Multiplier les canaux RGB par ~0.55 via BLEND_RGBA_MULT (plus sombre)
                    img.fill((140, 140, 140, 255), special_flags=pygame.BLEND_RGBA_MULT)
                    self.item_images[name] = img
                except Exception:
                    pass
        # Générer les cibles après chargement des images pour connaître les tailles
        self.generate()

        # Effets d'horreur pour les marais
        self.horror_particles = []
        self.blood_drips = []
        self.flicker_timer = 0
        self.red_overlay_alpha = 0
        self.overlay_dir = 1

        # Initialiser les particules d'horreur
        for i in range(20):
            self.horror_particles.append({
                'x': random.randint(0, WIDTH),
                'y': random.randint(0, HEIGHT),
                'speed_x': random.uniform(-0.5, 0.5),
                'speed_y': random.uniform(-0.3, -0.1),
                'size': random.uniform(3, 8),
                'alpha': random.randint(40, 120),
                'life': random.uniform(100, 250)
            })

        # Gouttes de sang dans les marais
        for i in range(6):
            self.blood_drips.append({
                'x': random.randint(0, WIDTH),
                'y': random.randint(-50, 0),
                'speed': random.uniform(1, 2),
                'size': random.uniform(2, 5),
                'alpha': random.randint(100, 180)
            })

    def generate(self):
        # Noms des nouveaux objets
        names = ["chauve_souris", "crane", "patte_singe"]
        self.targets = []
        for i, name in enumerate(names):
            # Taille selon image chargée
            if hasattr(self, "item_images") and name in getattr(self, "item_images", {}):
                w, h = self.item_images[name].get_size()
            else:
                w, h = self.item_images_fallback_size
            # Spawn aléatoire dans tout l'écran mais en laissant une marge UI en haut
            margin = 16
            top_margin = 96  # éviter de se superposer au panneau du haut
            x = random.randint(margin, max(margin, WIDTH - margin - w))
            y = random.randint(top_margin, max(top_margin, HEIGHT - margin - h))
            self.targets.append([Rect(x, y, w, h), name, False])

    def draw_bg(self, surf):
        # Fond sombre et lugubre pour les marais
        surf.fill((20, 15, 10))  # Fond brunâtre sombre
        for _ in range(160):
            x = random.randint(16, WIDTH - 16);
            y = random.randint(96, HEIGHT - 80)
            # Marais avec couleurs sombres
            pygame.draw.ellipse(surf, (30, 20, 15), Rect(x, y, random.randint(18, 40), random.randint(10, 22)))
        # Étang central avec effet sinistre
        pygame.draw.ellipse(surf, (40, 10, 10), Rect(WIDTH // 2 - 180, HEIGHT // 2 - 50, 360, 120))
        # Effet de pulsation sur l'étang
        pulse = int(10 * abs(pygame.time.get_ticks() % 2000 - 1000) / 1000)
        pygame.draw.ellipse(surf, (60 + pulse, 20 + pulse // 2, 20 + pulse // 2),
                            Rect(WIDTH // 2 - 170, HEIGHT // 2 - 40, 340, 100))

    def draw_targets(self):
        for r, name, found in self.targets:
            if not found:
                img = self.item_images.get(name)
                if img is not None:
                    # Assure cohérence de la taille du rect avec l'image
                    if r.width != img.get_width() or r.height != img.get_height():
                        r.width, r.height = img.get_width(), img.get_height()
                    screen.blit(img, r.topleft)
                else:
                    # Fallback si image manquante
                    pygame.draw.rect(screen, (180, 80, 80), r)
                    pygame.draw.rect(screen, (220, 120, 120), r.inflate(-2, -2))

    def handle_click(self, pos):
        hit = False
        for item in self.targets:
            r, name, found = item
            if not found and r.collidepoint(pos): item[2] = True; hit = True
        if not hit: self.gs.fail()

    def run(self):
        while self.gs.scene_index == 3:
            check_quit()
            for e in pygame.event.get():
                if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1: self.handle_click(e.pos)

            # Fond: image marais si dispo sinon fond généré
            if self.bg_img is not None:
                win_w, win_h = screen.get_size()
                try:
                    scaled = pygame.transform.smoothscale(self.bg_img, (win_w, win_h))
                    screen.blit(scaled, (0, 0))
                except Exception:
                    screen.blit(self.bg, (0, 0))
            else:
                screen.blit(self.bg, (0, 0))

            # Overlay rouge pulsant
            self.red_overlay_alpha += self.overlay_dir * 1
            if self.red_overlay_alpha > 20:
                self.overlay_dir = -1
            elif self.red_overlay_alpha < 0:
                self.overlay_dir = 1

            if int(self.red_overlay_alpha) > 0:
                red_overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                red_overlay.fill((60, 0, 0, int(self.red_overlay_alpha)))
                screen.blit(red_overlay, (0, 0))

            # Mettre à jour les gouttes de sang
            for drip in self.blood_drips[:]:
                drip['y'] += drip['speed']
                if drip['y'] > HEIGHT:
                    drip['y'] = random.randint(-50, -10)
                    drip['x'] = random.randint(0, WIDTH)

            # Dessiner les gouttes de sang
            for drip in self.blood_drips:
                pygame.draw.circle(screen, (drip['alpha'], 0, 0), (int(drip['x']), int(drip['y'])), int(drip['size']))

            # Mettre à jour les particules d'horreur
            for particle in self.horror_particles[:]:
                particle['x'] += particle['speed_x']
                particle['y'] += particle['speed_y']
                particle['life'] -= 1

                if particle['life'] <= 0 or particle['y'] < -10:
                    particle['x'] = random.randint(0, WIDTH)
                    particle['y'] = HEIGHT + 10
                    particle['life'] = random.uniform(100, 250)

            # Dessiner les particules d'horreur
            for particle in self.horror_particles:
                if particle['life'] > 0:
                    alpha = int(particle['alpha'] * (particle['life'] / 250))
                    pygame.draw.circle(screen, (alpha // 2, alpha // 4, alpha // 6),
                                       (int(particle['x']), int(particle['y'])), int(particle['size']))

            # Panneau avec thème d'horreur
            pygame.draw.rect(screen, (30, 15, 10), (0, 0, WIDTH, 64))
            pygame.draw.rect(screen, (80, 30, 20), (0, 64, WIDTH, 2))
            draw_text(screen, "MARÉCAGES DE LA MORT - OBJETS MAUDITS", (16, 18), (255, 120, 120), FONT_BIG)

            self.draw_targets();
            found = sum(1 for _, _, f in self.targets if f)
            draw_text(screen, f"Objets maudits trouvés: {found}/3", (16, 80), (200, 100, 100))
            draw_errors(self.gs.errors)
            if found == 3:
                # Succès du marais: une seule utilisation autorisée
                self.gs.marsh_used = True
                # Préparer la reprise du labyrinthe où on a échoué
                if self.gs.saved_maze_grid is not None and self.gs.saved_level is not None:
                    self.gs.level = self.gs.saved_level
                    self.gs.resume_maze_grid = self.gs.saved_maze_grid
                # On revient au labyrinthe avec 4 vies restantes
                self.gs.errors = ERRORS_MAX - 4
                self.gs.flash_red = 0
                self.gs.scene_index = 1
            pygame.display.flip();
            clock.tick(FPS)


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
                pygame.draw.circle(screen, (drip['alpha'], 0, 0), (int(drip['x']), int(drip['y'])), int(drip['size']))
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
            # Contenu du panneau et dimensionnement dynamique
            title_y = 120
            line1_y = 170
            line2_y = 210
            line3_y = 260
            # calcul du bas du contenu
            bottom_y = line3_y + FONT.get_height()
            padding_bottom = 28
            panel_rect = pygame.Rect(80, 80, WIDTH - 160, (bottom_y + padding_bottom) - 80)
            # Dessin du panneau
            pygame.draw.rect(screen, (30, 10, 10), panel_rect, border_radius=15)
            pygame.draw.rect(screen, (120, 40, 40), panel_rect, 4, border_radius=15)
            for i in range(4):
                crack_x = 80 + random.randint(0, WIDTH - 160)
                pygame.draw.line(screen, (60, 10, 10),
                                 (crack_x, 80), (crack_x + random.randint(-20, 20), HEIGHT - 100), 2)
            # Titre avec effet de sang
            draw_text(screen, "VICTOIRE MAUDITE !", (WIDTH // 2, title_y), (255, 60, 60), FONT_BIG, center=True)
            draw_text(screen, "Tu as trouvé tous les objets maudits du marais.", (WIDTH // 2, line1_y), (220, 120, 120), FONT_BIG, center=True)
            draw_text(screen, "Mais le marais te hantera à jamais...", (WIDTH // 2, line2_y), (180, 80, 80), FONT, center=True)
            draw_text(screen, "Entrée pour rejouer.", (WIDTH // 2, line3_y), (255, 180, 180), FONT, center=True)
            if pygame.key.get_pressed()[pygame.K_RETURN]:
                # Réinitialise l'état et relance le labyrinthe sans relancer tout le script
                self.gs.errors = 0
                self.gs.level = 1
                self.gs.flash_red = 0
                self.gs.scene_index = 1
            pygame.display.flip()
            clock.tick(FPS)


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
        fail_sound = pygame.mixer.Sound(FAIL_SOUND_PATH)
        fail_sound.play()
        duration = fail_sound.get_length()
        start_time = pygame.time.get_ticks()
        shrek_creep_img = get_shrek_creep_img()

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
                    shrek_creep_img.get_width() != win_w or shrek_creep_img.get_height() != win_h):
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
                # Réduire la taille pour bien cadrer la tête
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
                draw_text(screen, "Erreur : shrek_creep.png introuvable", (win_w // 2, win_h // 2), (255, 100, 100),
                          FONT_BIG, center=True)

            # Mettre à jour les gouttes de sang
            for drip in self.blood_drips[:]:
                drip['y'] += drip['speed']
                if drip['y'] > HEIGHT:
                    drip['y'] = random.randint(-100, -10)
                    drip['x'] = random.randint(0, WIDTH)

            # Dessiner les gouttes de sang
            for drip in self.blood_drips:
                pygame.draw.circle(screen, (drip['alpha'], 0, 0), (int(drip['x']), int(drip['y'])), int(drip['size']))
                # Traînée de sang plus longue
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
                    # Particules de fumée et cendres
                    pygame.draw.circle(screen, (alpha // 2, alpha // 4, alpha // 6),
                                       (int(particle['x']), int(particle['y'])), int(particle['size']))

            # Panneau Game Over avec effet de fissures
            panel_rect = pygame.Rect(50, 50, win_w - 100, 150)
            pygame.draw.rect(screen, (40, 5, 5), panel_rect, border_radius=15)
            pygame.draw.rect(screen, (120, 20, 20), panel_rect, 4, border_radius=15)

            # Fissures sur le panneau
            for i in range(5):
                crack_x = 50 + random.randint(0, win_w - 100)
                pygame.draw.line(screen, (60, 10, 10),
                                 (crack_x, 50), (crack_x + random.randint(-30, 30), HEIGHT - 100), 3)

            # Titre avec effet de sang
            draw_text(screen, "MORT", (win_w // 2, 80), (255, 50, 50), FONT_BIG, center=True)

            # Message principal terrifiant
            draw_text(screen, "SHREK T'A DÉVORÉ...", (win_w // 2, 120), (200, 0, 0), FONT_BIG, center=True)
            draw_text(screen, "TON ÂME LUI APPARTIENT MAINTENANT", (win_w // 2, 150), (150, 50, 50), FONT, center=True)

            # Bouton de redémarrage avec effet de pulsation
            label = "ENTRÉE POUR RENAÎTRE DANS L'ENFER"
            text_w, text_h = FONT_BIG.size(label)
            pad_x, pad_y = 40, 24
            restart_rect = pygame.Rect(win_w // 2 - (text_w // 2) - pad_x,
                                       win_h - 120,
                                       text_w + 2 * pad_x,
                                       text_h + 2 * pad_y)
            pulse_effect = int(40 * abs(pygame.time.get_ticks() % 2000 - 1000) / 1000)
            button_color = (min(255, 60 + pulse_effect), max(0, 20 - pulse_effect // 2), max(0, 20 - pulse_effect // 2))

            pygame.draw.rect(screen, button_color, restart_rect, border_radius=12)
            pygame.draw.rect(screen, (140, 40, 40), restart_rect, 3, border_radius=12)

            # Texte du bouton
            button_text_color = (min(255, 200 + pulse_effect), max(100, 150 - pulse_effect),
                                 max(100, 150 - pulse_effect))
            draw_text(screen, label, (win_w // 2, restart_rect.centery - text_h // 2 + 6), button_text_color,
                      FONT_BIG, center=True)

            # Statistiques de la mort
            stats_y = win_h - 200
            draw_text(screen, f"Niveau de mort: {self.gs.level}", (win_w // 2, stats_y), (180, 100, 100), FONT,
                      center=True)
            draw_text(screen, f"Erreurs fatales: {self.gs.errors}/{ERRORS_MAX}", (win_w // 2, stats_y + 30),
                      (180, 100, 100), FONT, center=True)

            pygame.display.flip()
            clock.tick(FPS)

            if pygame.time.get_ticks() - start_time > duration * 1000:
                if pygame.key.get_pressed()[pygame.K_RETURN]:
                    play_theme()
                    main()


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
        while self.gs.scene_index == 6:
            check_quit()
            for e in pygame.event.get():
                if e.type == pygame.KEYDOWN:
                    if e.key == pygame.K_RETURN:
                        # Retour à l'accueil (réinitialise l'état de jeu minimalement)
                        self.gs.errors = 0
                        self.gs.level = 1
                        self.gs.flash_red = 0
                        self.gs.scene_index = 0
                    elif e.key == pygame.K_q:
                        pygame.quit(); sys.exit(0)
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
                pygame.draw.circle(screen, (drip['alpha'], 0, 0), (int(drip['x']), int(drip['y'])), int(drip['size']))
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
            # Dimensionnement dynamique du panneau pour éviter le dépassement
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
            draw_text(screen, "Tu as survécu à l'enfer du labyrinthe...", (WIDTH // 2, subtitle_y), (220, 120, 120), FONT_BIG, center=True)
            draw_text(screen, "Mais ce souvenir te hantera à jamais...", (WIDTH // 2, hint1_y), (180, 80, 80), FONT, center=True)
            enter_label = "Entrée pour aller à l'accueil"
            quit_label = "Q pour quitter"
            # calcul de la largeur max pour ajuster un fond si nécessaire (optionnel)
            enter_w, enter_h = FONT.size(enter_label)
            quit_w, quit_h = FONT.size(quit_label)
            base_y = hint2_y
            draw_text(screen, enter_label, (WIDTH // 2, base_y), (255, 180, 180), FONT, center=True)
            draw_text(screen, quit_label, (WIDTH // 2, base_y + 32), (255, 150, 150), FONT, center=True)
            pygame.display.flip()
            clock.tick(FPS)


# ---------- Main ----------
def main():
    play_theme()
    gs = GameState()
    # Fabrique de scènes pour recréer une nouvelle instance à chaque entrée de scène
    scene_factory = {
        0: lambda: IntroScene(gs),
        1: lambda: MazeScene(gs),
        2: lambda: RiddleScene(gs),
        3: lambda: HiddenScene(gs),
        4: lambda: VictoryScene(gs),
        5: lambda: GameOverScene(gs),
        6: lambda: VictoryHorrorScene(gs)
    }
    current_idx = None
    current_scene = None
    while True:
        if gs.reload_scene:
            gs.reload_scene = False
            current_scene = scene_factory[gs.scene_index]()
            current_idx = gs.scene_index
        elif current_idx != gs.scene_index or current_scene is None:
            current_idx = gs.scene_index
            current_scene = scene_factory[current_idx]()
        current_scene.run()


if __name__ == "__main__":
    main()
