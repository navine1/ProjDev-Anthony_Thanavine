import pygame
from config import THEME_PATH, FAIL_SOUND_PATH

pygame.mixer.init()

def play_theme():
    pygame.mixer.music.load(THEME_PATH)
    pygame.mixer.music.play(-1)  # boucle infinie

def stop_theme():
    pygame.mixer.music.stop()

def play_fail_sound():
    fail_sound = pygame.mixer.Sound(FAIL_SOUND_PATH)
    fail_sound.play()
