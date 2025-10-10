import pygame
import random
import os
import tkinter as tk
from tkinter import messagebox

pygame.init()
pygame.mixer.init()

# Constantes
MARGIN = 20
CHAR_SCALE_RATIO = 0.035
FPS = 60
GREEN = (0, 255, 0)
RED = (255, 0, 0)

START_TIME = 50
PENALTY = 5

BASE_DIR = os.path.dirname(__file__)

# Fenêtre
SCREEN_WIDTH, SCREEN_HEIGHT = 1920, 1080
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Jeu des différences")

# Fond (choix aléatoire)
bg_filename = "background.jpg"
bg_path = os.path.join(BASE_DIR, "assets", bg_filename)
if not os.path.exists(bg_path):
    raise FileNotFoundError(f"Image de fond introuvable : {bg_path}")

bg = pygame.image.load(bg_path)
bg = pygame.transform.smoothscale(bg, (SCREEN_WIDTH, SCREEN_HEIGHT))
bg_rect = bg.get_rect(topleft=(0, 0))
bg = bg.convert()

clock = pygame.time.Clock()
font = pygame.font.SysFont("Helvetica", 36)

FAIL_CHANNEL = pygame.mixer.Channel(1)

class Character(pygame.sprite.Sprite):
    def __init__(self, image_path, scale_size):
        super().__init__()
        image = pygame.image.load(image_path).convert_alpha()
        image = pygame.transform.smoothscale(image, scale_size)
        image.set_alpha(110)
        self.image = image
        self.rect = self.image.get_rect()
        self.found = False

#def show_menu():
#    arcade_path = os.path.join(BASE_DIR, "assets", "arcade.png")
#    if not os.path.exists(arcade_path):
#        raise FileNotFoundError(f"Image de menu introuvable : {arcade_path}")
#    arcade_img = pygame.image.load(arcade_path)
#    arcade_img = pygame.transform.smoothscale(arcade_img, (SCREEN_WIDTH, SCREEN_HEIGHT))
#
#    menu_font = pygame.font.SysFont("Helvetica", 80)
#    button_font = pygame.font.SysFont("Helvetica", 48)
#    play_button = pygame.Rect(SCREEN_WIDTH // 2 - 200, SCREEN_HEIGHT // 2 - 80, 400, 80)
#    quit_button = pygame.Rect(SCREEN_WIDTH // 2 - 200, SCREEN_HEIGHT // 2 + 20, 400, 80)
#
#    # Deux boutons côte à côte avec 4px d'espace
#    btn_width = (600 - 4) // 2
#    btn_height = 100
#    btn_y = SCREEN_HEIGHT // 2 - 200
#    btn1 = pygame.Rect(SCREEN_WIDTH // 2 - 300, btn_y, btn_width, btn_height)
#    btn2 = pygame.Rect(SCREEN_WIDTH // 2 - 300 + btn_width + 4, btn_y, btn_width, btn_height)
#
#    while True:
#        screen.blit(arcade_img, (0, 0))
#        pygame.draw.rect(screen, (0, 180, 0), play_button)
#        pygame.draw.rect(screen, (180, 0, 0), quit_button)
#        pygame.draw.rect(screen, (0, 0, 180), btn1)
#        pygame.draw.rect(screen, (0, 0, 180), btn2)
#
#        play_text = button_font.render("Lancer le jeu", True, (255, 255, 255))
#        quit_text = button_font.render("Quitter", True, (255, 255, 255))
#        btn1_text = button_font.render("Jeu 1", True, (255, 255, 23))
#        btn2_text = button_font.render("Jeu 2", True, (255, 255, 23))
#
#        screen.blit(play_text, (play_button.x + (play_button.width - play_text.get_width()) // 2,
#                                play_button.y + (play_button.height - play_text.get_height()) // 2))
#        screen.blit(quit_text, (quit_button.x + (quit_button.width - quit_text.get_width()) // 2,
#                                quit_button.y + (quit_button.height - quit_text.get_height()) // 2))
#        screen.blit(btn1_text, (btn1.x + (btn1.width - btn1_text.get_width()) // 2,
#                                btn1.y + (btn1.height - btn1_text.get_height()) // 2))
#        screen.blit(btn2_text, (btn2.x + (btn2.width - btn2_text.get_width()) // 2,
#                                btn2.y + (btn2.height - btn2_text.get_height()) // 2))
#
#        pygame.display.flip()
#        for event in pygame.event.get():
#            if event.type == pygame.QUIT:
#                pygame.quit()
#                exit()
#            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
#                if play_button.collidepoint(event.pos):
#                    return
#                elif quit_button.collidepoint(event.pos):
#                    pygame.quit()
#                    exit()
#                elif btn1.collidepoint(event.pos):
#                    print("Jeu 1 sélectionné")
#                elif btn2.collidepoint(event.pos):
#                    print("Jeu 2 sélectionné")

