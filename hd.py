"""Пиксельный слой поверх pygame.

Игра считает всё в координатах 1280x720, а рисуется в 640x360 (S = 0.5) и увеличивается
без сглаживания, поэтому весь кадр состоит из одинаковых крупных пикселей.
"""
import pygame as _pg

S = 0.5


def __getattr__(name):
    return getattr(_pg, name)


def _p(pt, k):
    return (round(pt[0] * k), round(pt[1] * k))


def _w(width, k):
    return 0 if width == 0 else max(1, round(width * k))


def _r(rect, k):
    if len(rect) == 2:
        (x, y), (w, h) = rect
    else:
        x, y, w, h = rect
    x0, y0 = round(x * k), round(y * k)
    x1, y1 = round((x + w) * k), round((y + h) * k)
    return _pg.Rect(x0, y0, max(1 if w > 0 else 0, x1 - x0), max(1 if h > 0 else 0, y1 - y0))


class Surface:
    def __init__(self, size=None, flags=0, k=None, raw=None):
        self.k = S if k is None else k
        self.s = raw if raw is not None else _pg.Surface((max(0, round(size[0] * self.k)), max(0, round(size[1] * self.k))), flags)

    def get_width(self):
        return round(self.s.get_width() / self.k)

    def get_height(self):
        return round(self.s.get_height() / self.k)

    def get_size(self):
        return (self.get_width(), self.get_height())

    def get_rect(self, **kw):
        r = _pg.Rect((0, 0), self.get_size())
        for key, value in kw.items():
            setattr(r, key, value)
        return r

    def fill(self, color, rect=None, special_flags=0):
        self.s.fill(color, None if rect is None else _r(rect, self.k), special_flags)

    def blit(self, src, dest, area=None, special_flags=0):
        img = src.s
        if src.k != self.k:
            img = _pg.transform.scale(img, (round(img.get_width() * self.k / src.k), round(img.get_height() * self.k / src.k)))
        self.s.blit(img, _p((dest[0], dest[1]), self.k), None if area is None else _r(area, self.k), special_flags)

    def set_alpha(self, a):
        self.s.set_alpha(a)

    def copy(self):
        return Surface(k=self.k, raw=self.s.copy())

    def convert_alpha(self):
        return Surface(k=self.k, raw=self.s.convert_alpha())

    def get_at(self, pos):
        x, y = _p(pos, self.k)
        return self.s.get_at((min(x, self.s.get_width() - 1), min(y, self.s.get_height() - 1)))

    def set_at(self, pos, color):
        self.fill(color, (pos[0], pos[1], 1, 1))

    def subsurface(self, rect):
        return Surface(k=self.k, raw=self.s.subsurface(_r(rect, self.k).clip(self.s.get_rect())))

    def set_clip(self, rect):
        self.s.set_clip(None if rect is None else _r(rect, self.k))

    def scroll(self, dx, dy):
        self.s.scroll(round(dx * self.k), round(dy * self.k))


class draw:
    @staticmethod
    def rect(surf, color, rect, width=0, border_radius=0):
        k = surf.k
        _pg.draw.rect(surf.s, color, _r(rect, k), _w(width, k), border_radius=round(border_radius * k))

    @staticmethod
    def circle(surf, color, center, radius, width=0):
        k = surf.k
        _pg.draw.circle(surf.s, color, _p(center, k), radius * k, _w(width, k))

    @staticmethod
    def ellipse(surf, color, rect, width=0):
        _pg.draw.ellipse(surf.s, color, _r(rect, surf.k), _w(width, surf.k))

    @staticmethod
    def polygon(surf, color, points, width=0):
        _pg.draw.polygon(surf.s, color, [_p(p, surf.k) for p in points], _w(width, surf.k))

    @staticmethod
    def line(surf, color, a, b, width=1):
        _pg.draw.line(surf.s, color, _p(a, surf.k), _p(b, surf.k), _w(width, surf.k))

    @staticmethod
    def lines(surf, color, closed, points, width=1):
        _pg.draw.lines(surf.s, color, closed, [_p(p, surf.k) for p in points], _w(width, surf.k))

    @staticmethod
    def arc(surf, color, rect, start, stop, width=1):
        _pg.draw.arc(surf.s, color, _r(rect, surf.k), start, stop, _w(width, surf.k))

    @staticmethod
    def aaline(surf, color, a, b):
        _pg.draw.aaline(surf.s, color, (a[0] * surf.k, a[1] * surf.k), (b[0] * surf.k, b[1] * surf.k))


class transform:
    @staticmethod
    def scale(src, size):
        return Surface(raw=_pg.transform.scale(src.s, (max(1, round(size[0] * S)), max(1, round(size[1] * S)))))

    @staticmethod
    def smoothscale(src, size):
        return Surface(raw=_pg.transform.smoothscale(src.s, (max(1, round(size[0] * S)), max(1, round(size[1] * S)))))

    @staticmethod
    def rotozoom(src, angle, zoom):
        if zoom == 1.0:
            return Surface(k=src.k, raw=_pg.transform.rotate(src.s, angle))
        return Surface(k=src.k, raw=_pg.transform.rotozoom(src.s, angle, zoom))


class Mask:
    def __init__(self, m, k):
        self.m, self.k = m, k

    def get_at(self, pos):
        x, y = _p(pos, self.k)
        w, h = self.m.get_size()
        return self.m.get_at((max(0, min(w - 1, x)), max(0, min(h - 1, y))))

    def to_surface(self, **kw):
        return Surface(k=self.k, raw=self.m.to_surface(**kw))

    def copy(self):
        return Mask(self.m.copy(), self.k)

    def erase(self, other, offset):
        self.m.erase(other.m, _p(offset, self.k))


class mask:
    @staticmethod
    def from_surface(surf):
        return Mask(_pg.mask.from_surface(surf.s), surf.k)


class _Font:
    def __init__(self, f):
        self.f = f

    def render(self, text, aa, color):
        return Surface(raw=self.f.render(text, False, color))

    def size(self, text):
        w, h = self.f.size(text)
        return (w / S, h / S)


class font:
    @staticmethod
    def SysFont(name, size, bold=False, italic=False):
        return _Font(_pg.font.SysFont(name, round(size * S), bold=bold, italic=italic))


class image:
    @staticmethod
    def load(path):
        return Surface(raw=_pg.image.load(path))

    @staticmethod
    def save(surf, path):
        _pg.image.save(surf.s, path)
