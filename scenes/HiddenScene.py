import pygame, random, os
from pygame import Rect
from config import FPS, ERRORS_MAX
from context import WIDTH, HEIGHT, screen, FONT, FONT_BIG
from utils import draw_text, draw_errors, check_quit
from config import YELLOW  # pas forcément utile ici mais safe

class HiddenScene:
    def __init__(self, gs):
        self.gs = gs
        self.targets = []
        self.bg = pygame.Surface((WIDTH, HEIGHT))
        self.draw_bg(self.bg)

        # Image de fond marais si disponible
        self.bg_img = None
        try:
            img_path = os.path.join("assets", "marais.jpg")
            if os.path.exists(img_path):
                self.bg_img = pygame.image.load(img_path).convert()
        except Exception:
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
                    img.fill((140, 140, 140, 255), special_flags=pygame.BLEND_RGBA_MULT)
                    self.item_images[name] = img
                except Exception:
                    pass

        # Générer les cibles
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
            top_margin = 96  # éviter panneau du haut
            x = random.randint(margin, max(margin, WIDTH - margin - w))
            y = random.randint(top_margin, max(top_margin, HEIGHT - margin - h))
            self.targets.append([Rect(x, y, w, h), name, False])

    def draw_bg(self, surf):
        # Fond sombre et lugubre pour les marais
        surf.fill((20, 15, 10))  # Fond brunâtre sombre
        for _ in range(160):
            x = random.randint(16, WIDTH - 16)
            y = random.randint(96, HEIGHT - 80)
            pygame.draw.ellipse(
                surf,
                (30, 20, 15),
                Rect(x, y, random.randint(18, 40), random.randint(10, 22))
            )
        # Étang central
        pygame.draw.ellipse(surf, (40, 10, 10), Rect(WIDTH // 2 - 180, HEIGHT // 2 - 50, 360, 120))
        pulse = int(10 * abs(pygame.time.get_ticks() % 2000 - 1000) / 1000)
        pygame.draw.ellipse(surf, (60 + pulse, 20 + pulse // 2, 20 + pulse // 2),
                            Rect(WIDTH // 2 - 170, HEIGHT // 2 - 40, 340, 100))

    def draw_targets(self):
        for r, name, found in self.targets:
            if not found:
                img = self.item_images.get(name)
                if img is not None:
                    # sync rect size with img
                    if r.width != img.get_width() or r.height != img.get_height():
                        r.width, r.height = img.get_width(), img.get_height()
                    screen.blit(img, r.topleft)
                else:
                    # fallback block
                    pygame.draw.rect(screen, (180, 80, 80), r)
                    pygame.draw.rect(screen, (220, 120, 120), r.inflate(-2, -2))

    def handle_click(self, pos):
        hit = False
        for item in self.targets:
            r, name, found = item
            if not found and r.collidepoint(pos):
                item[2] = True
                hit = True
        if not hit:
            self.gs.fail()

    def run(self):
        clock = pygame.time.Clock()
        while self.gs.scene_index == 3:
            check_quit()
            for e in pygame.event.get():
                if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                    self.handle_click(e.pos)

            # Fond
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

            # Gouttes de sang
            for drip in self.blood_drips[:]:
                drip['y'] += drip['speed']
                if drip['y'] > HEIGHT:
                    drip['y'] = random.randint(-50, -10)
                    drip['x'] = random.randint(0, WIDTH)

            for drip in self.blood_drips:
                pygame.draw.circle(screen, (drip['alpha'], 0, 0),
                                   (int(drip['x']), int(drip['y'])), int(drip['size']))

            # Particules d'horreur
            for particle in self.horror_particles[:]:
                particle['x'] += particle['speed_x']
                particle['y'] += particle['speed_y']
                particle['life'] -= 1

                if particle['life'] <= 0 or particle['y'] < -10:
                    particle['x'] = random.randint(0, WIDTH)
                    particle['y'] = HEIGHT + 10
                    particle['life'] = random.uniform(100, 250)

            for particle in self.horror_particles:
                if particle['life'] > 0:
                    alpha = int(particle['alpha'] * (particle['life'] / 250))
                    pygame.draw.circle(screen, (alpha // 2, alpha // 4, alpha // 6),
                                       (int(particle['x']), int(particle['y'])), int(particle['size']))

            # Panneau
            pygame.draw.rect(screen, (30, 15, 10), (0, 0, WIDTH, 64))
            pygame.draw.rect(screen, (80, 30, 20), (0, 64, WIDTH, 2))
            draw_text(screen, "MARÉCAGES DE LA MORT - OBJETS MAUDITS",
                      (16, 18), (255, 120, 120), FONT_BIG)

            self.draw_targets()
            found = sum(1 for _, _, f in self.targets if f)
            draw_text(screen, f"Objets maudits trouvés: {found}/3",
                      (16, 80), (200, 100, 100))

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

            pygame.display.flip()
            clock.tick(FPS)
