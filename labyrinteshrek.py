# puzzle_du_marais_pygame.py
import pygame, sys, random
from pygame import Rect
from collections import deque
import time

# ---------- Config ----------
WIDTH, HEIGHT = 880, 560
FPS = 60
CELL = 28
LEVELS = 3
ERRORS_MAX = 5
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
screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)
pygame.display.set_caption("Puzzle du marais")
clock = pygame.time.Clock()

FONT = pygame.font.SysFont("consolas", 22)
FONT_BIG = pygame.font.SysFont("consolas", 32, bold=True)

# ---------- Charger image Shrek ----------
shrek_img = pygame.image.load("assets/tete_shrek.png").convert_alpha()
shrek_img = pygame.transform.smoothscale(shrek_img, (CELL+10, CELL+10))  # Shrek plus grand que la case

# ---------- Utils ----------
def draw_text(surf, text, pos, color=TEXT, font=FONT, center=False):
    img = font.render(text, True, color)
    r = img.get_rect()
    if center: r.center = pos
    else: r.topleft = pos
    surf.blit(img, r)

def wrap_text(text, width, font):
    words = text.split()
    lines, line = [], []
    for w in words:
        test = " ".join(line+[w])
        if font.size(test)[0] <= width: line.append(w)
        else: lines.append(" ".join(line)); line=[w]
    if line: lines.append(" ".join(line))
    return lines

def draw_panel(title):
    pygame.draw.rect(screen, (30, 70, 50), (0, 0, WIDTH, 64))
    pygame.draw.rect(screen, (40, 90, 60), (0, 64, WIDTH, 2))
    draw_text(screen, title, (16, 18), WHITE, FONT_BIG)

def draw_ogre(centerx, bottom):
    body = (30, 80, 50)
    pygame.draw.ellipse(screen, body, Rect(centerx-70, bottom-220, 140, 180))
    pygame.draw.circle(screen, body, (centerx, bottom-250), 48)
    pygame.draw.polygon(screen, body, [(centerx-35, bottom-285),(centerx-55, bottom-305),(centerx-40, bottom-260)])
    pygame.draw.polygon(screen, body, [(centerx+35, bottom-285),(centerx+55, bottom-305),(centerx+40, bottom-260)])
    pygame.draw.circle(screen, YELLOW, (centerx-15, bottom-255), 6)
    pygame.draw.circle(screen, YELLOW, (centerx+15, bottom-255), 6)

def draw_errors(errs):
    x = WIDTH - 200
    draw_text(screen, f"Erreurs:", (x, 18), WHITE, FONT_BIG)
    for i in range(ERRORS_MAX):
        c = (60,120,80) if i < ERRORS_MAX-errs else (90,40,40)
        pygame.draw.polygon(screen, c, [(x+100+i*16,20),(x+108+i*16,12),(x+118+i*16,20),(x+108+i*16,34)])

# ---------- Plein écran ----------
fullscreen = False
def toggle_fullscreen():
    global screen, fullscreen
    fullscreen = not fullscreen
    if fullscreen:
        screen = pygame.display.set_mode((0,0), pygame.FULLSCREEN)  # vrai plein écran
    else:
        screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)

def check_quit():
    for e in pygame.event.get():
        if e.type==pygame.QUIT: pygame.quit(); sys.exit(0)
        if e.type==pygame.KEYDOWN:
            if e.key==pygame.K_ESCAPE: pygame.quit(); sys.exit(0)
            if e.key==pygame.K_f: toggle_fullscreen()
        pygame.event.post(e)

# ---------- Etat ----------
class GameState:
    def __init__(self):
        self.errors=0; self.scene_index=0
        self.level=1
    def fail(self):
        self.errors+=1
        if self.errors>=ERRORS_MAX: self.scene_index=5

