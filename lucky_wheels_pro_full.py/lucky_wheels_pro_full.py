# file: lucky_wheels_pro_full_complete_cheat_side_lb.py
import pygame, sys, random, time, json, os, datetime

WIDTH, HEIGHT = 540, 720
FPS = 60
REELS = 3
ROWS = 3
CELL_W, CELL_H = 120, 120
GUTTER = 20
TOP_MARGIN = 140
LEFT_MARGIN = (WIDTH - (REELS*CELL_W + (REELS-1)*GUTTER)) // 2
SPIN_COST = 5
WIN_3 = 100
WIN_2 = 20
SAVE_FILE = 'player_data.json'
LEADERBOARD_FILE = 'leaderboard.json'
DAILY_BONUS = 50

SYMBOLS = [
    ("★", (255, 215, 0)),
    ("♦", (255, 80, 80)),
    ("●", (80, 180, 255)),
    ("■", (120, 255, 160)),
    ("▲", (255, 140, 0)),
    ("♥", (255, 90, 160)),
]

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Lucky Wheels Pro")
clock = pygame.time.Clock()

try:
    spin_sound = pygame.mixer.Sound('spin.wav')
except:
    spin_sound = None
try:
    win_sound = pygame.mixer.Sound('win.wav')
except:
    win_sound = None
try:
    daily_sound = pygame.mixer.Sound('daily.wav')
except:
    daily_sound = None

# Font helper
def load_font(size):
    try:
        return pygame.font.SysFont("segoe ui symbol", size, bold=True)
    except:
        return pygame.font.SysFont(None, size, bold=True)

FONT_BIG = load_font(48)
FONT_MED = load_font(28)
FONT_SMALL = load_font(18)
FONT_NUM = load_font(36)

# Save/Load helpers
def load_player():
    if os.path.exists(SAVE_FILE):
        with open(SAVE_FILE,'r') as f:
            return json.load(f)
    return {"balance": 200, "last_win": 0, "daily_claimed": False, "last_claim_date": ""}

def save_player(data):
    with open(SAVE_FILE,'w') as f:
        json.dump(data,f)

def load_leaderboard():
    if os.path.exists(LEADERBOARD_FILE):
        with open(LEADERBOARD_FILE,'r') as f:
            return json.load(f)
    return []

def save_leaderboard(lb):
    with open(LEADERBOARD_FILE,'w') as f:
        json.dump(lb,f)

# UI helpers
def draw_text(surf, txt, font, color, center):
    img = font.render(txt, True, color)
    rect = img.get_rect(center=center)
    surf.blit(img, rect)

def round_rect(surf, rect, color, radius=16, width=0):
    x,y,w,h = rect
    pygame.draw.rect(surf, color, (x+radius, y, w-2*radius, h), width)
    pygame.draw.rect(surf, color, (x, y+radius, w, h-2*radius), width)
    pygame.draw.circle(surf, color, (x+radius, y+radius), radius, width)
    pygame.draw.circle(surf, color, (x+w-radius, y+radius), radius, width)
    pygame.draw.circle(surf, color, (x+radius, y+h-radius), radius, width)
    pygame.draw.circle(surf, color, (x+w-radius, y+h-radius), radius, width)

# Reel class with cheat logic
class Reel:
    def __init__(self, x, y):
        self.x, self.y = x, y
        self.offset = 0.0
        self.speed = 0.0
        self.spinning = False
        self.symbol_idx = [random.randrange(len(SYMBOLS)) for _ in range(ROWS+1)]
        self.stop_time = 0.0

    def start(self, delay, duration, base_speed, cheat_row=None, cheat_symbol=None):
        self.spinning = True
        self.speed = base_speed
        self.stop_time = pygame.time.get_ticks() + int(delay*1000 + duration*1000)
        if cheat_row is not None and cheat_symbol is not None:
            for i in range(ROWS):
                self.symbol_idx[i] = cheat_symbol

    def update(self, dt):
        if self.spinning:
            self.offset += self.speed * dt
            span = CELL_H + GUTTER
            while self.offset >= span:
                self.offset -= span
                self.symbol_idx.pop()
                self.symbol_idx.insert(0, random.randrange(len(SYMBOLS)))
            if pygame.time.get_ticks() >= self.stop_time:
                self.speed -= 300 * dt
                if self.speed <= 0:
                    self.speed = 0
                    self.spinning = False
                    self.offset = 0

    def visible_symbols(self):
        return self.symbol_idx[0:ROWS]

    def draw(self, surf):
        for i in range(ROWS+1):
            cx = self.x
            cy = self.y + i*(CELL_H+GUTTER) + self.offset - (CELL_H+GUTTER)
            if cy < self.y - (CELL_H+GUTTER) or cy > self.y + ROWS*(CELL_H+GUTTER):
                continue
            rect = pygame.Rect(cx, cy, CELL_W, CELL_H)
            round_rect(surf, rect, (25, 30, 55), radius=22)
            idx = self.symbol_idx[i] if i < len(self.symbol_idx) else 0
            ch, col = SYMBOLS[idx]
            draw_text(surf, ch, FONT_NUM, col, rect.center)