def load_characters(folder, bg_rect):
    characters = []
    img_path = os.path.join(BASE_DIR, folder, "shrek_image.png")
    if not os.path.exists(img_path):
        raise FileNotFoundError(f"Image introuvable : {img_path}")
    target_width = int(bg_rect.width * CHAR_SCALE_RATIO)
    target_height = int(bg_rect.height * CHAR_SCALE_RATIO)
    for _ in range(6):
        ch = Character(img_path, (target_width, target_height))
        characters.append(ch)
    return characters

def place_characters(characters, bg_rect):
    for ch in characters:
        max_x = max(MARGIN, bg_rect.width - ch.rect.width - MARGIN)
        max_y = max(MARGIN, bg_rect.height - ch.rect.height - MARGIN)
        ch.rect.x = random.randint(MARGIN, max_x)
        ch.rect.y = random.randint(MARGIN, max_y)

def draw_timer(time_left):
    screen.blit(font.render(f"Temps: {time_left} seconds", True, (0, 0, 0)), (10, 10))

def show_popup_victory():
    root = tk.Tk()
    root.withdraw()
    result = messagebox.askquestion("Victoire !", "Bravo, tous trouvés !\nVoulez-vous recommencer ?", icon='info')
    root.destroy()
    return result == 'yes'

def show_popup_gameover():
    root = tk.Tk()
    root.withdraw()
    result = messagebox.askquestion("Temps écoulé", "Vous avez perdu !\nVoulez-vous recommencer ?", icon='warning')
    root.destroy()
    return result == 'yes'

def show_screamer():
    donkey_path = os.path.join(BASE_DIR, "assets", "donkey_bulle.png")
    if not os.path.exists(donkey_path):
        raise FileNotFoundError(f"Image screamer introuvable : {donkey_path}")
    donkey_img = pygame.image.load(donkey_path)
    donkey_img = pygame.transform.smoothscale(donkey_img, (SCREEN_WIDTH, SCREEN_HEIGHT))
    screen.blit(donkey_img, (0, 0))
    pygame.display.flip()
    fail_path = os.path.join(BASE_DIR, "assets", "song", "Fail.mp3")
    if os.path.exists(fail_path):
        fail_sound = pygame.mixer.Sound(fail_path)
        pygame.event.pump()
        FAIL_CHANNEL.play(fail_sound)
        start_time = pygame.time.get_ticks()
        duration = int(fail_sound.get_length() * 1000)
        while pygame.time.get_ticks() - start_time < duration:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    exit()
            screen.blit(donkey_img, (0, 0))
            pygame.display.flip()
            pygame.time.delay(20)
    else:
        print(f"Son de défaite introuvable : {fail_path}")
        pygame.time.delay(1500)

def play_theme_music():
    theme_path = os.path.join(BASE_DIR, "assets","song", "theme_song_shrek.mp3")
    if os.path.exists(theme_path):
        pygame.mixer.music.stop()
        pygame.mixer.music.load(theme_path)
        pygame.mixer.music.play(-1)
    else:
        print(f"Musique de thème introuvable : {theme_path}")

def stop_theme_music():
    pygame.mixer.music.stop()

def play_fail_sound():
    fail_path = os.path.join(BASE_DIR, "assets","song", "Fail.mp3")
    if os.path.exists(fail_path):
        fail_sound = pygame.mixer.Sound(fail_path)
        pygame.event.pump()
        FAIL_CHANNEL.play(fail_sound)
        while FAIL_CHANNEL.get_busy():
            pygame.time.delay(50)
    else:
        print(f"Son de défaite introuvable : {fail_path}")

