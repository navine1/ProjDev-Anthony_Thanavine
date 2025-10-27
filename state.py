import random
from config import ERRORS_MAX

class GameState:
    def __init__(self):
        self.errors = 0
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

def generate_maze(cols, rows):
    # Génère un labyrinthe plus difficile en augmentant la densité et la taille
    grid = [["#" for _ in range(cols)] for _ in range(rows)]

    def in_bounds(x, y):
        return 0 <= x < cols and 0 <= y < rows

    dirs = [(2, 0), (-2, 0), (0, 2), (0, -2)]
    start = (1, 1)
    grid[start[1]][start[0]] = "S"
    stack = [start]
    random.shuffle(dirs)  # Mélange initial pour plus de variété
    while stack:
        x, y = stack[-1]
        neigh = []
        for dx, dy in dirs:
            nx, ny = x + dx, y + dy
            if in_bounds(nx, ny) and grid[ny][nx] == "#":
                neigh.append((nx, ny))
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