# Game class with controlled win frequency
class Game:
    def __init__(self):
        self.data = load_player()
        self.balance = self.data.get("balance", 200)
        self.last_win = self.data.get("last_win", 0)
        self.last_claim_date = self.data.get("last_claim_date", "")
        self.message = "Press SPACE or click SPIN"
        self.reels = [Reel(LEFT_MARGIN + i*(CELL_W+GUTTER), TOP_MARGIN) for i in range(REELS)]
        self.spin_rect = pygame.Rect(WIDTH//2 - 90, HEIGHT-110, 180, 64)
        self.spinning = False
        self.can_input = True
        self.leaderboard = load_leaderboard()
        self.spins_count = 0

    def any_spinning(self):
        return any(r.spinning for r in self.reels)

    def start_spin(self):
        if not self.can_input or self.any_spinning(): return
        if self.balance < SPIN_COST:
            self.message = "Insufficient coins!"
            return
        self.balance -= SPIN_COST
        self.last_win = 0
        self.message = "Spinning..."
        if spin_sound: spin_sound.play()
        self.spinning = True
        self.can_input = False

        base_speed = 900
        duration = random.uniform(0.8, 1.1)
        self.spins_count += 1
        cheat_this_spin = (self.spins_count % 3 == 0)
        for i, r in enumerate(self.reels):
            if cheat_this_spin:
                symbol_to_set = 0
                r.start(i*0.25, duration + i*0.15, base_speed, cheat_row=i, cheat_symbol=symbol_to_set)
            else:
                r.start(i*0.25, duration + i*0.15, base_speed)

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.spin_rect.collidepoint(event.pos):
                self.start_spin()
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_SPACE:
                self.start_spin()

    def update(self, dt):
        for r in self.reels:
            r.update(dt)
        if self.spinning and not self.any_spinning():
            self.spinning = False
            self.can_input = True

    def draw(self, surf):
        surf.fill((0, 0, 30))
        for r in self.reels: r.draw(surf)
        pygame.draw.line(surf, (255, 255, 255), (LEFT_MARGIN-24, TOP_MARGIN + 1*(CELL_H+GUTTER) + CELL_H//2),
                         (LEFT_MARGIN-24 + REELS*(CELL_W+GUTTER)-GUTTER, TOP_MARGIN + 1*(CELL_H+GUTTER) + CELL_H//2), 2)
        draw_text(surf, self.message, FONT_MED, (255, 255, 255), (WIDTH//2, HEIGHT-170))
        mx, my = pygame.mouse.get_pos()
        hover = self.spin_rect.collidepoint((mx, my))
        btn_color = (60, 170, 255) if self.can_input else (90, 110, 140)
        if hover and self.can_input: btn_color = (80, 200, 255)
        round_rect(surf, self.spin_rect, btn_color, radius=28)
        draw_text(surf, "SPIN (SPACE)", FONT_SMALL, (0, 20, 40), self.spin_rect.center)
        draw_text(surf, f"Coins: {self.balance}", FONT_MED, (180, 220, 255), (120, 60))
        draw_text(surf, f"Last Win: {self.last_win}", FONT_MED, (200, 255, 200), (WIDTH-140, 60))
        lb_x = WIDTH - 160
        lb_y = TOP_MARGIN
        draw_text(surf, "Leaderboard", FONT_SMALL, (255, 220, 180), (lb_x, lb_y))
        for i, entry in enumerate(self.leaderboard[:5]):
            txt = f"{i+1}. {entry['score']}"
            draw_text(surf, txt, FONT_SMALL, (200, 200, 255), (lb_x, lb_y+25*(i+1)))

# --- MAIN LOOP ---
game = Game()
running = True
while running:
    dt = clock.tick(FPS)/1000.0
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        game.handle_event(event)
    game.update(dt)
    game.draw(screen)
    pygame.display.flip()

pygame.quit()
sys.exit()

