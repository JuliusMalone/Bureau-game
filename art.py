"""Графика и звук «Бюро Правок»: всё рисуется кодом, PNG из assets/ имеют приоритет."""
import array
import math
import os
import random
import sys

import hd as pygame

W, H = 1280, 720
DESK_Y = 262
INK = (38, 28, 26)
SEAL_BLUE = (40, 62, 132)
BASE_DIR = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, "frozen", False) else __file__))


def load_asset(name):
    for ext in (".png", ".jpg", ".jpeg", ".webp"):
        path = os.path.join(BASE_DIR, "assets", name + ext)
        if os.path.exists(path):
            try:
                return pygame.image.load(path).convert_alpha()
            except pygame.error:
                return None
    return None


def cover(img, size):
    """Заполнить область целиком без растяжения: лишнее обрезается по краям."""
    k = max(size[0] / img.get_width(), size[1] / img.get_height())
    big = pygame.transform.smoothscale(img, (math.ceil(img.get_width() * k), math.ceil(img.get_height() * k)))
    out = pygame.Surface(size, pygame.SRCALPHA)
    out.blit(big, ((size[0] - big.get_width()) // 2, (size[1] - big.get_height()) // 2))
    return out


def remove_background(img):
    """Если у картинки нет прозрачности, а верхние углы одного цвета — вырезать этот фон."""
    raw = pygame._pg
    w, h = img.get_size()
    a, b = img.get_at((1, 1)), img.get_at((w - 2, 1))
    if a.a < 250 or b.a < 250 or max(abs(a[i] - b[i]) for i in range(3)) > 28:
        return img
    similar = raw.mask.from_threshold(img, a, (36, 36, 36, 255))
    outside = raw.mask.Mask((w, h))
    for part in similar.connected_components():
        r = part.get_bounding_rects()[0]
        if r.left == 0 or r.top == 0 or r.right == w:     # только то, что касается краёв
            outside.draw(part, (0, 0))
    cut = img.copy()
    cut.blit(outside.to_surface(setcolor=(255, 255, 255, 255), unsetcolor=(0, 0, 0, 0)), (0, 0), special_flags=raw.BLEND_RGBA_SUB)
    return cut


def load_portrait(name, size=(288, 258)):
    loaded = load_asset(name)
    if loaded is None:
        return None
    raw = pygame._pg
    img = loaded.s
    if max(img.get_size()) > 1200:
        k = 1200 / max(img.get_size())
        img = raw.transform.smoothscale(img, (int(img.get_width() * k), int(img.get_height() * k)))
    img = remove_background(img)
    box = img.get_bounding_rect()
    if box.w and box.h:
        img = img.subsurface(box)
    tw, th = round(size[0] * pygame.S), round(size[1] * pygame.S)
    k = min(tw / img.get_width(), th / img.get_height())
    small = raw.transform.smoothscale(img, (max(1, int(img.get_width() * k)), max(1, int(img.get_height() * k))))
    out = raw.Surface((tw, th), raw.SRCALPHA)
    out.blit(small, ((tw - small.get_width()) // 2, th - small.get_height()))
    return pygame.Surface(raw=out)

# ------------------------------------------------------------------ пиксельный шрифт 5x7
_GLYPHS = {
    "А": "ehhvhhh", "Б": "vgguhhu", "В": "uhhuhhu", "Г": "vgggggg", "Д": "6aaaavh", "Е": "vgguggv", "Ж": "lle4ell",
    "З": "eh161he", "И": "hhjlphh", "Й": "a4hjlph", "К": "hikokih", "Л": "799999p", "М": "hrllhhh", "Н": "hhhvhhh",
    "О": "ehhhhhe", "П": "vhhhhhh", "Р": "uhhuggg", "С": "ehggghe", "Т": "v444444", "У": "hhhf11e", "Ф": "4ellle4",
    "Х": "hha4ahh", "Ц": "iiiiiv1", "Ч": "hhhf111", "Ш": "llllllv", "Щ": "lllllv1", "Ъ": "o88e99e", "Ы": "hhhtllt",
    "Ь": "ggguhhu", "Э": "eh171he", "Ю": "illtlli", "Я": "fhhf59h",
    "0": "ehjlphe", "1": "4c4444e", "2": "eh1248v", "3": "v2421he", "4": "26aiv22", "5": "vgu11he", "6": "68guhhe",
    "7": "v124888", "8": "ehhehhe", "9": "ehhf12c",
    ".": "00000cc", ",": "0000c48", ":": "0cc0cc0", "!": "4444404", "?": "eh12404", "-": "000v000", "+": "044v440",
    "%": "op248j3", "«": "05aka50", "»": "0ka5ak0", "(": "2488842", ")": "8422248", "/": "01248g0", "[": "e88888e",
    "]": "e22222e", "_": "000000v", " ": "0000000",
}
_cache = {}


def _metrics(scale, k):
    p = max(1, int(scale * k + 0.5))
    return p, p // 2, 5 * p + p // 2 + p


def pix_width(s, scale=2):
    p, _, step = _metrics(scale, pygame.S)
    return int((len(s) * step - p) / pygame.S + 0.99)


def pix(surf, s, pos, col, scale=2, center=False, shadow=None):
    s = s.upper().replace("Ё", "Е").replace("—", "-").replace("–", "-")
    k = surf.k
    key = (s, col, scale, shadow, k)
    img = _cache.get(key)
    if img is None:
        p, bold, step = _metrics(scale, k)
        off_s = max(1, round(2 * k))
        raw = pygame._pg.Surface((max(1, len(s) * step + off_s + bold), 7 * p + off_s), pygame.SRCALPHA)
        layers = ([(shadow, off_s)] if shadow else []) + [(col, 0)]
        for color, off in layers:
            for i, ch in enumerate(s):
                for r, row in enumerate(_GLYPHS.get(ch, _GLYPHS["?"])):
                    bits = int(row, 32)
                    for c in range(5):
                        if bits & (16 >> c):
                            raw.fill(color, (i * step + c * p + off, r * p + off, p + bold, p))
        img = pygame.Surface(k=k, raw=raw)
        if len(_cache) > 900:
            _cache.clear()
        _cache[key] = img
    x, y = pos
    if center:
        x -= pix_width(s, scale) // 2
    surf.blit(img, (x, y))


def wrap(s, measure, width):
    out = []
    for para in s.split("\n"):
        if measure(para) <= width:
            out.append(para)
            continue
        line = ""
        for word in para.split(" "):
            test = line + " " + word if line else word
            if measure(test) <= width or not line:
                line = test
            else:
                out.append(line)
                line = word
        out.append(line)
    return out


# ------------------------------------------------------------------ шрифты бумаг
F_TYPE = None
F_TEXT = None
F_BIG = None


def init_fonts():
    global F_TYPE, F_TEXT, F_BIG
    F_TYPE = pygame.font.SysFont("tahoma", 21)
    F_TEXT = pygame.font.SysFont("tahoma", 21, bold=True)
    F_BIG = pygame.font.SysFont("tahoma", 40, bold=True)


def typed_text(surf, s, pos, col=INK, seed=0):
    """Строка «из печатной машинки»: буквы пляшут и пропечатаны неровно."""
    surf.blit(F_TYPE.render(s, False, col), pos)


def type_width(s):
    return F_TYPE.size(s)[0]


def tiny(surf, s, center, col):
    """Крошечные цифры 3x5 для настенного календаря."""
    glyphs = ("75557", "26227", "71747", "71717", "55711", "74717", "74757", "71111", "75757", "75717")
    x = (int(center[0]) - len(s) * 4 + 1) // 2 * 2
    top = (int(center[1]) - 5) // 2 * 2
    for ch in s:
        for r, row in enumerate(glyphs[int(ch)]):
            for c in range(3):
                if int(row) & (4 >> c):
                    surf.fill(col, (x + c * 2, top + r * 2, 2, 2))
        x += 8


# ------------------------------------------------------------------ бумага
def fine_grain(surf, rnd, density, power, area=None):
    """Зерно размером в один настоящий пиксель — фактура, которой нет при растягивании."""
    raw, k = surf.s, surf.k
    r = pygame.Rect(0, 0, *raw.get_size())
    if area:
        r = pygame.Rect(int(area[0] * k), int(area[1] * k), int(area[2] * k), int(area[3] * k)).clip(r)
    for _ in range(int(r.w * r.h * density)):
        x, y = rnd.randrange(r.x, r.right), rnd.randrange(r.y, r.bottom)
        c = raw.get_at((x, y))
        d = rnd.randint(-power, power)
        raw.set_at((x, y), (max(0, min(255, c[0] + d)), max(0, min(255, c[1] + d)), max(0, min(255, c[2] + d)), c[3]))


def _stain(s, rnd, kind=None):
    w, h = s.get_size()
    layer = pygame.Surface((w, h), pygame.SRCALPHA)
    cx, cy = rnd.randrange(w), rnd.randrange(h)
    kind = kind or rnd.choice(["ring", "splash", "blot", "finger", "drip", "dust"])
    brown = (126, 88, 48)
    if kind == "ring":
        r = rnd.randint(22, 40)
        start = rnd.uniform(0, 6)
        for i in range(3):
            pygame.draw.arc(layer, brown + (34,), (cx - r + i, cy - r + i, 2 * r, 2 * r), start, start + rnd.uniform(3.4, 6.0), 3)
    elif kind == "splash":
        for _ in range(rnd.randint(18, 40)):
            a, d = rnd.uniform(0, math.tau), abs(rnd.gauss(0, 20))
            pygame.draw.circle(layer, brown + (rnd.randint(30, 70),), (int(cx + math.cos(a) * d), int(cy + math.sin(a) * d)),
                               max(1, int(5 - d / 8)))
    elif kind == "blot":
        pts = [(cx + math.cos(i / 11 * math.tau) * rnd.uniform(8, 24), cy + math.sin(i / 11 * math.tau) * rnd.uniform(6, 18)) for i in range(11)]
        pygame.draw.polygon(layer, brown + (30,), pts)
        pygame.draw.polygon(layer, brown + (46,), pts, 1)
    elif kind == "finger":
        for i in range(2, 15, 3):
            pygame.draw.arc(layer, (70, 56, 50, 42), (cx - i, cy - i * 1.4, i * 2, i * 2.8), rnd.uniform(0, 1), rnd.uniform(4, 6), 1)
    elif kind == "drip":
        y = cy
        for i in range(14):
            pygame.draw.circle(layer, brown + (36,), (cx + rnd.randint(-1, 1), y), max(1, 5 - i // 3))
            y += 4
    else:
        for _ in range(70):
            layer.fill((80, 60, 40, 60), (cx + rnd.randint(-40, 40), cy + rnd.randint(-30, 30), 2, 2))
    s.blit(layer, (0, 0))


def blood(s, seed):
    rnd = random.Random(seed)
    w, h = s.get_size()
    layer = pygame.Surface((w, h), pygame.SRCALPHA)
    cx, cy = w - 80, h - 105
    for _ in range(90):
        a, d = rnd.uniform(0, math.tau), abs(rnd.gauss(0, 30))
        pygame.draw.circle(layer, (112, 12, 10, rnd.randint(140, 220)), (int(cx + math.cos(a) * d), int(cy + math.sin(a) * d)),
                           max(1, int(7 - d / 8 + rnd.random() * 2)))
    for i, length in enumerate((34, 46, 50, 40)):  # смазанные следы пальцев
        x = 8 + i * 13
        pygame.draw.line(layer, (120, 16, 12, 150), (x, h - 20 - length), (x + 14, h - 20), 8)
        pygame.draw.circle(layer, (104, 10, 8, 190), (x, h - 20 - length), 5)
    s.blit(layer, (0, 0))


def paper(w, h, tint=(222, 208, 176), seed=1, wear=1.0):
    rnd = random.Random(seed)
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    s.fill(tint)

    def shade(d):
        return tuple(max(0, min(255, v + d)) for v in tint)

    for _ in range(w * h // 28):
        s.fill(shade(rnd.randint(-16, 10)), (rnd.randrange(w), rnd.randrange(h), rnd.choice((1, 2, 3)), 1))
    fine_grain(s, rnd, 0.07, 14)
    for _ in range(int(14 * wear)):  # помятости
        layer = pygame.Surface((w, h), pygame.SRCALPHA)
        x, y = rnd.randrange(w), rnd.randrange(h)
        pts = [(x, y), (x + rnd.randint(-70, 70), y + rnd.randint(-50, 50)), (x + rnd.randint(-70, 70), y + rnd.randint(-50, 50))]
        pygame.draw.polygon(layer, rnd.choice([(255, 250, 230, 22), (90, 66, 40, 18)]), pts)
        pygame.draw.line(layer, (90, 66, 40, 26), pts[0], pts[1])
        s.blit(layer, (0, 0))
    folds = []
    if rnd.random() < 0.8:
        folds.append(((0, h * rnd.uniform(0.35, 0.65)), (w, h * rnd.uniform(0.35, 0.65))))
    if rnd.random() < 0.45:
        folds.append(((w * rnd.uniform(0.3, 0.7), 0), (w * rnd.uniform(0.3, 0.7), h)))
    for a, b in folds:
        layer = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.line(layer, (92, 66, 40, 62), a, b, 2)
        pygame.draw.line(layer, (255, 250, 232, 110), (a[0] + 2, a[1] + 2), (b[0] + 2, b[1] + 2), 2)
        s.blit(layer, (0, 0))
    for _ in range(rnd.randint(2, 4)):
        _stain(s, rnd)
    for i in range(9):
        layer = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(layer, (96, 62, 32, 44 - i * 4), (i, i, w - 2 * i, h - 2 * i), 1)
        s.blit(layer, (0, 0))
    # рваные неровные края
    edge = []
    for x in range(0, w, 9):
        edge.append((x, rnd.randint(0, 3)))
    for y in range(0, h, 9):
        edge.append((w - 1 - rnd.randint(0, 3), y))
    for x in range(w - 1, 0, -9):
        edge.append((x, h - 1 - rnd.randint(0, 3)))
    for y in range(h - 1, 0, -9):
        edge.append((rnd.randint(0, 3), y))
    mask = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.polygon(mask, (255, 255, 255, 255), edge)
    s.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    # загнутый или надорванный угол
    c = rnd.randint(16, 30)
    corner = rnd.choice(("tr", "bl", "tl"))
    cx, cy, dx, dy = {"tr": (w, 0, -1, 1), "bl": (0, h, 1, -1), "tl": (0, 0, 1, 1)}[corner]
    pygame.draw.polygon(s, (0, 0, 0, 0), [(cx, cy), (cx + dx * c, cy), (cx, cy + dy * c)])
    pygame.draw.polygon(s, shade(-34), [(cx + dx * c, cy), (cx, cy + dy * c), (cx + dx * c, cy + dy * c)])
    pygame.draw.line(s, shade(-70), (cx + dx * c, cy), (cx, cy + dy * c), 1)
    return s


def seal(surf, cx, cy, waves=3, col=SEAL_BLUE, r=27):
    s = pygame.Surface((r * 2 + 4, r * 2 + 4), pygame.SRCALPHA)
    c = r + 2
    pygame.draw.circle(s, col, (c, c), r, 2)
    pygame.draw.circle(s, col, (c, c), r - 5, 1)
    for i in range(16):
        a = i / 16 * math.tau
        pygame.draw.circle(s, col, (int(c + math.cos(a) * (r - 3)), int(c + math.sin(a) * (r - 3))), 1)
    top = c - (waves - 1) * 4
    for w in range(waves):
        pygame.draw.lines(s, col, False, [(c - 13 + i, top + w * 8 + math.sin(i / 2.4) * 2) for i in range(27)], 1)
    s.set_alpha(215)
    surf.blit(s, (cx - c, cy - c))


def signature(surf, x, y, seed, col=(34, 40, 96), w=110):
    rnd = random.Random(seed)
    slant, amp, freq, loops = rnd.uniform(-0.12, 0.12), rnd.uniform(6, 13), rnd.uniform(0.2, 0.55), rnd.uniform(3, 8)
    pts = [(x + i + math.cos(i * freq) * loops, y + math.sin(i * freq) * amp * (1 - 0.5 * i / w) + i * slant) for i in range(w)]
    pygame.draw.lines(surf, col, False, pts, 2)
    cap = [(x - 4, y + 10), (x + rnd.randint(0, 14), y - rnd.randint(14, 22)), (x + rnd.randint(10, 24), y + 8)]
    pygame.draw.lines(surf, col, False, cap, 2)


# ------------------------------------------------------------------ персонажи
def person(look, t, talking):
    s = pygame.Surface((96, 86), pygame.SRCALPHA, k=1.5)
    y = int(math.sin(t * 1.7) > 0.4)
    skin = look["skin"]

    def mul(c, k):
        return tuple(max(0, min(255, int(v * k))) for v in c)

    shade, light = mul(skin, 0.74), mul(skin, 1.12)
    coat, coat_d = look["coat"], mul(look["coat"], 0.62)
    hair, hair_d = look["hair"], mul(look["hair"], 0.65)
    if look.get("long"):
        pygame.draw.ellipse(s, hair_d, (27, 8 + y, 42, 56))
    pygame.draw.polygon(s, coat, [(6, 86), (16, 62 + y), (36, 53 + y), (60, 53 + y), (80, 62 + y), (90, 86)])
    pygame.draw.polygon(s, coat_d, [(48, 86), (60, 53 + y), (80, 62 + y), (90, 86)])
    rnd = random.Random(sum(coat))
    for _ in range(150):  # фактура ткани
        px, py = rnd.randint(14, 82), rnd.randint(63, 85)
        s.fill(mul(coat, rnd.choice((0.82, 1.16))), (px, py, 1, 1))
    pygame.draw.polygon(s, (202, 194, 176), [(40, 53 + y), (56, 53 + y), (48, 70 + y)])
    pygame.draw.line(s, coat_d, (38, 54 + y), (47, 74 + y), 3)
    pygame.draw.line(s, coat_d, (58, 54 + y), (49, 74 + y), 3)
    for by in (76, 82):
        s.fill((190, 160, 100), (50, by, 2, 2))
    if look.get("tie"):
        pygame.draw.polygon(s, look["tie"], [(46, 56 + y), (50, 56 + y), (51, 72 + y), (48, 76 + y), (45, 72 + y)])
    s.fill(shade, (41, 44 + y, 14, 12))
    pygame.draw.ellipse(s, skin, (31, 12 + y, 34, 41))
    pygame.draw.ellipse(s, shade, (52, 18 + y, 12, 30))
    pygame.draw.ellipse(s, skin, (33, 15 + y, 27, 36))
    s.fill(light, (38, 22 + y, 10, 2))
    s.fill(light, (36, 36 + y, 4, 2))
    for ex in (29, 63):
        pygame.draw.ellipse(s, shade, (ex, 29 + y, 5, 10))
    pygame.draw.ellipse(s, hair, (30, 9 + y, 36, 17))
    s.fill(hair, (30, 17 + y, 4, 14))
    s.fill(hair_d, (62, 17 + y, 4, 14))
    for i in range(34, 62, 4):
        pygame.draw.line(s, hair_d, (i, 11 + y), (i - 3, 20 + y))
        s.fill(mul(hair, 1.25), (i - 1, 13 + y, 1, 2))
    if look.get("bob"):
        s.fill(hair, (29, 18 + y, 6, 28))
        s.fill(hair_d, (61, 18 + y, 6, 28))
    blink = (t % 4.3) < 0.13
    for ex in (38, 52):
        s.fill(hair_d, (ex - 1, 27 + y, 8, 2))
        if blink:
            s.fill(shade, (ex, 32 + y, 6, 1))
        else:
            s.fill((232, 226, 214), (ex, 30 + y, 6, 3))
            s.fill((42, 34, 36), (ex + 2 + int(math.sin(t * 0.6) * 1.4), 30 + y, 3, 3))
            s.fill(shade, (ex, 29 + y, 6, 1))
        s.fill(shade, (ex, 34 + y, 6, 1))
    pygame.draw.line(s, shade, (49, 31 + y), (50, 39 + y), 2)
    s.fill(shade, (45, 40 + y, 7, 1))
    mouth = 2 + (int(t * 9) % 3 if talking else 0)
    s.fill((112, 58, 56), (43, 44 + y, 11, max(1, mouth - 1)))
    if look.get("old"):
        for a, b in (((37, 37), (41, 39)), ((59, 37), (55, 39)), ((40, 43), (42, 47)), ((56, 43), (54, 47)), ((41, 21), (55, 21))):
            pygame.draw.line(s, shade, (a[0], a[1] + y), (b[0], b[1] + y))
    if look.get("scar"):
        pygame.draw.line(s, (150, 70, 66), (37, 36 + y), (43, 45 + y), 1)
    if look.get("sweat") and int(t * 2) % 3:
        s.fill((190, 220, 240), (35, 24 + y + int(t * 6) % 12, 1, 3))
    if look.get("stubble"):
        rnd = random.Random(5)
        for _ in range(80):
            s.fill(hair_d, (rnd.randint(36, 60), rnd.randint(41, 50) + y, 1, 1))
    if look.get("beard"):
        pygame.draw.polygon(s, hair, [(33, 37 + y), (41, 43 + y), (48, 41 + y), (55, 43 + y), (63, 37 + y), (60, 54 + y), (48, 64 + y), (36, 54 + y)])
        for i in range(37, 61, 3):
            pygame.draw.line(s, hair_d, (i, 47 + y), (i + 1, 57 + y))
        s.fill((100, 52, 50), (44, 46 + y, 9, mouth - 1))
    if look.get("glasses"):
        for ex in (36, 50):
            pygame.draw.rect(s, (40, 34, 30), (ex, 27 + y, 11, 9), 1)
            s.fill((220, 235, 255), (ex + 2, 29 + y, 2, 1))
        s.fill((40, 34, 30), (47, 30 + y, 3, 1))
    if look.get("hat"):
        h = look["hat"]
        pygame.draw.ellipse(s, h, (32, 2 + y, 32, 20))
        s.fill(mul(h, 0.6), (32, 15 + y, 32, 4))
        pygame.draw.ellipse(s, h, (23, 16 + y, 50, 7))
    if look.get("scarf"):
        sc = look["scarf"]
        pygame.draw.polygon(s, sc, [(36, 50 + y), (60, 50 + y), (57, 60 + y), (39, 60 + y)])
        s.fill(mul(sc, 0.7), (52, 56 + y, 8, 16))
    rim = pygame.mask.from_surface(s)
    edge = rim.copy()
    edge.erase(rim, (-1, 1))
    s.blit(edge.to_surface(setcolor=(255, 196, 120, 120), unsetcolor=(0, 0, 0, 0)), (0, 0))
    return s


# ------------------------------------------------------------------ сцена
def make_desk():
    custom = load_asset("desk")
    if custom:
        return cover(custom, (W, H - DESK_Y))
    rnd = random.Random(9)
    hh = H - DESK_Y
    s = pygame.Surface((W, hh))
    for y in range(0, hh, 2):
        base = 54 + rnd.randint(-5, 6) + (8 if (y // 90) % 2 else 0)
        for x in range(0, W, 8):
            d = int(math.sin(x / 63 + math.sin(y / 11) * 2 + y / 7) * 6) + rnd.randint(-3, 3)
            s.fill((base + d, int((base + d) * 0.63), int((base + d) * 0.43)), (x, y, 8, 2))
    for y in range(0, hh, 90):
        pygame.draw.line(s, (24, 14, 9), (0, y), (W, y), 3)
    for _ in range(260):  # царапины
        x, y = rnd.randrange(W), rnd.randrange(hh)
        pygame.draw.line(s, rnd.choice([(112, 80, 54), (34, 20, 12)]), (x, y), (x + rnd.randint(-30, 30), y + rnd.randint(-4, 4)))
    mat = pygame.Rect(232, 18, 820, 420)
    pygame.draw.rect(s, (28, 17, 10), mat.inflate(18, 18), border_radius=14)
    pygame.draw.rect(s, (36, 64, 50), mat, border_radius=10)
    for _ in range(24000):
        s.fill(rnd.choice([(41, 72, 56), (30, 56, 42), (36, 62, 50)]), (rnd.randrange(mat.x + 4, mat.right - 4), rnd.randrange(mat.y + 4, mat.bottom - 4), 2, 1))
    pygame.draw.rect(s, (150, 120, 66), mat.inflate(-14, -14), 2, border_radius=8)
    for _ in range(1400):  # тонкие волокна дерева
        x, y = rnd.randrange(W), rnd.randrange(hh)
        if not mat.inflate(20, 20).collidepoint(x, y):
            pygame.draw.aaline(s, rnd.choice([(78, 52, 34), (40, 25, 16)]), (x, y), (x + rnd.randint(14, 60), y + rnd.uniform(-1.5, 1.5)))
    fine_grain(s, rnd, 0.05, 13)
    return s


def make_wall():
    custom = load_asset("wall")
    if custom:
        return cover(custom, (W, DESK_Y + 2))
    rnd = random.Random(4)
    s = pygame.Surface((W, DESK_Y + 2))
    s.fill((46, 54, 52))
    for x in range(0, W, 36):
        s.fill((53, 62, 59), (x, 0, 14, 172))
        for y in range(14, 170, 26):
            pygame.draw.polygon(s, (66, 74, 66), [(x + 25, y), (x + 29, y + 5), (x + 25, y + 10), (x + 21, y + 5)])
    for _ in range(3000):
        s.fill(rnd.choice([(38, 44, 44), (58, 66, 62)]), (rnd.randrange(W), rnd.randrange(172), 2, 2))
    s.fill((60, 42, 32), (0, 176, W, 88))
    for x in range(8, W, 104):
        pygame.draw.rect(s, (42, 28, 20), (x, 188, 90, 66), 3)
        pygame.draw.rect(s, (80, 56, 40), (x + 4, 192, 82, 58), 1)
    s.fill((104, 76, 50), (0, 170, W, 8))
    s.fill((140, 106, 70), (0, 170, W, 2))
    for _ in range(500):
        x, y = rnd.randrange(W), rnd.randrange(180, 262)
        pygame.draw.aaline(s, rnd.choice([(74, 52, 40), (48, 32, 24)]), (x, y), (x + rnd.uniform(-1.5, 1.5), y + rnd.randint(8, 30)))
    fine_grain(s, rnd, 0.06, 10)
    return s


def make_light():
    dark = pygame.Surface((320, 180), k=1)
    dark.fill((132, 122, 132))
    for cx, cy, r, col in ((160, 112, 150, (255, 232, 190)), (92, 30, 52, (250, 222, 170)), (284, 24, 56, (220, 196, 160))):
        glow = pygame.Surface((320, 180), k=1)
        for i in range(r, 0, -3):
            k = (1 - i / r) ** 0.8 * 0.62
            pygame.draw.circle(glow, (int(col[0] * k), int(col[1] * k), int(col[2] * k)), (cx, cy), i)
        dark.blit(glow, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
    return pygame.transform.scale(dark, (W, H))


def make_filter():
    """Вместо зернистой ряби: мягкая виньетка и тёплый тон, как на старой фотографии."""
    small = pygame.Surface((64, 36), pygame.SRCALPHA, k=1)
    for y in range(36):
        for x in range(64):
            d = math.hypot((x - 31.5) / 32, (y - 17.5) / 18)
            small.set_at((x, y), (26, 12, 4, int(max(0, min(1, (d - 0.62) / 0.7)) * 190)))
    out = pygame.transform.smoothscale(small, (W, H))
    warm = pygame.Surface((W, H), pygame.SRCALPHA)
    warm.fill((150, 96, 40, 16))
    out.blit(warm, (0, 0))
    return out


class Weather:
    """Дождь за окном: капли разной глубины, порывы ветра и подтёки на стекле."""

    def __init__(self, rect):
        self.rect = pygame.Rect(rect)
        rnd = random.Random(2)
        self.city = pygame.Surface(self.rect.size)
        for y in range(self.rect.h):
            k = y / self.rect.h
            self.city.fill((int(20 + 24 * k), int(28 + 28 * k), int(50 + 28 * k)), (0, y, self.rect.w, 1))
        x = 0
        while x < self.rect.w:
            bw, bh = rnd.randint(20, 42), rnd.randint(36, 100)
            top = self.rect.h - bh
            pygame.draw.rect(self.city, (14, 20, 34), (x, top, bw, bh))
            if rnd.random() < 0.5:
                pygame.draw.polygon(self.city, (14, 20, 34), [(x, top), (x + bw // 2, top - 16), (x + bw, top)])
            for wy in range(top + 8, self.rect.h - 6, 12):
                for wx in range(x + 5, x + bw - 6, 10):
                    if rnd.random() < 0.2:
                        self.city.fill((214, 172, 90), (wx, wy, 4, 6))
            x += bw + 2
        self.drops = [self._drop(True) for _ in range(80)]
        self.beads = [[random.uniform(0, self.rect.w), random.uniform(0, self.rect.h), random.uniform(0, 4)] for _ in range(14)]

    def _drop(self, anywhere=False):
        z = random.uniform(0.35, 1.0)
        return [random.uniform(-60, self.rect.w + 60), random.uniform(0, self.rect.h) if anywhere else random.uniform(-40, 0), z]

    def draw(self, surf, t, dt, rain=True):
        r = self.rect
        surf.blit(self.city, r)
        wind = math.sin(t * 0.23) * 38 + math.sin(t * 0.71) * 20 + math.sin(t * 2.1) * 6
        surf.set_clip(r)
        for i, d in enumerate(self.drops if rain else []):
            x, y, z = d
            speed = 70 + 120 * z
            d[0] += wind * z * dt
            d[1] += speed * dt
            if d[1] > r.h:
                self.drops[i] = self._drop()
            length = 4 + 8 * z
            col = (int(80 + 70 * z), int(104 + 74 * z), int(140 + 78 * z))
            pygame.draw.aaline(surf, col, (r.x + x, r.y + y), (r.x + x - wind * z / speed * length, r.y + y - length))
        for b in (self.beads if rain else []):
            b[2] -= dt
            if b[2] < 0:
                b[1] += 22 * dt
                b[0] += random.uniform(-8, 8) * dt
                if b[1] > r.h or random.random() < 0.006:
                    if b[1] > r.h:
                        b[0], b[1] = random.uniform(0, r.w), random.uniform(0, r.h * 0.6)
                    b[2] = random.uniform(0.5, 5)
            pygame.draw.circle(surf, (150, 180, 214), (int(r.x + b[0]), int(r.y + b[1])), 2)
            surf.fill((92, 116, 150), (int(r.x + b[0]), int(r.y + b[1]) - 7, 1, 5))
        surf.set_clip(None)
        pygame.draw.rect(surf, (96, 70, 46), r.inflate(12, 12), 8)
        pygame.draw.rect(surf, (134, 102, 68), r.inflate(12, 12), 2)
        pygame.draw.line(surf, (96, 70, 46), (r.centerx, r.y), (r.centerx, r.bottom), 6)
        pygame.draw.line(surf, (96, 70, 46), (r.x, r.y + 52), (r.right, r.y + 52), 5)


# ------------------------------------------------------------------ звук
def _synth(dur, fn, vol):
    rate, _, channels = pygame.mixer.get_init()
    n = int(rate * dur)
    buf = array.array("h")
    for i in range(n):
        value = int(max(-1, min(1, fn(i / rate, i / n) * vol)) * 32767)
        for _ in range(channels):
            buf.append(value)
    return pygame.mixer.Sound(buffer=buf.tobytes())


SND = {}


def init_sound():
    def noise():
        return random.random() * 2 - 1

    try:
        SND.update(
            stamp=_synth(0.3, lambda t, k: (math.sin(2 * math.pi * 70 * t) + noise() * 0.6 * (k < 0.15)) * (1 - k) ** 3, 0.9),
            slide=_synth(0.25, lambda t, k: (noise() * 0.3 + math.sin(2 * math.pi * 240 * t) * 0.2) * math.sin(math.pi * k), 0.35),
            paper=_synth(0.18, lambda t, k: noise() * math.sin(math.pi * k) ** 2 * (0.5 + 0.5 * math.sin(90 * t)), 0.22),
            key=_synth(0.06, lambda t, k: (noise() * 0.7 + math.sin(2 * math.pi * 1900 * t) * 0.3) * (1 - k) ** 4, 0.6),
            bell=_synth(0.9, lambda t, k: (math.sin(2 * math.pi * 1568 * t) + 0.4 * math.sin(2 * math.pi * 3136 * t)) * (1 - k) ** 3, 0.25),
            drawer=_synth(0.35, lambda t, k: (noise() * 0.4 + math.sin(2 * math.pi * 130 * t) * 0.4) * math.sin(math.pi * k), 0.3),
            bad=_synth(0.35, lambda t, k: math.copysign(1, math.sin(2 * math.pi * 110 * t)) * (1 - k), 0.18),
            tick=_synth(0.03, lambda t, k: math.sin(2 * math.pi * 2600 * t) * (1 - k) ** 5, 0.2),
            phone=_synth(0.8, lambda t, k: math.sin(2 * math.pi * 900 * t) * (math.sin(2 * math.pi * 22 * t) > 0) * (1 - k * 0.5), 0.2),
        )
    except Exception:
        SND.clear()


def start_music():
    """Музыка по кругу из assets/music.ogg|mp3|wav, если файл есть."""
    for ext in (".ogg", ".mp3", ".wav"):
        path = os.path.join(BASE_DIR, "assets", "music" + ext)
        if os.path.exists(path):
            try:
                pygame.mixer.music.load(path)
                pygame.mixer.music.play(-1)
                return True
            except pygame.error:
                return False
    return False


def play(name, loops=0):
    s = SND.get(name)
    if s:
        s.play(loops)


def queue_figure(i):
    """Силуэт человека в очереди: крупные пиксели, шляпа или платок, свет по краю."""
    s = pygame.Surface((24, 50), pygame.SRCALPHA, k=1)
    body = [(60, 68, 90), (74, 62, 80), (52, 74, 80), (78, 72, 74)][i % 4]
    rim = tuple(v + 26 for v in body)
    for x, y, w, h in ((8, 6, 8, 10), (9, 5, 6, 1), (9, 16, 6, 1), (10, 17, 4, 2), (5, 19, 14, 2), (3, 21, 18, 4), (2, 25, 20, 25)):
        s.fill(body, (x, y, w, h))
    if i % 4 == 0:                      # шляпа
        s.fill(body, (7, 2, 10, 4))
        s.fill(body, (4, 6, 16, 2))
        s.fill(rim, (7, 2, 10, 1))
    elif i % 4 == 1:                    # платок
        s.fill(body, (7, 4, 10, 3))
        s.fill(body, (6, 7, 2, 12))
        s.fill(body, (16, 7, 2, 12))
        s.fill(rim, (7, 4, 10, 1))
    elif i % 4 == 2:                    # кепка
        s.fill(body, (8, 3, 9, 3))
        s.fill(body, (15, 5, 5, 1))
        s.fill(rim, (8, 3, 9, 1))
    else:
        s.fill(body, (7, 4, 10, 5))
        s.fill(rim, (7, 4, 10, 1))
    for x, y, h in ((8, 7, 9), (5, 19, 2), (3, 21, 4), (2, 25, 25), (6, 30, 20), (17, 30, 20)):
        s.fill(rim, (x, y, 1, h))
    return s
