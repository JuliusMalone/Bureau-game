"""Настройки (окно, графика, звук) и живой фон главного меню."""
import json
import math
import os
import random

import hd as pygame

import art
from art import W, H

RESOLUTIONS = [(1280, 720), (1366, 768), (1600, 900), (1920, 1080), (2560, 1440)]
MODES = ["В ОКНЕ", "БЕЗ РАМКИ", "ПОЛНЫЙ ЭКРАН"]
FPS = [30, 60, 120]
DEFAULTS = dict(res=0, mode=0, filter=True, rain=True, shake=True, fps=1, master=80, sfx=90, music=60)


class Settings:
    path = os.path.join(art.BASE_DIR, "settings.json")

    def __init__(self, persist=True):
        self.persist = persist
        self.data = dict(DEFAULTS)
        if persist:
            try:
                with open(self.path, encoding="utf-8") as f:
                    saved = json.load(f)
                for key, value in saved.items():
                    if key in DEFAULTS and type(value) is type(DEFAULTS[key]):
                        self.data[key] = value
            except (OSError, ValueError, AttributeError):
                pass
        self.data["res"] %= len(RESOLUTIONS)
        self.data["mode"] %= len(MODES)
        self.data["fps"] %= len(FPS)
        self.window = None
        self.view = pygame.Rect(0, 0, W, H)

    def __getitem__(self, key):
        return self.data[key]

    def save(self):
        if not self.persist:
            return
        try:
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump(self.data, f)
        except OSError:
            pass

    def apply_window(self):
        desktop = pygame.display.get_desktop_sizes()[0]
        mode = self.data["mode"]
        size = RESOLUTIONS[self.data["res"]]
        try:
            if mode == 2:
                self.window = pygame.display.set_mode(size, pygame.FULLSCREEN)
            elif mode == 1:
                self.window = pygame.display.set_mode(desktop, pygame.NOFRAME)
            else:
                self.window = pygame.display.set_mode(size)
        except pygame.error:
            self.window = pygame.display.set_mode((1280, 720))
        try:
            win = pygame.Window.from_display_module()
            if mode == 1:
                win.position = (0, 0)
            elif mode == 0:
                win.position = (max(0, (desktop[0] - size[0]) // 2), max(30, (desktop[1] - size[1]) // 2))
        except (AttributeError, pygame.error):
            pass

    def apply_volume(self):
        master = self.data["master"] / 100
        for sound in art.SND.values():
            sound.set_volume(master * self.data["sfx"] / 100)
        pygame.mixer.music.set_volume(master * self.data["music"] / 100)

    def present(self, canvas):
        """Вписать кадр 1920x1080 в окно любого размера без искажения пропорций."""
        ww, wh = self.window.get_size()
        k = min(ww / W, wh / H)
        self.view = pygame.Rect(0, 0, round(W * k), round(H * k))
        self.view.center = (ww // 2, wh // 2)
        self.window.fill((0, 0, 0))
        frame = canvas.s
        if frame.get_size() != self.view.size:
            raw = pygame._pg
            k = -(-self.view.w // frame.get_width())            # целое увеличение без мыла
            frame = raw.transform.scale(frame, (frame.get_width() * k, frame.get_height() * k))
            if frame.get_size() != self.view.size:
                frame = raw.transform.smoothscale(frame, self.view.size)
        self.window.blit(frame, self.view.topleft)
        pygame.display.flip()

    def to_game(self, pos):
        return (int((pos[0] - self.view.x) * W / max(1, self.view.w)), int((pos[1] - self.view.y) * H / max(1, self.view.h)))

    def cycle(self, key, step, count):
        self.data[key] = (self.data[key] + step) % count
        if key in ("res", "mode"):
            self.apply_window()
        self.save()

    def flip(self, key):
        self.data[key] = not self.data[key]
        self.save()

    def volume(self, key, value):
        self.data[key] = max(0, min(100, value))
        self.apply_volume()
        self.save()
        art.play("key")


class MenuBackground:
    """Ночной Мирлен: Верхний город на холме, башня Бюро, плотина и затопленные крыши."""

    def __init__(self):
        self.custom = art.load_asset("menu")
        if self.custom:
            self.base = art.cover(self.custom, (W, H))
        else:
            self.base = self._paint()
        self.drops = [[random.uniform(0, W), random.uniform(0, H), random.uniform(0.3, 1.0)] for _ in range(260)]
        rnd = random.Random(31)
        self.glints = [(rnd.randrange(0, W), rnd.randrange(548, H), rnd.randrange(8, 46), rnd.uniform(0, 6), rnd.random()) for _ in range(190)]
        self.fog = pygame.Surface((W * 2, 160), pygame.SRCALPHA)
        for _ in range(90):
            x, y = rnd.randrange(0, W), rnd.randrange(30, 110)
            w, h = rnd.randrange(160, 380), rnd.randrange(24, 60)
            for dx in (0, W):
                puff = pygame.Surface((w, h), pygame.SRCALPHA)
                pygame.draw.ellipse(puff, (150, 166, 190, 11), puff.get_rect())
                self.fog.blit(puff, (x + dx, y))

    def _paint(self):
        rnd = random.Random(1953)
        s = pygame.Surface((W, H))
        stops = [(0, (8, 12, 28)), (300, (34, 40, 70)), (450, (94, 66, 82)), (545, (150, 96, 76)), (720, (16, 22, 36))]
        for (y0, a), (y1, b) in zip(stops, stops[1:]):
            for y in range(y0, y1):
                t = (y - y0) / (y1 - y0)
                s.fill(tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3)), (0, y, W, 1))
        for _ in range(240):
            s.fill((rnd.randrange(120, 220),) * 3, (rnd.randrange(W), rnd.randrange(260), 1, 1))
        for r in range(110, 26, -3):  # луна и ореол
            halo = pygame.Surface((240, 240), pygame.SRCALPHA)
            pygame.draw.circle(halo, (220, 214, 190, 4), (120, 120), r)
            s.blit(halo, (900, 20))
        pygame.draw.circle(s, (232, 224, 196), (1020, 140), 30)
        for x, y, r in ((1010, 130, 7), (1032, 150, 5), (1014, 156, 3)):
            pygame.draw.circle(s, (206, 198, 172), (x, y), r)
        for _ in range(46):  # тучи
            cloud = pygame.Surface((420, 90), pygame.SRCALPHA)
            pygame.draw.ellipse(cloud, (16, 20, 40, rnd.randrange(30, 80)), (0, 0, rnd.randrange(180, 420), rnd.randrange(26, 90)))
            s.blit(cloud, (rnd.randrange(-200, W), rnd.randrange(-20, 300)))

        def house(x, base, w, h, col, lit, roof=True):
            pygame.draw.rect(s, col, (x, base - h, w, h))
            if roof:
                pygame.draw.polygon(s, tuple(int(v * 0.7) for v in col), [(x - 4, base - h), (x + w / 2, base - h - w * 0.42), (x + w + 4, base - h)])
                pygame.draw.rect(s, col, (x + w * 0.68, base - h - w * 0.36, 7, w * 0.26))
            for wy in range(int(base - h + 9), int(base - 12), 18):
                for wx in range(int(x + 7), int(x + w - 9), 15):
                    on = rnd.random() < lit
                    pygame.draw.rect(s, rnd.choice([(255, 198, 104), (244, 172, 84), (255, 220, 146)]) if on else (12, 15, 28), (wx, wy, 7, 10))
                    if on:
                        pygame.draw.line(s, col, (wx + 3, wy), (wx + 3, wy + 9), 1)

        for x in range(-20, W, 38):  # дальний план
            house(x, 480 + rnd.randrange(-16, 20), rnd.randrange(30, 52), rnd.randrange(60, 130), (44, 44, 70), 0.07)
        pygame.draw.polygon(s, (22, 24, 40), [(360, 545), (560, 400), (760, 360), (980, 390), (1280, 340), (1280, 545)])
        x = 540
        while x < 1290:
            w = rnd.randrange(40, 74)
            house(x, int(455 - 40 * math.sin((x - 540) / 300)) + rnd.randrange(-6, 30), w, rnd.randrange(50, 108), (26, 28, 46), 0.22)
            x += w - 4
        # башня Бюро с часами
        pygame.draw.rect(s, (20, 21, 36), (812, 190, 82, 270))
        pygame.draw.rect(s, (30, 31, 50), (812, 190, 14, 270))
        pygame.draw.polygon(s, (14, 15, 28), [(802, 190), (853, 100), (904, 190)])
        pygame.draw.line(s, (14, 15, 28), (853, 100), (853, 70), 3)
        pygame.draw.circle(s, (255, 226, 160), (853, 230), 26)
        pygame.draw.circle(s, (60, 40, 24), (853, 230), 26, 3)
        pygame.draw.line(s, (40, 26, 18), (853, 230), (853, 210), 3)
        pygame.draw.line(s, (40, 26, 18), (853, 230), (837, 230), 4)
        for wy in range(278, 440, 34):
            for wx in (830, 862):
                pygame.draw.rect(s, (255, 190, 100) if rnd.random() < 0.4 else (12, 15, 28), (wx, wy, 12, 20), border_radius=6)
        # плотина
        pygame.draw.polygon(s, (34, 36, 50), [(0, 392), (430, 442), (452, 560), (0, 560)])
        pygame.draw.line(s, (96, 90, 100), (0, 392), (430, 442), 4)
        for i in range(9):
            gx = 14 + i * 48
            gy = 392 + gx * 50 / 430
            pygame.draw.rect(s, (22, 23, 36), (gx, gy + 18, 26, 62), border_radius=12)
            pygame.draw.rect(s, (50, 52, 70), (gx - 8, gy - 12, 7, 24))
        for _ in range(700):
            px = rnd.randrange(0, 430)
            s.fill(rnd.choice([(26, 28, 40), (44, 46, 62)]), (px, rnd.randrange(int(394 + px * 0.12), 556), 2, 2))
        # вода и отражения
        for y in range(545, H):
            t = (y - 545) / (H - 545)
            s.fill((int(44 - 30 * t), int(42 - 24 * t), int(64 - 30 * t)), (0, y, W, 1))
        for _ in range(900):
            x, y = rnd.randrange(W), rnd.randrange(548, 700)
            warm = 520 < x < 1270 and rnd.random() < 0.5
            s.fill((190, 130, 80) if warm else (66, 72, 104), (x, y, rnd.randrange(3, 22), 1))
        pygame.draw.circle(s, (210, 196, 170), (1020, 556), 3)
        for i in range(26):
            s.fill((170, 160, 150), (1020 - rnd.randrange(8, 30), 552 + i * 6, rnd.randrange(16, 60), 2))
        # затопленный Нижний город: одни крыши и фонарь
        for x, y, w in ((40, 640, 110), (190, 672, 80), (316, 628, 96), (600, 690, 130), (1060, 668, 120), (1190, 628, 76)):
            pygame.draw.polygon(s, (10, 11, 20), [(x, y), (x + w * 0.5, y - w * 0.36), (x + w, y)])
            pygame.draw.rect(s, (10, 11, 20), (x + w * 0.64, y - w * 0.34, 10, w * 0.2))
            pygame.draw.line(s, (90, 90, 120), (x - 6, y + 2), (x + w + 6, y + 2), 1)
        pygame.draw.line(s, (8, 9, 16), (512, 706), (520, 598), 5)
        pygame.draw.circle(s, (8, 9, 16), (520, 596), 9)
        # зерно и мазки для фактуры
        for _ in range(26000):
            x, y = rnd.randrange(W), rnd.randrange(H)
            c = s.get_at((x, y))
            d = rnd.randrange(-9, 10)
            s.fill((max(0, min(255, c[0] + d)), max(0, min(255, c[1] + d)), max(0, min(255, c[2] + d))), (x, y, 1, 1))
        return s

    def draw(self, screen, t, dt, rain=True):
        screen.blit(self.base, (0, 0))
        if not self.custom:
            for x, y, w, phase, kind in self.glints:
                k = math.sin(t * 1.3 + phase)
                if k > 0.2:
                    col = (int(120 + 90 * k), int(94 + 50 * k), 92) if kind < 0.4 else (int(60 + 40 * k), int(72 + 44 * k), int(112 + 50 * k))
                    pygame.draw.line(screen, col, (x + math.sin(t + phase) * 5, y), (x + w * k, y), 1)
            glow = pygame.Surface((80, 80), pygame.SRCALPHA)
            for r in range(38, 4, -4):
                pygame.draw.circle(glow, (255, 190, 90, int(10 + 4 * math.sin(t * 7))), (40, 40), r)
            screen.blit(glow, (480, 556))
            pygame.draw.circle(screen, (255, 214, 140), (520, 596), 5)
        shift = (t * 9) % W
        screen.blit(self.fog, (-shift, 450))
        if rain:
            wind = 46 + math.sin(t * 0.3) * 30
            for d in self.drops:
                speed = 150 + 230 * d[2]
                d[0] = (d[0] + wind * d[2] * dt) % W
                d[1] = (d[1] + speed * dt) % H
                length = 7 + 13 * d[2]
                col = (int(70 + 80 * d[2]), int(88 + 84 * d[2]), int(128 + 90 * d[2]))
                pygame.draw.aaline(screen, col, d[:2], (d[0] - wind * d[2] / speed * length, d[1] - length))
