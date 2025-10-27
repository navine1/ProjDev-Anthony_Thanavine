import pygame
from config import CELL

# Init pygame global
pygame.init()

info = pygame.display.Info()
WIDTH, HEIGHT = info.current_w, info.current_h
screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)
pygame.display.set_caption("Puzzle du marais")

clock = pygame.time.Clock()

FONT = pygame.font.SysFont("consolas", 22)
FONT_BIG = pygame.font.SysFont("consolas", 32, bold=True)

# Shrek sprite (tête)
shrek_img = pygame.image.load("assets/tete_shrek.png").convert_alpha()
shrek_img = pygame.transform.smoothscale(shrek_img, (CELL + 10, CELL + 10))  # plus gros que la case
