import os

# ---------- Config gameplay ----------
FPS = 60
CELL = 22  # Réduit la taille des cases pour afficher de plus grands labyrinthes
LEVELS = 3
ERRORS_MAX = 7
OGRE_SPAWN_STEPS = 4  # pas avant apparition de Shrek

# Couleurs / thème
GREEN_BG = (18, 44, 28)
TEXT = (230, 240, 230)
ACCENT = (130, 200, 140)
DARK = (8, 20, 12)
YELLOW = (245, 210, 100)
WHITE = (255, 255, 255)
WALL = (30, 70, 50)
PATH = (34, 85, 55)
EXIT_COLOR = (120, 180, 120)

# Audio paths
THEME_PATH = os.path.join("assets", "song", "theme_horreur.mp3")
FAIL_SOUND_PATH = os.path.join("assets", "song", "Fail.mp3")
CLOCHE_SOUND_PATH = os.path.join("assets", "cloche.mp3")
STRESS_PATH = os.path.join("assets", "song", "stress.mp3")
