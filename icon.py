"""Иконка игры: башня Бюро над затопленным городом. `python icon.py` пишет bureau.ico."""
import io
import os
import random
import struct

import pygame


def make_icon():
    """Пиксельная картинка 64x64 в тех же цветах, что и фон главного меню."""
    s = pygame.Surface((64, 64), pygame.SRCALPHA)
    stops = [(0, (10, 14, 34)), (28, (40, 44, 78)), (46, (150, 94, 78)), (64, (150, 94, 78))]
    for (y0, a), (y1, b) in zip(stops, stops[1:]):
        for y in range(y0, y1):
            t = (y - y0) / (y1 - y0)
            s.fill(tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3)), (0, y, 64, 1))
    rnd = random.Random(1953)
    for _ in range(22):
        s.fill((190, 196, 220), (rnd.randrange(64), rnd.randrange(24), 1, 1))
    pygame.draw.circle(s, (236, 228, 198), (50, 13), 6)
    pygame.draw.circle(s, (206, 198, 170), (48, 11), 2)

    for x, w, top in ((0, 9, 34), (8, 8, 39), (15, 9, 31), (40, 8, 36), (47, 10, 30), (56, 8, 38)):
        s.fill((20, 22, 40), (x, top, w, 50 - top))
        pygame.draw.polygon(s, (14, 15, 30), [(x - 1, top), (x + w // 2, top - 5), (x + w, top)])
        for wy in range(top + 3, 46, 5):
            for wx in range(x + 2, x + w - 2, 3):
                if rnd.random() < 0.35:
                    s.fill((255, 196, 100), (wx, wy, 1, 2))
    # башня с часами
    s.fill((16, 17, 32), (23, 17, 18, 33))
    s.fill((34, 36, 60), (23, 17, 3, 33))
    pygame.draw.polygon(s, (10, 11, 24), [(21, 17), (32, 3), (43, 17)])
    s.fill((10, 11, 24), (31, 0, 2, 4))
    pygame.draw.circle(s, (255, 224, 150), (32, 25), 6)
    s.fill((50, 30, 20), (31, 21, 2, 5))
    s.fill((50, 30, 20), (28, 24, 4, 2))
    for wx, wy in ((28, 35), (34, 35), (28, 42), (34, 42)):
        s.fill((255, 184, 92) if (wx, wy) != (34, 42) else (30, 30, 52), (wx, wy, 3, 4))
    # вода, отражения и крыши Нижнего города
    s.fill((24, 28, 48), (0, 49, 64, 15))
    for _ in range(34):
        s.fill(rnd.choice([(196, 132, 80), (74, 82, 120)]), (rnd.randrange(62), rnd.randrange(50, 63), rnd.randrange(2, 6), 1))
    for x in (3, 47):
        pygame.draw.polygon(s, (8, 9, 18), [(x, 60), (x + 7, 54), (x + 14, 60)])
    # скруглённые углы и латунная рамка
    mask = pygame.Surface((64, 64), pygame.SRCALPHA)
    pygame.draw.rect(mask, (255, 255, 255, 255), (0, 0, 64, 64), border_radius=10)
    s.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    pygame.draw.rect(s, (196, 160, 96), (0, 0, 64, 64), 2, border_radius=10)
    return s


def sized(n):
    base = make_icon()
    scale = pygame.transform.scale if n % 64 == 0 else pygame.transform.smoothscale
    return scale(base, (n, n))


def write_ico(path, sizes=(16, 24, 32, 48, 64, 128, 256)):
    images = []
    for n in sizes:
        buf = io.BytesIO()
        pygame.image.save(sized(n), buf, "icon.png")
        images.append(buf.getvalue())
    offset = 6 + 16 * len(sizes)
    head, body = struct.pack("<HHH", 0, 1, len(sizes)), b""
    for n, data in zip(sizes, images):
        head += struct.pack("<BBBBHHII", n % 256, n % 256, 0, 0, 1, 32, len(data), offset)
        offset += len(data)
        body += data
    with open(path, "wb") as f:
        f.write(head + body)


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    write_ico(os.path.join(here, "bureau.ico"))
    pygame.image.save(sized(256), os.path.join(here, "icon_preview.png"))
