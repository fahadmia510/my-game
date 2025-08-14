# file: lucky_wheels.py
# Minimal, asset-free Pygame "Jili-style" spinner (legal: no real money)
import pygame, sys, random, time

WIDTH, HEIGHT = 540, 720
FPS = 120
REELS = 3
ROWS = 3
CELL_W, CELL_H = 120, 120
GUTTER = 20
TOP_MARGIN = 140
LEFT_MARGIN = (WIDTH - (REELS*CELL_W + (REELS-1)*GUTTER)) // 2

SPIN_COST = 20
WIN_3 = 10
WIN_2 = 20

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
pygame.display.set_caption("Lucky Wheels")
clock = pygame.time.Clock()

# FONTS
def load_font(size):
    try:
        return pygame.font.SysFont("segoe ui symbol", size, bold=True)
    except Exception:
        return pygame.font.SysFont(None, size, bold=True)

FONT_BIG = load_font(48)
FONT_MED = load_font(28)
FONT_SMALL = load_font(22)
FONT_NUM = load_font(36)

# Sounds (optional). If missing, it's fine.
def load_beep(freq=440, ms=80):
    try:
        arr = pygame.sndarray.make_sound(
            (pygame.surfarray.pixels2d(pygame.Surface((ms,1))) * 0 + 0).astype('int16')
        )
        return None
    except Exception:
        return None

SPIN_SND = None
STOP_SND = None
WIN_SND = None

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

class Reel:
    def __init__(self, x, y):
        self.x, self.y = x, y
        self.offset = 0.0  # pixel offset for smooth scroll
        self.speed = 0.0
        self.spinning = False
        self.symbol_idx = [random.randrange(len(SYMBOLS)) for _ in range(ROWS+1)]
        self.stop_time = 0.0

    def start(self, delay, duration, base_speed):
        self.spinning = True
        self.speed = base_speed
        self.stop_time = pygame.time.get_ticks() + int(delay*1000 + duration*1000)

    def force_stop(self):
        self.spinning = False
        # snap to grid
        self.offset %= (CELL_H + GUTTER)
        if self.offset < (CELL_H + GUTTER)/2:
            self.offset = 0
        else:
            self.offset = 0

    def update(self, dt):
        if self.spinning:
            self.offset += self.speed * dt
            # recycle symbols when offset passes one cell
            span = CELL_H + GUTTER
            while self.offset >= span:
                self.offset -= span
                # push a new random symbol to the top
                self.symbol_idx.pop()
                self.symbol_idx.insert(0, random.randrange(len(SYMBOLS)))

            # easing down near stop time
            if pygame.time.get_ticks() >= self.stop_time:
                self.speed -= 300 * dt  # decelerate
                if self.speed <= 0:
                    self.speed = 0
                    self.spinning = False
                    # final align to grid
                    self.offset = 0

    def visible_symbols(self):
        # return the 3 center symbols (rows)
        # The visible rows are indices 0..2 in symbol_idx[0..3) when offset==0
        # since we keep offset aligned at rest, it's easy:
        return self.symbol_idx[0:ROWS]

    def draw(self, surf):
        # window
        for i in range(ROWS+1):
            cx = self.x
            cy = self.y + i*(CELL_H+GUTTER) + self.offset - (CELL_H+GUTTER)
            if cy < self.y - (CELL_H+GUTTER) or cy > self.y + (ROWS)*(CELL_H+GUTTER):
                continue
            # card
            rect = pygame.Rect(cx, cy, CELL_W, CELL_H)
            round_rect(surf, rect, (25, 30, 55), radius=22)
            # symbol
            idx = self.symbol_idx[i] if i < len(self.symbol_idx) else 0
            ch, col = SYMBOLS[idx]
            draw_text(surf, ch, FONT_NUM, col, rect.center)

