"""Паспорта-книжечки и свидетельства формата A4."""
import math
import random

import hd as pygame

import art
from art import INK, pix, pix_width, wrap

COUNTRIES = {
    "mirlen": dict(name="МИРЛЕН", full="РЕСПУБЛИКА МИРЛЕН", cover=(104, 30, 32), page=(214, 220, 200), ink=(104, 30, 32), emblem="waves"),
    "veldia": dict(name="ВЕЛЬДИЯ", full="КОРОЛЕВСТВО ВЕЛЬДИЯ", cover=(26, 48, 92), page=(222, 216, 232), ink=(30, 52, 104), emblem="crown"),
    "ostmark": dict(name="ОСТМАРК", full="РЕСПУБЛИКА ОСТМАРК", cover=(34, 78, 54), page=(232, 222, 196), ink=(30, 78, 52), emblem="tower"),
    "zarechye": dict(name="ЗАРЕЧЬЕ", full="СОЮЗ ЗАРЕЧЬЯ", cover=(54, 44, 40), page=(228, 208, 198), ink=(112, 50, 36), emblem="star"),
}


def emblem(surf, kind, cx, cy, col, r):
    pygame.draw.circle(surf, col, (cx, cy), r, 2)
    pygame.draw.circle(surf, col, (cx, cy), r - 4, 1)
    k = r / 30
    if kind == "waves":
        for w in range(3):
            pygame.draw.lines(surf, col, False, [(cx - 16 * k + i * k, cy + (w - 1) * 9 * k + math.sin(i / 2.6) * 2.4 * k) for i in range(33)], 2)
    elif kind == "crown":
        pts = [(-17, 10), (-17, -10), (-8, 0), (0, -15), (8, 0), (17, -10), (17, 10)]
        pygame.draw.polygon(surf, col, [(cx + x * k, cy + y * k) for x, y in pts])
        for x, y in ((-17, -13), (0, -18), (17, -13)):
            pygame.draw.circle(surf, col, (cx + x * k, cy + y * k), 3 * k)
    elif kind == "tower":
        pygame.draw.rect(surf, col, (cx - 9 * k, cy - 8 * k, 18 * k, 24 * k))
        for x in (-11, -3, 5):
            pygame.draw.rect(surf, col, (cx + x * k, cy - 16 * k, 6 * k, 8 * k))
    else:
        pts = []
        for i in range(10):
            a = -math.pi / 2 + i * math.pi / 5
            d = (18 if i % 2 == 0 else 8) * k
            pts.append((cx + math.cos(a) * d, cy + math.sin(a) * d))
        pygame.draw.polygon(surf, col, pts)


def photo(look, size=(84, 102)):
    """Чёрно-белое фото из того же рисунка, что и человек за окошком, но без шляпы."""
    face = art.person(dict(look, hat=None, sweat=False), 1.0, False)
    raw = pygame._pg
    crop = raw.transform.scale(face.s.subsurface((28, 4, 87, 108)), (58, 72))
    back = raw.Surface((58, 72))
    back.fill((178, 168, 150))
    back.blit(crop, (0, 0))
    gray = raw.transform.grayscale(back)
    tint = raw.Surface((58, 72))
    tint.fill((255, 236, 206))
    gray.blit(tint, (0, 0), special_flags=raw.BLEND_RGB_MULT)
    if look.get("hair", (0, 0, 0))[0] > 150 and look["hair"][1] < 110:      # рыжих видно и на фото
        warm = raw.Surface((58, 24), raw.SRCALPHA)
        warm.fill((190, 90, 30, 60))
        gray.blit(warm, (0, 0))
    out = pygame.Surface(raw=raw.transform.scale(gray, (round(size[0] * pygame.S), round(size[1] * pygame.S))))
    return out


def _leather(w, h, color, seed):
    rnd = random.Random(seed)
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.rect(s, color, (0, 0, w, h), border_radius=12)
    art.fine_grain(s, rnd, 0.16, 20)
    return s