# ---------- Génération labyrinthe ----------
def generate_maze(cols, rows):
    grid=[["#" for _ in range(cols)] for _ in range(rows)]
    def in_bounds(x,y): return 0<=x<cols and 0<=y<rows
    dirs=[(2,0),(-2,0),(0,2),(0,-2)]
    start=(1,1); grid[start[1]][start[0]]="S"; stack=[start]
    while stack:
        x,y=stack[-1]
        neigh=[]
        for dx,dy in dirs:
            nx,ny=x+dx,y+dy
            if in_bounds(nx,ny) and grid[ny][nx]=="#": neigh.append((nx,ny))
        if neigh:
            nx,ny=random.choice(neigh)
            grid[ny][nx]="."
            grid[y+(ny-y)//2][x+(nx-x)//2]="."
            stack.append((nx,ny))
        else: stack.pop()
    grid[rows-2][cols-2]="E"
    return ["".join(r) for r in grid]

# ---------- Scènes ----------
class IntroScene:
    def __init__(self, gs): self.gs=gs
    def run(self):
        while self.gs.scene_index==0:
            check_quit(); screen.fill(GREEN_BG)
            draw_panel("Labyrinthe — Entrée pour commencer")
            draw_text(screen,"",(16,90))
            draw_text(screen,f"Shrek apparaîtra deux cases derrière toi après {OGRE_SPAWN_STEPS} pas.",(16,120),ACCENT)
            draw_text(screen,"5 erreurs ou attrapé = Game Over. F = plein écran.",(16,150),ACCENT)
            draw_ogre(WIDTH-120,HEIGHT-20)
            if pygame.key.get_pressed()[pygame.K_RETURN]: self.gs.scene_index=1
            draw_errors(self.gs.errors); pygame.display.flip(); clock.tick(FPS)

class MazeScene:
    def __init__(self, gs):
        self.gs=gs; self.cell=CELL; self.offset=(32,100)
        size=11+2*(gs.level-1)
        self.grid=generate_maze(size,size)
        self.player=self.find_char("S"); self.steps=0; self.step_limit=300
        # Ogre
        self.ogre=[1,1]
        self.ogre_timer=0
        self.ogre_speed=20  # Shrek avance toutes les ~0.33s
        self.cached_path=[]
        self.ogre_active=False
        self.moves_before_ogre=0

    def find_char(self,ch):
        for y,r in enumerate(self.grid):
            x=r.find(ch)
            if x!=-1: return [x,y]
        return [1,1]

    def try_move(self,dx,dy):
        x,y=self.player; nx,ny=x+dx,y+dy
        if self.grid[ny][nx]=="#": self.gs.fail(); return
        self.player=[nx,ny]; self.steps+=1
        self.moves_before_ogre+=1
        # apparition de Shrek après X pas
        if not self.ogre_active and self.moves_before_ogre>=OGRE_SPAWN_STEPS:
            self.ogre_active=True
            bx, by = x - dx*2, y - dy*2
            if 0 <= by < len(self.grid) and 0 <= bx < len(self.grid[0]) and self.grid[by][bx] != "#":
                self.ogre = [bx, by]
            else:
                # Shrek spawn au coin (1,1) si derrière est bloqué
                self.ogre = [1, 1]
        if self.grid[ny][nx]=="E":
            if self.gs.level<LEVELS: self.gs.level+=1; self.__init__(self.gs)
            else: self.gs.scene_index=2
        elif self.steps>self.step_limit: self.gs.fail()

    def shortest_path(self,start,goal):
        q=deque([[start]]); seen={tuple(start)}
        while q:
            path=q.popleft(); x,y=path[-1]
            if [x,y]==goal: return path
            for dx,dy in [(1,0),(-1,0),(0,1),(0,-1)]:
                nx,ny=x+dx,y+dy
                if 0<=ny<len(self.grid) and 0<=nx<len(self.grid[0]):
                    if self.grid[ny][nx]!="#" and (nx,ny) not in seen:
                        q.append(path+[[nx,ny]]); seen.add((nx,ny))
        return [start]

    def update_ogre(self):
        if not self.ogre_active: return
        self.ogre_timer+=1
        if self.ogre_timer>=self.ogre_speed:
            self.ogre_timer=0
            # Shrek recalcul toujours son chemin → il bouge tout le temps
            self.cached_path=self.shortest_path(self.ogre,self.player)
            if len(self.cached_path)>1:
                self.ogre=self.cached_path[1]
                self.cached_path=self.cached_path[1:]
        if self.ogre==self.player: self.gs.scene_index=5

    def run(self):
        while self.gs.scene_index==1:
            check_quit()
            for e in pygame.event.get():
                if e.type==pygame.KEYDOWN:
                    if e.key in (pygame.K_UP,pygame.K_z): self.try_move(0,-1)
                    if e.key in (pygame.K_DOWN,pygame.K_s): self.try_move(0,1)
                    if e.key in (pygame.K_LEFT,pygame.K_q): self.try_move(-1,0)
                    if e.key in (pygame.K_RIGHT,pygame.K_d): self.try_move(1,0)

            self.update_ogre()

            screen.fill(GREEN_BG); draw_panel(f"ÉPREUVE 1 : LABYRINTHE (Niveau {self.gs.level})")
            ox,oy=self.offset
            for y,row in enumerate(self.grid):
                for x,ch in enumerate(row):
                    r=Rect(ox+x*self.cell,oy+y*self.cell,self.cell,self.cell)
                    if ch=="#": pygame.draw.rect(screen,WALL,r)
                    else:
                        pygame.draw.rect(screen,PATH,r)
                        if ch=="E": pygame.draw.rect(screen,EXIT_COLOR,r.inflate(-6,-6))
            # joueur
            px,py=self.player
            pr=Rect(ox+px*self.cell+6,oy+py*self.cell+6,self.cell-12,self.cell-12)
            pygame.draw.rect(screen,WHITE,pr)
            # Shrek si actif
            if self.ogre_active:
                oxg,oyg=self.ogre
                orc=Rect(ox+oxg*self.cell, oy+oyg*self.cell, self.cell, self.cell)
                screen.blit(shrek_img, orc)

            draw_text(screen,f"Pas: {self.steps}/{self.step_limit}",(16,80))
            if not self.ogre_active:
                draw_text(screen,"(Shrek n’est pas encore réveillé...)",(16,110),ACCENT)
            draw_errors(self.gs.errors)

            pygame.display.flip(); clock.tick(FPS)

# ---------- Devinettes / Objets / Fin identiques ----------
RIDDLES=[
 ("Je grandis sans être vivant, j’ai des poumons mais pas d’air, j’ai une bouche sans parler. Qui suis-je ?",["riviere","rivière"]),
 ("Plus je sèche, plus je deviens mouillée. Qui suis-je ?",["serviette"]),
 ("On me casse avant de m’utiliser. Qui suis-je ?",["oeuf","œuf"]),
 ("Je commence la nuit, je finis la matinée, je brille mais je ne chauffe pas. Qui suis-je ?",["lune"]),
]

class RiddleScene:
    def __init__(self,gs): self.gs=gs; self.order=random.sample(RIDDLES,2); self.current=0; self.input=""
    def handle_char(self,e):
        if e.key==pygame.K_BACKSPACE: self.input=self.input[:-1]
        elif e.key==pygame.K_RETURN: self.validate()
        else:
            ch=e.unicode
            if ch.isprintable(): self.input+=ch
    def validate(self):
        q,ans=self.order[self.current]
        if self.input.strip().lower() in ans:
            self.current+=1; self.input=""
            if self.current>=len(self.order): self.gs.scene_index=3
        else: self.gs.fail(); self.input=""
    def run(self):
        while self.gs.scene_index==2:
            check_quit()
            for e in pygame.event.get():
                if e.type==pygame.KEYDOWN: self.handle_char(e)
            screen.fill(GREEN_BG); draw_panel("ÉPREUVE 2 : DEVINETTES")
            q,_=self.order[self.current]; y=100
            for line in wrap_text(q,WIDTH-32,FONT_BIG): draw_text(screen,line,(16,y),WHITE,FONT_BIG); y+=36
            pygame.draw.rect(screen,(24,60,40),Rect(16,y+8,WIDTH-32,44),border_radius=8)
            draw_text(screen,self.input or "Réponse...",(24,y+16),WHITE)
            draw_errors(self.gs.errors); pygame.display.flip(); clock.tick(FPS)

class HiddenScene:
    def __init__(self,gs):
        self.gs=gs; self.targets=[]; self.generate()
        self.bg=pygame.Surface((WIDTH,HEIGHT)); self.draw_bg(self.bg)
    def generate(self):
        self.targets=[
            [Rect(random.randint(200,400),random.randint(200,400),20,20),"amulette",False],
            [Rect(random.randint(400,600),random.randint(150,350),16,28),"lanterne",False],
            [Rect(random.randint(250,500),random.randint(250,450),28,8),"clé",False]]
    def draw_bg(self,surf):
        surf.fill(GREEN_BG)
        for _ in range(160):
            x=random.randint(16,WIDTH-16); y=random.randint(96,HEIGHT-80)
            pygame.draw.ellipse(surf,(28,85,55),Rect(x,y,random.randint(18,40),random.randint(10,22)))
        pygame.draw.ellipse(surf,(40,110,120),Rect(WIDTH//2-180,HEIGHT//2-50,360,120))
    def draw_targets(self):
        for r,name,found in self.targets:
            if not found:
                if name=="amulette": pygame.draw.circle(screen,(170,200,230),r.center,10)
                elif name=="lanterne": pygame.draw.rect(screen,(240,210,120),r)
                elif name=="clé": pygame.draw.rect(screen,(220,220,180),r)
    def handle_click(self,pos):
        hit=False
        for item in self.targets:
            r,name,found=item
            if not found and r.collidepoint(pos): item[2]=True; hit=True
        if not hit: self.gs.fail()
    def run(self):
        while self.gs.scene_index==3:
            check_quit()
            for e in pygame.event.get():
                if e.type==pygame.MOUSEBUTTONDOWN and e.button==1: self.handle_click(e.pos)
            screen.blit(self.bg,(0,0)); draw_panel("ÉPREUVE 3 : OBJETS CACHÉS")
            self.draw_targets(); found=sum(1 for _,_,f in self.targets if f)
            draw_text(screen,f"Trouvés: {found}/3",(16,80),ACCENT)
            draw_errors(self.gs.errors)
            if found==3: self.gs.scene_index=4
            pygame.display.flip(); clock.tick(FPS)

    def check_cloche():
        global last_cloche, cloche_interval
        if time.time() - last_cloche > cloche_interval:
            cloche_sound.play()
            last_cloche = time.time()
            cloche_interval = random.randint(10, 25)

class VictoryScene:
    def __init__(self,gs): self.gs=gs
    def run(self):
        while self.gs.scene_index==4:
            check_quit(); screen.fill(GREEN_BG); draw_panel("VICTOIRE !")
            draw_text(screen,"Tu as échappé au marais.",(16,100),ACCENT,FONT_BIG)
            draw_text(screen,"Entrée pour rejouer.",(16,140))
            if pygame.key.get_pressed()[pygame.K_RETURN]: main()
            pygame.display.flip(); clock.tick(FPS)

class GameOverScene:
    def __init__(self, gs):
        self.gs = gs
        self.creep_img = pygame.image.load("assets/characters/shrek_creep.png").convert_alpha()
        self.creep_img = pygame.transform.smoothscale(self.creep_img, (CELL + 250, CELL + 350))
    def run(self):
        while self.gs.scene_index == 5:
            check_quit()
            screen.fill(DARK)
            draw_panel("GAME OVER")
            draw_text(screen, "Shrek t’a attrapé... Entrée pour rejouer.", (16, 100), YELLOW, FONT_BIG)
            screen.blit(self.creep_img, (WIDTH // 2 - (CELL + 40) // 2, HEIGHT // 2 - (CELL + 40) // 2))
            if pygame.key.get_pressed()[pygame.K_RETURN]:
                main()
            pygame.display.flip()
            clock.tick(FPS)

# ---------- Main ----------
def main():
    gs=GameState()
    scenes={0:IntroScene(gs),1:MazeScene(gs),2:RiddleScene(gs),3:HiddenScene(gs),4:VictoryScene(gs),5:GameOverScene(gs)}
    while True: scenes[gs.scene_index].run()
    check_cloche()
    scenes[gs.scene_index].run()

if __name__=="__main__":
    main()