class Game:
    def __init__(self):
        self.balance = 200
        self.last_win = 0
        self.message = "Press SPACE or click SPIN"
        self.bg = pygame.Surface((WIDTH, HEIGHT))
        self.bg.fill((8, 10, 22))
        # panel
        self.panel_rect = pygame.Rect(30, 20, WIDTH-60, 100)
        # board (mask)
        self.board_rect = pygame.Rect(LEFT_MARGIN-24, TOP_MARGIN-24, 
                                      REELS*CELL_W + (REELS-1)*GUTTER + 48,
                                      ROWS*CELL_H + (ROWS-1)*GUTTER + 48)
        # reels
        self.reels = []
        for i in range(REELS):
            x = LEFT_MARGIN + i*(CELL_W+GUTTER)
            self.reels.append(Reel(x, TOP_MARGIN))
        # spin button
        self.spin_rect = pygame.Rect(WIDTH//2 - 90, HEIGHT-110, 180, 64)
        self.spinning = False
        self.can_input = True

    def any_spinning(self):
        return any(r.spinning for r in self.reels)

    def start_spin(self):
        if not self.can_input or self.any_spinning():
            return
        if self.balance < SPIN_COST:
            self.message = "Insufficient coins!"
            return
        self.balance -= SPIN_COST
        self.last_win = 0
        self.message = "Spinning..."
        self.spinning = True
        self.can_input = False

        base_speed = 900
        duration = random.uniform(0.8, 1.1)
        for i, r in enumerate(self.reels):
            delay = i * 0.25
            r.start(delay, duration + i*0.15, base_speed)

    def update(self, dt):
        for r in self.reels:
            r.update(dt)

        if self.spinning and not self.any_spinning():
            self.spinning = False
            self.can_input = True
            self.score_spin()

    def score_spin(self):
        # collect middle-row symbols for each reel (row 1 out of 0..2)
        rows = []
        for row in range(ROWS):
            row_syms = []
            for r in self.reels:
                row_syms.append(r.visible_symbols()[row])
            rows.append(row_syms)

        win_total = 0
        # check each row: 3-match or 2-adjacent-match
        for row_syms in rows:
            a,b,c = row_syms
            if a == b == c:
                win_total += WIN_3
            elif a == b or b == c:
                win_total += WIN_2

        self.last_win = win_total
        self.balance += win_total
        if win_total > 0:
            self.message = f"WIN +{win_total}!"
        else:
            self.message = "No match. Try again."

    def handle_event(self, e):
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if self.spin_rect.collidepoint(e.pos):
                self.start_spin()
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_SPACE:
                self.start_spin()

    def draw(self, surf):
        surf.blit(self.bg, (0,0))

        # title panel
        round_rect(surf, self.panel_rect, (20, 24, 40), radius=24)
        draw_text(surf, "Lucky Wheels", FONT_BIG, (255,255,255), (self.panel_rect.centerx, self.panel_rect.y+36))
        draw_text(surf, f"Coins: {self.balance}", FONT_MED, (180, 220, 255), (self.panel_rect.x+140, self.panel_rect.y+72))
        draw_text(surf, f"Last Win: {self.last_win}", FONT_MED, (200, 255, 200), (self.panel_rect.right-180, self.panel_rect.y+72))

        # board mask
        round_rect(surf, self.board_rect, (30, 34, 60), radius=28)
        inner = self.board_rect.inflate(-24, -24)
        pygame.draw.rect(surf, (10, 12, 24), inner, border_radius=22)

        # reels
        for r in self.reels:
            r.draw(surf)

        # highlight middle row line
        y_mid = TOP_MARGIN + 1*(CELL_H+GUTTER) + CELL_H//2
        pygame.draw.line(surf, (255,255,255), (inner.x+8, y_mid), (inner.right-8, y_mid), 2)

        # message
        draw_text(surf, self.message, FONT_MED, (255, 255, 255), (WIDTH//2, HEIGHT-170))

        # spin button
        btn_color = (60, 170, 255) if self.can_input else (90, 110, 140)
        round_rect(surf, self.spin_rect, btn_color, radius=28)
        draw_text(surf, "SPIN (SPACE)", FONT_SMALL, (0, 20, 40), self.spin_rect.center)

def main():
    game = Game()
    last = time.time()
    while True:
        dt = clock.tick(FPS) / 1000.0
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            game.handle_event(e)
        game.update(dt)
        game.draw(screen)
        pygame.display.flip()

if __name__ == "__main__":
    main()