def passport(spec, seed):
    """Возвращает (обложка, разворот)."""
    c = COUNTRIES[spec["country"]]
    gold = (222, 188, 112)
    cover = _leather(184, 256, c["cover"], seed)
    pygame.draw.rect(cover, tuple(v // 2 for v in c["cover"]), (0, 0, 16, 256), border_radius=8)
    pygame.draw.rect(cover, gold, (26, 12, 146, 232), 1, border_radius=6)
    pix(cover, c["name"], (100, 32), gold, 2, center=True)
    emblem(cover, c["emblem"], 100, 118, gold, 44)
    pix(cover, "ПАСПОРТ", (100, 196), gold, 3, center=True)

    w, h = 272, 384
    inner = _leather(w, h, c["cover"], seed + 1)
    rnd = random.Random(seed)
    for top in (8, 194):                                   # две страницы
        page = pygame.Surface((w - 16, 182), pygame.SRCALPHA)
        page.fill(c["page"])
        light = tuple(v - 18 for v in c["page"])
        for row in range(12, 182, 13):                     # защитная сетка
            pygame.draw.lines(page, light, False, [(x, row + math.sin(x / 9 + row) * 4) for x in range(0, w - 15, 4)], 1)
        art.fine_grain(page, rnd, 0.06, 12)
        inner.blit(page, (8, top))
    pygame.draw.rect(inner, tuple(v // 3 for v in c["cover"]), (8, 189, w - 16, 6))
    for x in range(14, w - 12, 12):
        pygame.draw.line(inner, (232, 226, 210), (x, 192), (x + 6, 192), 1)

    pix(inner, c["full"], (w // 2, 22), c["ink"], 1, center=True)
    pix(inner, "ПАСПОРТ", (w // 2, 40), c["ink"], 3, center=True)
    emblem(inner, c["emblem"], w // 2, 112, c["ink"], 38)
    art.typed_text(inner, "Серия " + spec["number"], (22, 164), seed=seed)

    inner.blit(photo(spec["photo"]), (18, 206))
    pygame.draw.rect(inner, c["ink"], (18, 206, 84, 102), 2)
    for x, y in ((24, 212), (96, 302)):
        pygame.draw.circle(inner, (150, 140, 120), (x, y), 3)
    y = 204
    for label, value in (("ФАМИЛИЯ", spec["surname"]), ("ИМЯ", spec["first"]), ("РОДИЛСЯ", spec["born"]), ("ВЫДАН", spec["issued"])):
        pix(inner, label, (112, y), c["ink"], 1)
        art.typed_text(inner, value, (112, y + 14), seed=seed + y)
        y += 35
    art.typed_text(inner, "Подпись:", (18, 350), seed=seed)
    art.signature(inner, 100, 356, spec["sign"])
    stamp = pygame.Surface((70, 70), pygame.SRCALPHA)
    emblem(stamp, c["emblem"], 35, 35, c["ink"], 30)
    stamp.set_alpha(150)
    inner.blit(stamp, (68, 268))
    return cover, inner


def certificate(spec, seed):
    """Лист A4 с орнаментальной рамкой; свидетельства — под ламинатом."""
    w, h = 272, 384
    laminated = "СВИДЕТЕЛЬСТВО" in spec["title"]
    rnd = random.Random(seed)
    tint = spec.get("tint", (222, 208, 176))
    sheet = pygame.Surface((w, h), pygame.SRCALPHA)
    margin = 7 if laminated else 0
    page = pygame.Rect(margin, margin, w - 2 * margin, h - 2 * margin)
    if laminated:
        pygame.draw.rect(sheet, (196, 214, 224, 120), (0, 0, w, h), border_radius=14)
    pygame.draw.rect(sheet, tint, page)
    art.fine_grain(sheet, rnd, 0.09, 13, page)
    if not laminated:
        for y in (h // 3, 2 * h // 3):                      # сгибы
            pygame.draw.line(sheet, tuple(v - 30 for v in tint), (2, y), (w - 3, y + rnd.randint(-3, 3)), 1)
            pygame.draw.line(sheet, tuple(min(255, v + 24) for v in tint), (2, y + 2), (w - 3, y + 2), 1)
    if spec.get("blood"):
        art.blood(sheet, seed)
    frame = (92, 70, 52)
    outer = page.inflate(-14, -14)
    pygame.draw.rect(sheet, frame, outer, 3)
    pygame.draw.rect(sheet, frame, outer.inflate(-12, -12), 1)
    for x in range(outer.x + 8, outer.right - 6, 9):        # плетёный орнамент
        for y in (outer.y + 4, outer.bottom - 4):
            pygame.draw.circle(sheet, frame, (x, y), 3, 1)
    for y in range(outer.y + 8, outer.bottom - 6, 9):
        for x in (outer.x + 4, outer.right - 4):
            pygame.draw.circle(sheet, frame, (x, y), 3, 1)
    for x, y in (outer.topleft, outer.topright, outer.bottomleft, outer.bottomright):
        pygame.draw.circle(sheet, tint, (x, y), 10)
        pygame.draw.circle(sheet, frame, (x, y), 10, 2)
        pygame.draw.circle(sheet, frame, (x, y), 4)
    y = 40
    emblem(sheet, "waves", w // 2, y + 4, frame, 17)
    y += 30
    for line in wrap(spec["title"], lambda s: pix_width(s, 2), w - 60):
        pix(sheet, line, (w // 2, y), INK, 2, center=True)
        y += 20
    pygame.draw.line(sheet, frame, (56, y + 3), (w - 56, y + 3), 2)
    y += 16
    for i, raw_line in enumerate(spec["lines"]):
        for line in wrap(raw_line, art.type_width, w - 56):
            art.typed_text(sheet, line, (max(28, w // 2 - art.type_width(line) / 2), y), seed=seed + i)
            y += 22
    if spec.get("seal") is not None:
        art.seal(sheet, w - 66, h - 70, spec["seal"])
    art.typed_text(sheet, "Регистратор", (28, h - 82), seed=seed)
    art.signature(sheet, 36, h - 48, seed % 50 + 200, w=80)
    if laminated:
        gloss = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.polygon(gloss, (255, 255, 255, 34), [(30, 0), (96, 0), (0, 150), (0, 62)])
        pygame.draw.polygon(gloss, (255, 255, 255, 18), [(122, 0), (142, 0), (0, 222), (0, 190)])
        pygame.draw.polygon(gloss, (255, 255, 255, 20), [(w, 210), (w, 290), (200, h), (150, h)])
        pygame.draw.rect(gloss, (255, 255, 255, 150), (1, 1, w - 2, h - 2), 1, border_radius=14)
        pygame.draw.rect(gloss, (120, 140, 156, 120), page.inflate(2, 2), 1)
        sheet.blit(gloss, (0, 0))
    return sheet