def main():
#    show_menu()
    while True:
        play_theme_music()
        characters = load_characters(os.path.join("../assets", "characters"), bg_rect)
        place_characters(characters, bg_rect)
        all_sprites = pygame.sprite.Group(characters)

        time_left = START_TIME
        last_tick = pygame.time.get_ticks()

        game_over = False
        victory = False

        running = True
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    return

                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and not game_over:
                    mouse_pos = event.pos
                    clicked_on_character = False
                    for ch in characters:
                        if ch.rect.collidepoint(mouse_pos) and not ch.found:
                            ch.found = True
                            clicked_on_character = True
                    if not clicked_on_character:
                        time_left = max(0, time_left - PENALTY)

            if not game_over:
                now = pygame.time.get_ticks()
                if now - last_tick >= 1000:
                    time_left = max(0, time_left - 1)
                    last_tick = now

                if time_left <= 0:
                    game_over = True
                elif all(ch.found for ch in characters):
                    victory = True
                    game_over = True

            screen.blit(bg, (0, 0))
            all_sprites.draw(screen)

            for ch in characters:
                if ch.found:
                    center = ch.rect.center
                    radius = max(ch.rect.width, ch.rect.height) // 2 + 5
                    pygame.draw.circle(screen, RED, center, radius, 3)

            draw_timer(time_left)
            pygame.display.flip()
            clock.tick(FPS)

            if game_over:
                pygame.display.flip()
                pygame.time.delay(500)
                if victory:
                    stop_theme_music()
                    restart = show_popup_victory()
                else:
                    stop_theme_music()
                    show_screamer()
                    restart = show_popup_gameover()

                if not restart:
                    pygame.quit()
                    return
                else:
                    running = False

class VictoryScene:
    def __init__(self, gs):
        self.gs = gs
        self.bg_path = os.path.join("../assets", "background.jpg")
        self.bg_img = None
        if os.path.exists(self.bg_path):
            self.bg_img = pygame.image.load(self.bg_path)
            self.bg_img = pygame.transform.smoothscale(self.bg_img, (SCREEN_WIDTH, SCREEN_HEIGHT))

    def run(self):
        blood_drips = []
        horror_particles = []
        red_overlay_alpha = 0
        overlay_dir = 1

        for i in range(6):
            blood_drips.append({
                'x': random.randint(0, WIDTH),
                'y': random.randint(-80, 0),
                'speed': random.uniform(1, 2),
                'size': random.uniform(2, 6),
                'alpha': random.randint(120, 200)
            })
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
            if self.bg_img:
                screen.blit(self.bg_img, (0, 0))
            else:
                screen.fill((30, 10, 10))
            red_overlay_alpha += overlay_dir * 2
            if red_overlay_alpha > 40:
                overlay_dir = -1
            elif red_overlay_alpha < 0:
                overlay_dir = 1
            if int(red_overlay_alpha) > 0:
                red_overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                red_overlay.fill((120, 0, 0, int(red_overlay_alpha)))
                screen.blit(red_overlay, (0, 0))
            for drip in blood_drips:
                drip['y'] += drip['speed']
                if drip['y'] > HEIGHT:
                    drip['y'] = random.randint(-80, -10)
                    drip['x'] = random.randint(0, WIDTH)
                pygame.draw.circle(screen, (drip['alpha'], 0, 0), (int(drip['x']), int(drip['y'])), int(drip['size']))
                pygame.draw.line(screen, (drip['alpha'] // 2, 0, 0),
                                 (int(drip['x']), int(drip['y'])),
                                 (int(drip['x']), int(drip['y'] - drip['size'] * 3)), 2)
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
            panel_rect = pygame.Rect(80, 80, WIDTH - 160, 220)
            pygame.draw.rect(screen, (30, 10, 10), panel_rect, border_radius=15)
            pygame.draw.rect(screen, (120, 40, 40), panel_rect, 4, border_radius=15)
            for i in range(4):
                crack_x = 80 + random.randint(0, WIDTH - 160)
                pygame.draw.line(screen, (60, 20, 20),
                                 (crack_x, 80), (crack_x + random.randint(-20, 20), HEIGHT - 100), 2)
            draw_text(screen, "VICTOIRE MAUDITE !", (WIDTH // 2, 120), (255, 60, 60), FONT_BIG, center=True)
            draw_text(screen, "Tu as trouvé tous les objets maudits du marais.", (WIDTH // 2, 170), (220, 120, 120), FONT_BIG, center=True)
            draw_text(screen, "Mais le marais te hantera à jamais...", (WIDTH // 2, 210), (180, 80, 80), FONT, center=True)
            draw_text(screen, "Entrée pour rejouer.", (WIDTH // 2, 260), (255, 180, 180), FONT, center=True)
            if pygame.key.get_pressed()[pygame.K_RETURN]: main()
            pygame.display.flip()
            clock.tick(FPS)

if __name__ == "__main__":
    main()