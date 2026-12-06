"""
БЮРО ПРАВОК — версия 0.6.

ЛКМ: бумаги, инструменты, книга, часы.  Колесо: листать журнал.  ПКМ: убрать инструмент.
Пробел / Esc: пауза и настройки.  F11: на весь экран.  F2: фильтр вкл/выкл.
"""
import math
import os
import random
import sys

import hd as pygame

import art
import endings
import icon
import menu
import papers
from art import W, H, DESK_Y, INK, pix, pix_width, wrap, play
from cases import CARDS, CASES, DAYS, BOOK
import story  # noqa: F401  дни 3-7 дополняют cases

if sys.platform == "win32":      # чтобы 1920x1080 были настоящими пикселями при масштабе Windows
    try:
        import ctypes
        ctypes.windll.user32.SetProcessDPIAware()
    except (AttributeError, OSError):
        pass
pygame.mixer.pre_init(44100, -16, 2, 512)
pygame.init()
SETTINGS = menu.Settings(persist="--selftest" not in sys.argv)
pygame.display.set_caption("БЮРО ПРАВОК")
pygame.display.set_icon(icon.sized(64))
SETTINGS.apply_window()
screen = pygame.Surface((W, H))
clock = pygame.time.Clock()
art.init_fonts()
art.init_sound()
art.start_music()
SETTINGS.apply_volume()

SHIFT_SECONDS = 360          # длительность смены 09:00–18:00 в реальных секундах
CREAM = (244, 232, 204)
GOLD = (196, 164, 104)
WEEKDAYS = ["понедельник", "вторник", "среда", "четверг", "пятница", "суббота", "воскресенье"]
LAYOUT_LAT = "qwertyuiop[]asdfghjkl;'zxcvbnm,."
LAYOUT_RU = "йцукенгшщзхъфывапролджэячсмитьбю"
KB_ROWS = ["1234567890.", "йцукенгшщзхъ", "фывапролджэ", "ячсмитьбю-"]


INTRO = [
    ("ИЗВЕЩЕНИЕ", "Министерство внутреннего учёта поздравляет вас!\n\nПо итогам Ноябрьской государственной трудовой лотереи ваш номер 0311 признан выигрышным.\n\nВам предоставляется должность регистратора в Отделе метрических записей Бюро Правок города Верхний Мирлен."),
    ("УСЛОВИЯ НАЗНАЧЕНИЯ", "Явиться 3 ноября 1953 года к девяти часам утра.\n\nЖалованье сдельное: за каждое верно оформленное дело. За ошибки — замечания и вычеты. Семье выделена комната в доме для служащих.\n\nОтказ от выигрыша не предусмотрен."),
    ("ПРИПИСКА", "Внизу бланка, в графе «Прежний стаж», кто-то написал от руки: «1946» — и аккуратно зачеркнул.\n\nСестра плачет от радости: теперь будут деньги на лекарство для Миши.\n\nВы не помните, чтобы покупали лотерейный билет."),
]
ABOUT = [
    "«Бюро Правок» — игра о маленьком чиновнике. 1953 год, город над затопленными кварталами.",
    "Принимайте посетителей, сверяйте их бумаги с картотекой и Уставом, ставьте штамп и вносите правку. Подделки и ложь — отказ, кровь и чужие документы — полиция.",
    "Управление: мышь — бумаги и предметы, паспорт раскрывается щелчком. Штемпели выдвигаются справа. Пробел или Esc — пауза, F11 — на весь экран, F2 — фильтр.",
    "Вечером платите за лекарство и уголь. Семь дней, семь концовок.",
    "Автор: jm",
]
CREDITS = [
    ("БЮРО ПРАВОК", "title"), ("", ""), ("АВТОР", "head"), ("jm", ""), ("", ""),
    ("В РОЛЯХ", "head"), ("Корней Мельц — начальник отдела", ""), ("Лидия Шорох — регистратор", ""),
    ("Захар Пыль — архивариус", ""), ("Тимка — курьер", ""), ("Инспектор Сталь", ""), ("Вера Ландыш — газета", ""),
    ("Агата Беренс", ""), ("Миша — тот, ради кого всё", ""), ("", ""),
    ("ВДОХНОВЕНИЕ", "head"), ("Papers, Please · Beholder · False Echo", ""), ("", ""),
    ("ТЕХНИКА", "head"), ("Python и pygame-ce", ""), ("", ""), ("", ""),
    ("Памяти 11 214 дел Нижнего города", ""), ("", ""), ("СПАСИБО ЗА ИГРУ", "head"),
]


# ------------------------------------------------------------------ документ
class Doc:
    def __init__(self, spec, center, seed):
        self.kind = spec["kind"]
        self.title = spec["title"]
        self.cover = self.inner = self.hidden = None
        self.stamp = self.home = self.counter = None   # counter — место на окошке, пока бумагу не забрали
        self.x, self.y = center
        rnd = random.Random(seed)
        self.angle = 0.0 if self.kind == "card" else rnd.uniform(-2.5, 2.5)
        if self.kind == "pass":
            self.cover, self.inner = papers.passport(spec, seed)
            self.surf = self.cover
        elif self.kind == "cert":
            self.surf = papers.certificate(spec, seed)
        else:
            self.surf = self._sheet(spec, seed)
        self.w, self.h = self.surf.get_size()
        if spec.get("hidden"):
            self.hidden = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
            self.hidden.fill((40, 20, 90, 238))
            hy = self.h // 2 - 40
            for line in spec["hidden"]:
                art.typed_text(self.hidden, line, (30, hy), (170, 255, 215), seed)
                hy += 21
        self.refresh()

    def toggle_open(self):
        """Паспорт: раскрыть или закрыть книжечку."""
        self.surf = self.inner if self.surf is self.cover else self.cover
        self.w, self.h = self.surf.get_size()
        self.refresh()

    def _sheet(self, spec, seed):
        card = self.kind == "card"
        self.w, self.h = (326, 270) if card else (300, 300)
        tint = spec.get("tint", (236, 224, 184) if card else (222, 208, 176))
        self.surf = art.paper(self.w, self.h, tint, seed)
        if spec.get("blood"):
            art.blood(self.surf, seed)
        y = 16
        scale = 2
        for line in wrap(self.title, lambda s: pix_width(s, scale), self.w - 28):
            pix(self.surf, line, (self.w // 2, y), INK, scale, center=True)
            y += 20
        pygame.draw.line(self.surf, (110, 84, 62), (18, y + 2), (self.w - 18, y + 2), 2)
        y += 12
        for i, raw in enumerate(spec["lines"]):
            for line in wrap(raw, art.type_width, self.w - 28):
                art.typed_text(self.surf, line, (16, y), seed=seed + i)
                y += 21
        if spec.get("sign") is not None:
            art.typed_text(self.surf, "Подпись:", (16, self.h - 52), seed=seed)
            art.signature(self.surf, 132, self.h - 38, spec["sign"])
        if spec.get("sample") is not None:
            art.typed_text(self.surf, "Образец подписи:", (16, self.h - 78), seed=seed)
            art.signature(self.surf, 44, self.h - 32, spec["sample"])
        if spec.get("seal") is not None:
            art.seal(self.surf, self.w - 48, self.h - 48, spec["seal"])
        return self.surf

    def refresh(self):
        self.img = pygame.transform.rotozoom(self.surf, self.angle, 1.0)
        self.mask = pygame.mask.from_surface(self.img)
        self.thumb = pygame.transform.rotozoom(self.surf, self.angle * 1.8, 0.3)
        black = self.mask.to_surface(setcolor=(0, 0, 0, 80), unsetcolor=(0, 0, 0, 0))
        self.shadow = black
        self.hidden_img = None
        if self.hidden:
            self.hidden_img = pygame.transform.rotozoom(self.hidden, self.angle, 1.0)

    def rect(self):
        if self.counter is not None:
            return self.thumb.get_rect(center=self.counter)
        return self.img.get_rect(center=(int(self.x), int(self.y)))

    def hit(self, pos):
        r = self.rect()
        if self.counter is not None:
            return r.collidepoint(pos)
        return r.collidepoint(pos) and bool(self.mask.get_at((pos[0] - r.x, pos[1] - r.y)))

    def local(self, pos):
        a = math.radians(self.angle)
        sx, sy = pos[0] - self.x, pos[1] - self.y
        return (sx * math.cos(a) - sy * math.sin(a) + self.w / 2, sx * math.sin(a) + sy * math.cos(a) + self.h / 2)

    def imprint(self, approve, pos):
        col = (36, 110, 52) if approve else (160, 34, 28)
        label = "ОДОБРЕНО" if approve else "ОТКАЗАНО"
        box = pygame.Surface((pix_width(label, 3) + 26, 41), pygame.SRCALPHA)
        pix(box, label, (13, 10), col, 3)
        pygame.draw.rect(box, col, box.get_rect(), 4, border_radius=5)
        for _ in range(240):
            box.fill((0, 0, 0, 0), (random.randrange(box.get_width()), random.randrange(box.get_height()), 2, 2))
        box = pygame.transform.rotozoom(box, random.uniform(-6, 6) - self.angle, 1.0)
        lx, ly = self.local(pos)
        mx, my = box.get_width() // 2, box.get_height() // 2
        self.surf.blit(box, box.get_rect(center=(max(mx, min(self.w - mx, lx)), max(my, min(self.h - my, ly)))))
        self.stamp = "ok" if approve else "no"
        self.refresh()


# ------------------------------------------------------------------ игра
class Game:
    RAIL_W = 520
    BOOK_RECT = pygame.Rect(26, 548, 176, 152)

    def __init__(self):
        self.desk_img = art.make_desk()
        self.wall = art.make_wall()
        self.light = art.make_light()
        self.filter = art.make_filter()
        self.weather = art.Weather((800, 16, 214, 136))
        self.asset_cache = {}
        self.menu_bg = menu.MenuBackground()
        self.press_pos = (0, 0)
        self.queue_people = [pygame.transform.scale(art.queue_figure(i), (96, 200)) for i in range(4)]
        self.settings_open = False
        self.about_open = False
        self.mouse = (0, 0)
        self.t = 0.0
        self.dt = 1 / 60
        self.reset()

    def reset(self):
        self.state = "title"
        self.day = 0
        self.money, self.loyalty, self.trust, self.misha = 20, 50, 50, 60
        self.mistakes = 0
        self.docs, self.queue, self.log, self.talk = [], [], [], []
        self.case = self.drag = self.overlay = self.drawer = self.tool = None
        self.asked = set()
        self.reply, self.reply_t = "", 0.0
        self.typed = ""
        self.buttons = []
        self.leave_t = self.enter_t = self.shake = 0.0
        self.note, self.note_t = "", 0.0
        self.buy = {"med": False, "coal": False}
        self.flags = set()
        self.elapsed = 0.0
        self.paused = False
        self.rail_open, self.rail_x = False, float(W)
        self.stamp_anim = None
        self.page_no = 0
        self.scroll = 0
        self.confirm_police = 0.0
        self.last_minute = -1
        self.settings_open = False
        self.mail = None
        self.served = 0
        self.fail = ("", "")
        self.ending = None
        self.about_open = False
        self.page_intro = 0
        self.credits_t = 0.0

    # --------------------------------------------- ход смены
    def start_day(self):
        self.state = "work"
        self.queue = list(DAYS[self.day]["queue"])
        self.log, self.talk, self.docs = [], [], []
        self.elapsed = 0.0
        self.case = None
        self.rail_open, self.rail_x = False, float(W)
        self.page_no = 0
        self.served = 0
        self.mail = None
        self.next_visitor()

    def next_visitor(self):
        self.docs = []
        self.tool = self.overlay = self.drag = self.stamp_anim = None
        self.asked = set()
        self.reply = ""
        self.rail_open = False
        if not self.queue:
            self.end_shift()
            return
        cid = self.queue.pop(0)
        self.case = dict(CASES[cid], id=cid)
        for i, spec in enumerate(self.case["docs"]):
            d = Doc(spec, (500, 480), sum(map(ord, cid)) + i * 17)
            d.counter = d.home = (482 + i * 112, 268)
            self.docs.append(d)
        self.notify("Перетащите бумаги с окошка на стол. Паспорт раскрывается щелчком.", 5)
        mail = DAYS[self.day].get("mail")
        if mail and mail["after"] == self.served:
            self.mail = mail
            self.overlay = "mail"
            play("bell")
        self.served += 1
        self.talk.append(("", "— " + self.case["name"] + " —"))
        self.say(self.case["say"])
        self.enter_t = 1.0
        play("bell")
        play("paper")

    def say(self, s):
        self.reply, self.reply_t = s, 0.0
        self.talk.append((self.case["name"], s))

    def ask(self, i):
        q, a = self.case["qa"][i]
        self.asked.add(i)
        self.talk.append(("Вы", q))
        self.say(a)
        play("paper")

    def notify(self, s, t=3.0):
        self.note, self.note_t = s, t

    def end_shift(self):
        missed = len(self.queue) + (1 if self.case and self.leave_t <= 0 and self.elapsed >= SHIFT_SECONDS else 0)
        if self.elapsed >= SHIFT_SECONDS and missed:
            self.loyalty -= 4 * missed
            self.log.append((f"Не успели принять: {missed}. Очередь разошлась с руганью.", 0, False))
        self.case = None
        self.queue = []
        self.docs = []
        self.overlay = self.drag = self.tool = None
        self.leave_t = 0
        self.paused = False
        self.buy = {"med": False, "coal": False}
        self.state = "report"

    def submit(self, typed=""):
        c = self.case
        app = next(d for d in self.docs if d.kind == "app")
        decision = app.stamp
        good = True
        name = c["name"]
        if c["correct"] == "moral":
            text, trust, loyalty, flag = c["moral_ok" if decision == "ok" else "moral_no"]
            self.trust += trust
            self.loyalty += loyalty
            result = f"{name}: {text}"
            if decision == "ok" and c["type"] and typed.lower() != c["type"].lower():
                result += " Но в записи опечатка — бумага не поможет."
                good = False
            elif flag:
                self.flags.add(flag)
        elif c["correct"] == "police":
            good = False
            result = f"{name}: ОШИБКА, надо было звонить в полицию. {c['why']}"
        else:
            good = decision == c["correct"]
            result = f"{name}: верно. {c['why']}" if good else f"{name}: ОШИБКА. {c['why']}"
            if good and decision == "ok" and typed.lower() != c["type"].lower():
                good = False
                result = f"{name}: ОПЕЧАТКА в записи («{typed}» вместо «{c['type']}»)."
        if decision == "ok" and c.get("bribe"):
            self.money += c["bribe"]
            self.loyalty -= 10
            result += f" Вы взяли конверт: +{c['bribe']} марок."
        self.finish_case(result, good)

    def answer_mail(self, choice):
        _, money, trust, loyalty, flag, result = choice
        self.money += money
        self.trust += trust
        self.loyalty += loyalty
        self.flags.add(flag)
        self.log.append((result, money, True))
        self.overlay = None
        self.mail = None
        self.notify(result, 4)
        play("drawer")

    def ov_mail(self, mouse):
        self.shade(200)
        self.panel(pygame.Rect(330, 60, 620, 36), (120, 92, 44))
        pix(screen, "ПНЕВМОПОЧТА", (640, 71), CREAM, 2, center=True)
        screen.blit(art.paper(620, 460, (224, 210, 176), 91), (330, 108))
        pix(screen, self.mail["title"], (640, 140), (120, 34, 28), 2, center=True)
        y = 184
        for line in wrap(self.mail["text"], lambda s: art.F_TEXT.size(s)[0], 540):
            self.serif(line, (370, y))
            y += 24
        for i, choice in enumerate(self.mail["choices"]):
            self.button(pygame.Rect(330 + i * 320, 590, 300, 52), choice[0], lambda ch=choice: self.answer_mail(ch), mouse)
    def call_police(self):
        if not self.case or self.leave_t > 0:
            return
        if self.confirm_police <= 0:
            self.confirm_police = 3.0
            self.notify("Позвонить в полицию на этого человека? Нажмите телефон ещё раз.", 3)
            play("drawer")
            return
        self.confirm_police = 0
        play("phone")
        c = self.case
        if c["correct"] == "police":
            self.trust += 10
            self.loyalty += 6
            self.finish_case(f"{c['name']}: полиция увела его. {c['why']}", True)
        else:
            self.trust -= 12
            self.finish_case(f"{c['name']}: ЛОЖНЫЙ ВЫЗОВ. Человека продержали ночь в участке.", False)

    def finish_case(self, result, good):
        if good:
            pay = 12
        else:
            self.mistakes += 1
            self.loyalty -= 8
            pay = 0 if self.mistakes == 1 else -6
            play("bad")
        self.money += pay
        self.log.append((result, pay, good))
        self.notify("Дело ушло в архив." if good else "Пневмопочта: из Инспекции пришло замечание.", 3)
        self.overlay = self.drag = None
        self.rail_open = False
        self.leave_t = 1.0
        play("paper")

    def end_evening(self):
        cost = (15 if self.buy["med"] else 0) + (8 if self.buy["coal"] else 0)
        self.money -= cost + 10
        self.misha = max(0, min(100, self.misha + (12 if self.buy["med"] else -18) + (6 if self.buy["coal"] else -10)))
        if self.misha <= 0:
            self.fail = ("МИША", "Ночью кашель стих. Сестра сидела у кровати до утра и не плакала.\n\nНа службу вы больше не вышли. Некому стало приносить уголь.")
            self.state = "fail"
        elif self.loyalty <= 0:
            self.fail = ("АРЕСТ", "За вами пришли до рассвета. Инспектор Сталь вежливо подождал, пока вы наденете пальто.\n\nНаутро в картотеке Бюро не нашлось карточки с вашим именем.")
            self.state = "fail"
        else:
            self.state = "scene"
        play("drawer")

    def next_day(self):
        if self.day + 1 < len(DAYS):
            self.day += 1
            self.state = "brief"
        elif self.loyalty <= 15:
            self.finish_story("water")
        else:
            self.state = "choice"

    def finish_story(self, key):
        self.ending = key
        self.state = "ending"
        play("bell")

    def toggle(self, k, cost):
        total = sum(c for key, c in (("med", 15), ("coal", 8)) if self.buy[key])
        if not self.buy[k] and self.money - total - cost < 0:
            play("bad")
            return
        self.buy[k] = not self.buy[k]
        play("paper")

    # --------------------------------------------- печати
    def toggle_rail(self):
        self.rail_open = not self.rail_open
        self.tool = None
        play("slide")

    def stamp_heads(self):
        x = int(self.rail_x)
        return {"no": pygame.Rect(x + 50, 262, 190, 104), "ok": pygame.Rect(x + 280, 262, 190, 104)}

    def press(self, key):
        if self.stamp_anim or not self.case or self.leave_t > 0:
            return
        self.stamp_anim = [key, 0.0, False]

    def stamp_hit(self, key):
        head = self.stamp_heads()[key]
        point = (head.centerx, 430)
        play("stamp")
        self.shake = 6
        for d in reversed(self.docs):
            if d.hit(point):
                if d.kind != "app":
                    self.notify("Под печатью не заявление.", 2.5)
                elif d.stamp:
                    self.notify("Штамп уже стоит.", 2)
                else:
                    d.imprint(key == "ok", point)
                    self.notify("Теперь перетащите заявление в лоток «Исходящие».", 4)
                return
        self.notify("Под печатью пусто. Положите заявление в рамку под ней.", 2.5)

    # --------------------------------------------- ввод
    def type_char(self, ch):
        if len(self.typed) < 16:
            self.typed += ch.upper() if not self.typed else ch
            play("key")

    def erase(self):
        self.typed = self.typed[:-1]
        play("key")

    def finish_type(self):
        if self.typed:
            play("bell")
            self.submit(self.typed)

    def open(self, name):
        self.overlay = name
        self.drawer = None
        self.tool = None
        self.scroll = 0
        play("drawer" if name == "cards" else "paper")

    def close(self):
        self.overlay = self.drawer = None
        play("paper")

    def keydown(self, ev):
        if ev.key == pygame.K_F2:
            SETTINGS.flip("filter")
        elif ev.key == pygame.K_F11:
            SETTINGS.data["mode"] = 0 if SETTINGS["mode"] else 1
            SETTINGS.apply_window()
            SETTINGS.save()
        elif ev.key == pygame.K_ESCAPE and self.about_open:
            self.about_open = False
        elif ev.key == pygame.K_ESCAPE and self.overlay == "mail" and not self.settings_open:
            self.paused = not self.paused
        elif ev.key == pygame.K_ESCAPE:
            if self.settings_open:
                self.settings_open = False
            elif self.paused:
                self.paused = False
            elif self.overlay:
                self.close()
            elif self.rail_open:
                self.toggle_rail()
            elif self.tool:
                self.tool = None
            elif self.state == "work":
                self.paused = True
        elif ev.key == pygame.K_SPACE and self.state == "work" and self.overlay != "type":
            self.paused = not self.paused
        elif self.overlay == "type" and not self.paused:
            if ev.key == pygame.K_BACKSPACE:
                self.erase()
            elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.finish_type()
            else:
                ch = ev.unicode.lower()
                if ch and ch in LAYOUT_LAT and not (ch == "." and self.case["field"].startswith("Дата")):
                    ch = LAYOUT_RU[LAYOUT_LAT.index(ch)]
                if ch and (ch in LAYOUT_RU or ch in "0123456789.-ё "):
                    self.type_char(ch)

    def wheel(self, dy):
        if self.overlay == "log":
            self.scroll = max(0, self.scroll + dy)
        elif self.overlay == "book":
            self.flip(-dy)

    def mousedown(self, pos, button):
        if button == 3:
            self.tool = None
            return
        if button != 1:
            return
        for rect, fn in reversed(self.buttons):
            if rect.collidepoint(pos):
                fn()
                return
        if self.state != "work" or self.overlay or self.paused or self.leave_t > 0:
            return
        if self.rail_open and pygame.Rect(int(self.rail_x), 270, self.RAIL_W, 96).collidepoint(pos):
            return
        for d in reversed(self.docs):
            if d.hit(pos):
                self.docs.remove(d)
                self.docs.append(d)
                self.drag = (d, (pos[0] - d.x, pos[1] - d.y))
                self.press_pos = pos
                play("paper")
                return
        if self.BOOK_RECT.collidepoint(pos):
            self.open("book")

    def outbox(self):
        return pygame.Rect(1076, 590, 190, 116)

    def mouseup(self, pos):
        if not self.drag:
            return
        d = self.drag[0]
        self.drag = None
        if d.counter is not None:
            return                      # отпустили у окошка — бумага осталась там
        if d.cover is not None and math.dist(pos, self.press_pos) < 6:
            d.toggle_open()
            play("paper")
            return
        if d.home and pos[1] < DESK_Y + 30:
            d.counter = d.home          # вернули посетителю
            return
        if d.kind == "app" and self.outbox().collidepoint(pos) and self.case:
            if not d.stamp:
                self.notify("Сначала поставьте штамп (штемпели справа).", 3)
                d.x, d.y = 520, 480
            elif d.stamp == "ok" and self.case["type"]:
                self.open("type")
                self.typed = ""
            else:
                self.submit("")
        elif d.kind == "card" and self.cab_rect().collidepoint(pos):
            self.docs.remove(d)
            play("drawer")

    def cab_rect(self):
        return pygame.Rect(1076, 478, 190, 44)

    def pull_card(self, name):
        lines, sign, hidden = CARDS[name]
        if any(d.kind == "card" and d.title.endswith(name) for d in self.docs):
            self.notify("Эта карточка уже на столе.", 2)
        else:
            n = sum(1 for d in self.docs if d.kind == "card")
            spec = dict(kind="card", title="КАРТОЧКА: " + name, lines=lines, sample=sign, hidden=hidden)
            self.docs.append(Doc(spec, (880 - n * 24, 540 + n * 18), sum(map(ord, name))))
        self.close()

    def open_drawer(self, ch):
        self.drawer = ch
        play("drawer")

    def flip(self, step):
        n = sum(1 for p in BOOK if p[2] <= self.day)
        new = max(0, min(n - 1, self.page_no + (2 if step > 0 else -2 if step < 0 else 0)))
        new -= new % 2
        if new != self.page_no:
            self.page_no = new
            play("paper")

    def pick(self, key):
        self.tool = None if self.tool == key else key
        self.rail_open = False
        play("paper")

    # --------------------------------------------- обновление
    def minutes(self):
        return int(9 * 60 + min(1.0, self.elapsed / SHIFT_SECONDS) * 9 * 60)

    def update(self, dt):
        self.dt = dt
        self.t += dt
        if self.paused:
            return
        self.trust = max(0, min(100, self.trust))
        self.loyalty = max(0, min(100, self.loyalty))
        self.reply_t += dt
        if self.state == "credits":
            self.credits_t += dt
        self.note_t = max(0, self.note_t - dt)
        self.shake = max(0, self.shake - 24 * dt)
        self.confirm_police = max(0, self.confirm_police - dt)
        self.enter_t = max(0, self.enter_t - dt * 1.4)
        target = W - self.RAIL_W if self.rail_open else W
        self.rail_x += (target - self.rail_x) * min(1, dt * 12)
        if self.stamp_anim:
            self.stamp_anim[1] += dt
            if not self.stamp_anim[2] and self.stamp_anim[1] >= 0.12:
                self.stamp_anim[2] = True
                self.stamp_hit(self.stamp_anim[0])
            if self.stamp_anim[1] >= 0.4:
                self.stamp_anim = None
        if self.state == "work" and self.overlay != "mail":
            self.elapsed += dt
            m = self.minutes()
            if m >= 17 * 60 and m // 10 != self.last_minute:
                self.last_minute = m // 10
                play("tick")
                if m < 17 * 60 + 10:
                    self.notify("Через час Бюро закрывается!", 4)
            if self.elapsed >= SHIFT_SECONDS:
                play("bell")
                self.end_shift()
                return
        if self.leave_t > 0:
            self.leave_t -= dt * 1.3
            if self.leave_t <= 0:
                self.leave_t = 0
                self.next_visitor()
        if self.drag:
            d, off = self.drag
            mx, my = self.mouse
            if d.counter is not None:
                if my > DESK_Y + 30:            # забрали с окошка: бумага разворачивается
                    d.counter = None
                    d.x, d.y = mx, my
                    self.drag = (d, (0, 0))
                    play("paper")
            else:
                low = 150 if d.home else DESK_Y + 60
                d.x = max(60, min(W - 60, mx - off[0]))
                d.y = max(low, min(H - 20, my - off[1]))

    # --------------------------------------------- элементы
    def panel(self, rect, fill=(34, 26, 24), edge=GOLD, radius=8):
        pygame.draw.rect(screen, (12, 8, 8), rect.move(3, 4), border_radius=radius)
        pygame.draw.rect(screen, fill, rect, border_radius=radius)
        pygame.draw.rect(screen, edge, rect, 2, border_radius=radius)

    def button(self, rect, label, fn, mouse, active=False, scale=2, fill=(88, 62, 44)):
        hov = rect.collidepoint(mouse)
        col = (160, 118, 60) if active else tuple(min(255, v + 30) for v in fill) if hov else fill
        self.panel(rect, col)
        lines = wrap(label, lambda s: pix_width(s, scale), rect.w - 12)
        y = rect.centery - (len(lines) * (7 * scale + 4) - 4) // 2
        for line in lines:
            pix(screen, line, (rect.centerx, y), CREAM, scale, center=True, shadow=(30, 18, 10))
            y += 7 * scale + 4
        self.buttons.append((rect, fn))

    def shade(self, alpha=190):
        s = pygame.Surface((W, H), pygame.SRCALPHA)
        s.fill((8, 6, 10, alpha))
        screen.blit(s, (0, 0))

    def serif(self, s, pos, col=INK, center=False, font=None):
        img = (font or art.F_TEXT).render(s, True, col)
        screen.blit(img, (pos[0] - img.get_width() // 2 if center else pos[0], pos[1]))

    # --------------------------------------------- стена
    def draw_clock(self, cx, cy, r):
        m = self.minutes() if self.state == "work" else 9 * 60
        pygame.draw.circle(screen, (20, 14, 10), (cx + 3, cy + 5), r + 6)
        for i in range(6):  # цепочка
            pygame.draw.ellipse(screen, (190, 154, 80), (cx - 4, cy - r - 30 + i * 4, 8, 6), 2)
        pygame.draw.circle(screen, (196, 158, 78), (cx, cy - r - 6), max(6, r // 6), 3)
        pygame.draw.circle(screen, (150, 114, 52), (cx, cy), r + 6)
        pygame.draw.circle(screen, (232, 196, 110), (cx, cy), r + 6, 2)
        pygame.draw.circle(screen, (236, 228, 204), (cx, cy), r)
        pygame.draw.circle(screen, (120, 90, 44), (cx, cy), r, 2)
        for i in range(60):
            a = i / 60 * math.tau
            inner = r - (8 if i % 5 == 0 else 4)
            pygame.draw.line(screen, INK, (cx + math.sin(a) * inner, cy - math.cos(a) * inner),
                             (cx + math.sin(a) * (r - 3), cy - math.cos(a) * (r - 3)), 2 if i % 5 == 0 else 1)
        sc = 1 if r < 80 else 3
        for label, dx, dy in (("12", 0, -1), ("3", 1, 0), ("6", 0, 1), ("9", -1, 0)):
            pix(screen, label, (cx + dx * (r - 16 - sc * 3), cy + dy * (r - 16 - sc * 2) - 3 * sc), INK, sc, center=True)
        for frac, length, width in (((m % 720) / 720, r * 0.5, max(3, r // 12)), ((m % 60) / 60, r * 0.74, max(2, r // 24))):
            a = frac * math.tau
            pygame.draw.line(screen, (34, 22, 18), (cx, cy), (cx + math.sin(a) * length, cy - math.cos(a) * length), width)
        a = (self.t % 60) / 60 * math.tau
        pygame.draw.line(screen, (160, 30, 24), (cx, cy), (cx + math.sin(a) * r * 0.78, cy - math.cos(a) * r * 0.78), 1)
        pygame.draw.circle(screen, (150, 114, 52), (cx, cy), max(3, r // 14))

    def draw_calendar(self, rect, scale):
        date = DAYS[self.day]["date"]
        self.panel(rect, (232, 224, 200), (120, 90, 60), 3)
        head = pygame.Rect(rect.x, rect.y, rect.w, 8 * scale + 10)
        pygame.draw.rect(screen, (128, 36, 30), head)
        pix(screen, "НОЯБРЬ 1953" if scale > 1 else "НОЯБРЬ", (rect.centerx, head.y + (5 if scale > 1 else 2)), CREAM, scale, center=True)
        for x in (rect.x + rect.w // 4, rect.right - rect.w // 4):
            pygame.draw.circle(screen, (60, 46, 36), (x, rect.y), 3 + scale)
        cw = (rect.w - 8) / 7
        top = head.bottom + 4
        rh = (rect.bottom - top - 4) / (7 if scale > 1 else 6)
        if scale > 1:
            for i, wd in enumerate(["ПН", "ВТ", "СР", "ЧТ", "ПТ", "СБ", "ВС"]):
                pix(screen, wd, (int(rect.x + 4 + cw * i + cw / 2), int(top + 4)), (150, 40, 30) if i == 6 else INK, scale, center=True)
            top += rh
        for day in range(1, 31):
            cell = day + 5            # 1 ноября 1953 — воскресенье
            col, row = cell % 7, cell // 7
            cx, cy = rect.x + 4 + cw * col + cw / 2, top + rh * row + rh / 2
            color = (150, 40, 30) if col == 6 else INK
            if day == date.day:
                size = (cw - 1, rh - 1)
                pygame.draw.rect(screen, (190, 32, 26), (cx - size[0] / 2, cy - size[1] / 2, *size), border_radius=int(rh / 2.4))
                color = (255, 246, 230)
            if scale > 1:
                pix(screen, str(day), (int(cx), int(cy - 3.5 * scale)), color, scale, center=True)
            else:
                art.tiny(screen, str(day), (int(cx), int(cy)), color)

    def draw_booth(self):
        screen.blit(self.wall, (0, 0))
        self.weather.draw(screen, self.t, self.dt, SETTINGS["rain"])
        booth = pygame.Rect(430, 10, 330, 244)
        pygame.draw.rect(screen, (20, 22, 28), booth)
        screen.set_clip(booth)
        for i in reversed(range(min(4, len(self.queue)))):
            qx = (430, 668, 466, 632)[i] + int(math.sin(self.t * 0.5 + i) * 1.4) * 4
            screen.blit(self.queue_people[i], (qx, (62, 62, 40, 40)[i] + int(math.sin(self.t * 1.3 + i * 2) > 0.6) * 4))
        if self.case:
            cid = self.case["id"]
            if cid not in self.asset_cache:
                self.asset_cache[cid] = art.load_portrait(cid)
            img = self.asset_cache[cid]
            breath = 0
            if img is not None:
                breath = int(round(math.sin(self.t * 1.7) * 2))     # живое дыхание для картинки
            else:
                img = art.person(self.case["look"], self.t, self.reply_t < min(3.0, len(self.reply) * 0.03))
            slide = int(self.enter_t ** 2 * -300) + int((1 - self.leave_t) ** 2 * 340 if self.leave_t > 0 else 0)
            screen.blit(pygame.transform.scale(img, (288, 258)), (451 + slide, 4 + breath))
        screen.set_clip(None)
        glass = pygame.Surface(booth.size, pygame.SRCALPHA)
        pygame.draw.polygon(glass, (200, 220, 230, 16), [(20, 0), (90, 0), (10, 244), (0, 244), (0, 60)])
        pygame.draw.polygon(glass, (200, 220, 230, 10), [(224, 0), (254, 0), (164, 244), (134, 244)])
        screen.blit(glass, booth.topleft)
        pygame.draw.rect(screen, (112, 82, 50), booth.inflate(20, 14), 10, border_radius=4)
        pygame.draw.rect(screen, (150, 116, 74), booth.inflate(20, 14), 2, border_radius=4)
        pygame.draw.rect(screen, (60, 42, 28), (402, 246, 386, 18))
        pygame.draw.rect(screen, (176, 140, 84), (402, 246, 386, 3))
        pygame.draw.line(screen, (20, 20, 20), (370, 0), (370, 24), 3)
        pygame.draw.polygon(screen, (40, 92, 70), [(346, 48), (358, 24), (382, 24), (394, 48)])
        pygame.draw.ellipse(screen, (255, 236, 180), (355, 43, 30, 10))

    # --------------------------------------------- рабочий экран
    def draw_hud(self):
        cards = [("МАРКИ", str(self.money), None, (214, 172, 70)), ("МИША", f"{self.misha}%", self.misha, (200, 70, 66)),
                 ("МИНИСТЕРСТВО", str(self.loyalty), self.loyalty, (80, 130, 200)), ("ГОРОД", str(self.trust), self.trust, (110, 168, 90))]
        for i, (label, value, bar, col) in enumerate(cards):
            r = pygame.Rect(12 + (i % 2) * 160, 10 + (i // 2) * 58, 152, 50)
            glass = pygame.Surface(r.size, pygame.SRCALPHA)
            pygame.draw.rect(glass, (14, 12, 16, 205), glass.get_rect(), border_radius=12)
            screen.blit(glass, r.topleft)
            pygame.draw.rect(screen, col, (r.x, r.y + 10, 4, r.h - 20), border_radius=2)
            pix(screen, label, (r.x + 12, r.y + 4), (160, 152, 146), 1)
            pix(screen, value, (r.x + 12, r.y + 23), CREAM, 2)
            if bar is None:
                pygame.draw.circle(screen, col, (r.right - 22, r.centery), 12)
                pygame.draw.circle(screen, (150, 112, 40), (r.right - 22, r.centery), 8, 2)
            else:
                pygame.draw.rect(screen, (52, 46, 52), (r.x + 12, r.bottom - 9, r.w - 24, 4), border_radius=3)
                pygame.draw.rect(screen, col, (r.x + 12, r.bottom - 9, (r.w - 24) * max(0, min(100, bar)) / 100, 4), border_radius=3)

    def draw_book_closed(self, mouse):
        r = self.BOOK_RECT.copy()
        hov = r.collidepoint(mouse) and not self.overlay
        if hov:
            r.y -= 5
        pygame.draw.rect(screen, (14, 8, 6), r.move(7, 8), border_radius=6)
        pygame.draw.rect(screen, (214, 198, 160), r.move(4, 3), border_radius=5)
        for i in range(3):
            pygame.draw.line(screen, (150, 130, 96), (r.right + 1, r.y + 12 + i * 3), (r.right + 1, r.bottom - 8), 1)
        pygame.draw.rect(screen, (96, 32, 30), r, border_radius=6)
        pygame.draw.rect(screen, (66, 20, 20), (r.x, r.y, 20, r.h), border_radius=6)
        rnd = random.Random(8)
        for _ in range(380):
            screen.fill(rnd.choice([(108, 40, 36), (82, 26, 26)]), (rnd.randrange(r.x + 22, r.right - 3), rnd.randrange(r.y + 3, r.bottom - 3), 2, 2))
        pygame.draw.rect(screen, GOLD, (r.x + 30, r.y + 12, r.w - 40, r.h - 24), 2)
        pix(screen, "УСТАВ", (r.x + 100, r.y + 42), (232, 200, 120), 3, center=True)
        pix(screen, "БЮРО", (r.x + 100, r.y + 76), (232, 200, 120), 2, center=True)
        art.seal(screen, r.x + 100, r.y + 116, 3, (226, 190, 110), 18)

    def draw_stamp(self, cx, y, col, w):
        """Штемпель в объёме: деревянная ручка, латунное кольцо, колодка с верхней гранью."""
        dark = tuple(v // 2 for v in col)
        light = tuple(min(255, v + 60) for v in col)
        k = w / 160
        # колодка
        base = pygame.Rect(cx - w // 2, y + int(70 * k), w, int(28 * k))
        d = int(12 * k)
        pygame.draw.polygon(screen, light, [(base.x, base.y), (base.x + d, base.y - d), (base.right - d, base.y - d), (base.right, base.y)])
        pygame.draw.rect(screen, col, base)
        pygame.draw.rect(screen, dark, (base.right - base.w // 4, base.y, base.w // 4, base.h))
        pygame.draw.rect(screen, (26, 18, 16), (base.x + 4, base.bottom, base.w - 8, max(4, int(8 * k))))
        pygame.draw.rect(screen, (18, 10, 8), base, 2)
        # латунное кольцо
        for rx, ry, rw, rh in ((-24, 48, 48, 14),):
            ring = pygame.Rect(cx + int(rx * k), y + int(ry * k), int(rw * k), int(rh * k))
            pygame.draw.rect(screen, (190, 150, 70), ring)
            pygame.draw.rect(screen, (244, 214, 130), (ring.x + 2, ring.y, ring.w // 4, ring.h))
            pygame.draw.rect(screen, (110, 80, 36), (ring.right - ring.w // 3, ring.y, ring.w // 3, ring.h))
        # шейка и круглая ручка
        pygame.draw.polygon(screen, (104, 60, 34), [(cx - 10 * k, y + 24 * k), (cx + 10 * k, y + 24 * k), (cx + 17 * k, y + 50 * k), (cx - 17 * k, y + 50 * k)])
        pygame.draw.polygon(screen, (70, 38, 22), [(cx + 2 * k, y + 24 * k), (cx + 10 * k, y + 24 * k), (cx + 17 * k, y + 50 * k), (cx + 5 * k, y + 50 * k)])
        pygame.draw.circle(screen, (60, 32, 18), (cx, y + 20 * k), 23 * k)
        pygame.draw.circle(screen, (128, 76, 42), (cx - 3 * k, y + 17 * k), 18 * k)
        pygame.draw.circle(screen, (176, 116, 66), (cx - 7 * k, y + 13 * k), 9 * k)
        pygame.draw.circle(screen, (240, 200, 140), (cx - 9 * k, y + 11 * k), 4 * k)

    def draw_rail(self, mouse):
        x = int(self.rail_x)
        # стойка с двумя штемпелями у края стола
        stand = pygame.Rect(x - 138, 272, 138, 100)
        lift = 4 if stand.collidepoint(mouse) else 0
        pygame.draw.rect(screen, (20, 12, 8), (stand.x + 8, 346, 128, 22))
        pygame.draw.rect(screen, (128, 88, 52), (stand.x + 2, 338, 132, 12))
        pygame.draw.rect(screen, (84, 54, 32), (stand.x + 2, 350, 132, 14))
        self.draw_stamp(stand.x + 36, 300 - lift, (156, 38, 32), 60)
        self.draw_stamp(stand.x + 100, 300 - lift, (40, 128, 56), 60)
        self.buttons.append((stand, self.toggle_rail))
        if self.rail_x > W - 4:
            return
        bar = pygame.Rect(x, 270, self.RAIL_W, 28)
        pygame.draw.rect(screen, (74, 72, 78), bar)
        pygame.draw.rect(screen, (140, 136, 142), (x, 270, self.RAIL_W, 4))
        pygame.draw.rect(screen, (34, 32, 36), (x, 294, self.RAIL_W, 4))
        for bx in range(x + 14, x + self.RAIL_W - 6, 246):
            pygame.draw.circle(screen, (170, 166, 160), (bx, 284), 6)
            pygame.draw.circle(screen, (60, 56, 56), (bx, 284), 2)
        for key, rect in self.stamp_heads().items():
            col = (40, 128, 56) if key == "ok" else (156, 38, 32)
            drop = 0
            if self.stamp_anim and self.stamp_anim[0] == key:
                a = self.stamp_anim[1]
                drop = int(48 * (a / 0.12 if a < 0.12 else max(0, 1 - (a - 0.2) / 0.2)))
            zone = pygame.Rect(rect.x, 392, rect.w, 78)
            for zx in range(zone.x, zone.right, 14):
                pygame.draw.line(screen, col, (zx, zone.y), (zx + 7, zone.y), 2)
                pygame.draw.line(screen, col, (zx, zone.bottom), (zx + 7, zone.bottom), 2)
            for zy in range(zone.y, zone.bottom, 14):
                pygame.draw.line(screen, col, (zone.x, zy), (zone.x, zy + 7), 2)
                pygame.draw.line(screen, col, (zone.right, zy), (zone.right, zy + 7), 2)
            if drop:
                pygame.draw.rect(screen, (110, 106, 112), (rect.centerx - 8, 290, 16, drop + 8))
            self.draw_stamp(rect.centerx, 262 + drop, col, 160)
            pix(screen, "ОДОБРИТЬ" if key == "ok" else "ОТКАЗАТЬ", (rect.centerx, 262 + drop + 76), CREAM, 2, center=True, shadow=(20, 10, 8))
            self.buttons.append((rect, lambda k=key: self.press(k)))
        pix(screen, "ЗАЯВЛЕНИЕ КЛАСТЬ В РАМКУ ПОД ПЕЧАТЬЮ", (x + self.RAIL_W // 2, 374), CREAM, 1, center=True, shadow=(0, 0, 0))

    def draw_work(self, mouse):
        self.draw_booth()
        screen.blit(self.desk_img, (0, DESK_Y))
        self.draw_book_closed(mouse)
        # инструменты
        self.button(pygame.Rect(1076, 376, 91, 44), "ЛУПА", lambda: self.pick("loupe"), mouse, self.tool == "loupe")
        if self.day >= 1:
            self.button(pygame.Rect(1175, 376, 91, 44), "УФ", lambda: self.pick("uv"), mouse, self.tool == "uv", fill=(70, 50, 104))
        self.button(self.cab_rect(), "КАРТОТЕКА", lambda: self.open("cards"), mouse)
        self.button(pygame.Rect(1076, 530, 190, 44), "ПОЛИЦИЯ", self.call_police, mouse, self.confirm_police > 0, fill=(140, 32, 28))
        ob = self.outbox()
        self.panel(ob, (104, 78, 52))
        pygame.draw.rect(screen, (50, 36, 24), ob.inflate(-18, -40).move(0, 10), border_radius=4)
        pix(screen, "ИСХОДЯЩИЕ", (ob.centerx, ob.y + 8), CREAM, 2, center=True)
        for d in self.docs:
            if d.counter is not None:
                continue
            held = self.drag and self.drag[0] is d
            r = d.rect()
            screen.blit(d.shadow, r.move(14, 16) if held else r.move(4, 5))
            screen.blit(d.img, r)
        screen.blit(self.light, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
        # стена: часы и календарь поверх света
        self.draw_clock(1070, 88, 40)
        cal = pygame.Rect(1122, 30, 152, 126)
        self.draw_calendar(cal, 1)
        self.buttons.append((pygame.Rect(1022, 20, 96, 122), lambda: self.open("time")))
        self.buttons.append((cal, lambda: self.open("time")))
        m = self.minutes()
        pix(screen, f"{m // 60:02d}:{m % 60 // 5 * 5:02d}", (1070, 144), (255, 120, 100) if m >= 17 * 60 else CREAM, 2, center=True, shadow=(0, 0, 0))
        self.draw_hud()
        if self.case and self.leave_t <= 0:
            self.draw_dialog(mouse)
        self.draw_rail(mouse)
        if self.enter_t < 0.25 and self.leave_t <= 0:
            for d in self.docs:
                if d.counter is not None:
                    r = d.rect()
                    lift = -6 if r.collidepoint(mouse) else 0
                    screen.blit(d.thumb, r.move(0, lift))
                    pygame.draw.rect(screen, (255, 226, 150), r.inflate(4, 4).move(0, lift), 1, border_radius=3)
        if self.note_t > 0:
            w = art.F_TEXT.size(self.note)[0] + 30
            self.panel(pygame.Rect(640 - w // 2, H - 36, w, 30))
            self.serif(self.note, (640, H - 31), CREAM, center=True)
        if not self.overlay:
            self.draw_tool(mouse)

    def draw_dialog(self, mouse):
        shown = int(self.reply_t * 60)
        lines = wrap(self.reply, lambda s: art.F_TEXT.size(s)[0], 470)
        box = pygame.Rect(776, 0, 494, max(44, len(lines) * 22 + 14))
        box.bottom = 258
        pygame.draw.rect(screen, (236, 226, 200), box, border_radius=10)
        pygame.draw.rect(screen, (110, 84, 60), box, 2, border_radius=10)
        pygame.draw.polygon(screen, (236, 226, 200), [(box.x + 2, box.bottom - 40), (box.x - 14, box.bottom - 30), (box.x + 2, box.bottom - 20)])
        used = 0
        for i, line in enumerate(lines):
            self.serif(line[:max(0, shown - used)], (box.x + 12, box.y + 8 + i * 22))
            used += len(line) + 1
        pix(screen, self.case["name"], (595, 18), (250, 232, 190), 2, center=True, shadow=(0, 0, 0))
        y = 128
        for i, (q, _) in enumerate(self.case["qa"]):
            if i in self.asked:
                continue
            self.button(pygame.Rect(12, y, 312, 32), "", lambda i=i: self.ask(i), mouse)
            self.serif(q, (168, y + 4), CREAM, center=True)
            y += 38
        self.button(pygame.Rect(328, 204, 84, 50), "ЖУРНАЛ", lambda: self.open("log"), mouse, scale=1, fill=(60, 66, 80))

    def draw_tool(self, mouse):
        mx, my = mouse
        if self.tool == "loupe":
            r = 82
            src = pygame.Rect(0, 0, 68, 68)
            src.center = mouse
            src.clamp_ip(screen.get_rect())
            lens = pygame.transform.scale(screen.subsurface(src).copy(), (r * 2, r * 2)).convert_alpha()
            mask = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
            pygame.draw.circle(mask, (255, 255, 255, 255), (r, r), r)
            lens.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
            screen.blit(lens, (mx - r, my - r))
            pygame.draw.circle(screen, (180, 146, 90), mouse, r, 7)
            pygame.draw.line(screen, (110, 74, 46), (mx + 58, my + 58), (mx + 114, my + 114), 14)
        elif self.tool == "uv":
            r = 88
            area = pygame.Rect(mx - r, my - r, r * 2, r * 2)
            layer = pygame.Surface(area.size, pygame.SRCALPHA)
            for d in self.docs:       # снизу вверх: верхняя бумага закрывает нижнюю
                if d.counter is not None:
                    continue
                where = d.rect().move(-area.x, -area.y)
                tint = d.mask.to_surface(setcolor=(70, 40, 170, 110), unsetcolor=(0, 0, 0, 0))
                clear = d.mask.to_surface(setcolor=(0, 0, 0, 255), unsetcolor=(0, 0, 0, 0))
                layer.blit(clear, where, special_flags=pygame.BLEND_RGBA_SUB)
                layer.blit(tint, where)
                if d.hidden_img:
                    layer.blit(d.hidden_img, where)
            mask = pygame.Surface(area.size, pygame.SRCALPHA)
            pygame.draw.circle(mask, (255, 255, 255, 255), (r, r), r)
            layer.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
            screen.blit(layer, area)
            pygame.draw.circle(screen, (150, 110, 255), mouse, r, 3)

    # --------------------------------------------- окна
    def draw_overlay(self, mouse):
        self.buttons = []
        getattr(self, "ov_" + self.overlay)(mouse)

    def ov_cards(self, mouse):
        self.shade()
        cab = pygame.Rect(240, 80, 800, 560)
        self.panel(cab, (88, 62, 42))
        pix(screen, "КАРТОТЕКА: ПЕРВАЯ БУКВА ФАМИЛИИ", (640, 100), CREAM, 2, center=True, shadow=(30, 18, 10))
        for i, ch in enumerate("АБВГДЕЖЗИКЛМНОПРСТУФХЦЧШЭЮЯ"):
            r = pygame.Rect(268 + (i % 9) * 84, 134 + (i // 9) * 62, 74, 52)
            self.button(r, ch, lambda ch=ch: self.open_drawer(ch), mouse, self.drawer == ch, scale=3)
            pygame.draw.rect(screen, (214, 188, 130), (r.centerx - 14, r.bottom - 9, 28, 4))
        if self.drawer:
            names = [n for n in CARDS if n.startswith(self.drawer)]
            if not names:
                pix(screen, "ПУСТО. ТОЛЬКО ПЫЛЬ.", (640, 380), CREAM, 2, center=True)
            for i, n in enumerate(names):
                self.button(pygame.Rect(390, 336 + i * 54, 500, 46), n, lambda n=n: self.pull_card(n), mouse)
        self.button(pygame.Rect(560, 580, 160, 40), "ЗАКРЫТЬ", self.close, mouse)

    def ov_book(self, mouse):
        self.shade()
        cover = pygame.Rect(190, 90, 900, 530)
        self.panel(cover, (96, 32, 30))
        pages = [p for p in BOOK if p[2] <= self.day]
        for side in range(2):
            r = pygame.Rect(210 + side * 430, 106, 430, 498)
            screen.blit(art.paper(r.w, r.h, (228, 216, 184), 40 + self.page_no + side, wear=0.6), r)
            idx = self.page_no + side
            if idx < len(pages):
                title, lines = pages[idx][:2]
                pix(screen, title, (r.centerx, r.y + 28), (110, 30, 26), 2, center=True)
                for i, line in enumerate(lines):
                    art.typed_text(screen, line, (r.x + 44, r.y + 76 + i * 28), seed=idx * 20 + i)
                if title.startswith("ПЕЧАТИ"):
                    art.seal(screen, r.centerx, r.y + 424, 3, r=44)
                pix(screen, str(idx + 1), (r.centerx, r.bottom - 24), INK, 1, center=True)
        pygame.draw.line(screen, (120, 96, 70), (640, 110), (640, 600), 3)
        self.button(pygame.Rect(230, 636, 170, 42), "НАЗАД", lambda: self.flip(-1), mouse)
        self.button(pygame.Rect(555, 636, 170, 42), "ЗАКРЫТЬ", self.close, mouse)
        self.button(pygame.Rect(880, 636, 170, 42), "ДАЛЬШЕ", lambda: self.flip(1), mouse)

    def ov_log(self, mouse):
        self.shade()
        r = pygame.Rect(290, 60, 700, 590)
        screen.blit(art.paper(r.w, r.h, (230, 220, 192), 77, wear=0.5), r)
        pix(screen, "ЖУРНАЛ РАЗГОВОРОВ ЗА СМЕНУ", (640, 84), INK, 2, center=True)
        rows = []
        for who, said in self.talk:
            if not who:
                rows.append((said, (120, 40, 30)))
                continue
            col = (36, 56, 110) if who == "Вы" else INK
            for line in wrap(("Вы: " if who == "Вы" else "") + said, lambda s: art.F_TEXT.size(s)[0], 630):
                rows.append((line, col))
        visible = 22
        self.scroll = min(self.scroll, max(0, len(rows) - visible))
        end = len(rows) - self.scroll
        for i, (line, col) in enumerate(rows[max(0, end - visible):end]):
            self.serif(line, (325, 122 + i * 22), col)
        self.button(pygame.Rect(560, 662, 160, 40), "ЗАКРЫТЬ", self.close, mouse)

    def ov_time(self, mouse):
        self.shade(200)
        self.draw_clock(390, 370, 170)
        self.draw_calendar(pygame.Rect(660, 190, 460, 360), 3)
        m = self.minutes()
        date = DAYS[self.day]["date"]
        pix(screen, f"{m // 60:02d}:{m % 60:02d}  ДО ЗАКРЫТИЯ {(18 * 60 - m) // 60} Ч {(18 * 60 - m) % 60:02d} МИН", (390, 580), CREAM, 2, center=True)
        pix(screen, f"{date.day} НОЯБРЯ, {WEEKDAYS[date.weekday()]}", (890, 580), CREAM, 2, center=True)
        self.button(pygame.Rect(560, 640, 160, 42), "ЗАКРЫТЬ", self.close, mouse)

    def ov_type(self, mouse):
        self.shade(170)
        screen.blit(art.paper(620, 230, (232, 224, 200), 5), (330, 40))
        pix(screen, "НОВАЯ ЗАПИСЬ В ДЕЛЕ", (640, 62), INK, 2, center=True)
        art.typed_text(screen, self.case["name"], (370, 104))
        art.typed_text(screen, self.case["field"] + ":", (370, 140))
        caret = "_" if int(self.t * 2) % 2 else ""
        screen.blit(art.F_BIG.render(self.typed + caret, True, INK), (370, 164))
        art.typed_text(screen, "Перепишите точно из бумаг заявителя.", (370, 236), (110, 70, 50))
        pygame.draw.rect(screen, (22, 22, 26), (280, 270, 720, 36), border_radius=16)
        pygame.draw.rect(screen, (34, 36, 40), (240, 300, 800, 300), border_radius=24)
        for j, row in enumerate(KB_ROWS):
            x0 = 640 - len(row) * 31
            for i, ch in enumerate(row):
                c = (x0 + i * 62 + 31, 336 + j * 58)
                r = pygame.Rect(c[0] - 26, c[1] - 26, 52, 52)
                pygame.draw.circle(screen, (180, 176, 166), c, 26)
                pygame.draw.circle(screen, (96, 74, 50) if r.collidepoint(mouse) else (24, 22, 22), c, 22)
                pix(screen, ch, (c[0], c[1] - 7), CREAM, 2, center=True)
                self.buttons.append((r, lambda ch=ch: self.type_char(ch)))
        self.button(pygame.Rect(330, 612, 180, 42), "СТЕРЕТЬ", self.erase, mouse)
        self.button(pygame.Rect(550, 612, 180, 42), "К СТОЛУ", self.close, mouse)
        self.button(pygame.Rect(770, 612, 180, 42), "ПОДШИТЬ", self.finish_type, mouse)

    # --------------------------------------------- сюжетные экраны
    def page(self, title, body, label, fn, mouse, tint=(220, 208, 176)):
        self.shade(120)
        screen.blit(art.paper(760, 520, tint, 8, wear=0.7), (260, 90))
        pix(screen, title, (640, 122), INK, 4, center=True)
        y = 180
        for line in wrap(body, lambda s: art.F_TEXT.size(s)[0], 680):
            self.serif(line, (298, y))
            y += 24
        self.button(pygame.Rect(510, 626, 260, 46), label, fn, mouse)
        return y

    def draw(self, mouse):
        self.buttons = []
        self.mouse = mouse
        if self.state == "title":
            self.scene_title(mouse)
        elif self.state == "work":
            self.draw_work(mouse)
            if self.overlay:
                self.draw_overlay(mouse)
        else:
            self.draw_booth()
            screen.blit(self.desk_img, (0, DESK_Y))
            screen.blit(self.light, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
            getattr(self, "scene_" + self.state)(mouse)
        if SETTINGS["filter"]:
            screen.blit(self.filter, (0, 0))
        if self.paused:
            self.buttons = []
            self.shade(235)
            pix(screen, "ПАУЗА", (640, 280), CREAM, 8, center=True)
            self.button(pygame.Rect(500, 390, 280, 48), "ПРОДОЛЖИТЬ", lambda: setattr(self, "paused", False), mouse)
            self.button(pygame.Rect(500, 450, 280, 48), "НАСТРОЙКИ", self.open_settings, mouse)
            self.button(pygame.Rect(500, 510, 280, 48), "В ГЛАВНОЕ МЕНЮ", self.reset, mouse)
        if self.settings_open:
            self.draw_settings(mouse)
        if self.shake > 0 and SETTINGS["shake"]:
            screen.scroll(int(random.uniform(-self.shake, self.shake)), int(random.uniform(-self.shake, self.shake)))

    def open_settings(self):
        self.settings_open = True
        play("paper")

    def scene_title(self, mouse):
        self.menu_bg.draw(screen, self.t, self.dt, SETTINGS["rain"])
        if self.settings_open:
            return
        veil = pygame.Surface((520, H), pygame.SRCALPHA)
        for x in range(0, 520, 4):
            veil.fill((6, 6, 14, int(190 * (1 - (x / 520) ** 2))), (x, 0, 4, H))
        screen.blit(veil, (0, 0))
        pix(screen, "БЮРО", (80, 110), (242, 218, 164), 11, shadow=(80, 22, 16))
        pix(screen, "ПРАВОК", (80, 204), (242, 218, 164), 11, shadow=(80, 22, 16))
        pygame.draw.rect(screen, (170, 44, 34), (84, 302, 300, 5))
        self.serif("Одна печать отделяет «жил»", (84, 322), CREAM)
        self.serif("от «никогда не жил».", (84, 344), CREAM)
        self.button(pygame.Rect(84, 412, 300, 56), "НАЧАТЬ СЛУЖБУ", lambda: setattr(self, "state", "intro"), mouse)
        self.button(pygame.Rect(84, 482, 300, 50), "НАСТРОЙКИ", self.open_settings, mouse)
        self.button(pygame.Rect(84, 546, 300, 50), "ВЫХОД", lambda: pygame.event.post(pygame.event.Event(pygame.QUIT)), mouse)
        pix(screen, "ВЕРСИЯ 0.6", (84, 686), (150, 146, 156), 1)
        self.button(pygame.Rect(1084, 610, 170, 44), "ОБ ИГРЕ", lambda: setattr(self, "about_open", True), mouse)
        self.serif("Автор: jm", (1254 - art.F_TEXT.size("Автор: jm")[0], 668), CREAM)
        if self.about_open:
            self.draw_about(mouse)

    def draw_about(self, mouse):
        self.buttons = []
        self.shade(210)
        screen.blit(art.paper(800, 590, (218, 206, 176), 55, wear=0.5), (240, 40))
        pix(screen, "ОБ ИГРЕ", (640, 68), INK, 4, center=True)
        y = 122
        for text in ABOUT:
            for line in wrap(text, lambda s: art.F_TEXT.size(s)[0], 720):
                self.serif(line, (280, y))
                y += 24
            y += 10
        self.button(pygame.Rect(500, 648, 280, 46), "НАЗАД", lambda: setattr(self, "about_open", False), mouse)

    # --------------------------------------------- вступление и титры
    def next_intro(self):
        play("paper")
        if self.page_intro + 1 < len(INTRO):
            self.page_intro += 1
        else:
            self.state = "brief"

    def scene_intro(self, mouse):
        self.shade(215)
        title, body = INTRO[self.page_intro]
        screen.blit(art.paper(760, 560, (220, 208, 174), 60 + self.page_intro, wear=0.5), (260, 50))
        art.seal(screen, 640, 106, 3, (140, 40, 32), 34)
        pix(screen, title, (640, 158), INK, 4, center=True)
        y = 214
        for line in wrap(body, lambda s: art.F_TEXT.size(s)[0], 680):
            self.serif(line, (298, y))
            y += 24
        last = self.page_intro + 1 == len(INTRO)
        self.button(pygame.Rect(500, 630, 280, 48), "ЯВИТЬСЯ НА СЛУЖБУ" if last else "ДАЛЕЕ", self.next_intro, mouse)
        self.button(pygame.Rect(1090, 660, 170, 40), "ПРОПУСТИТЬ", lambda: setattr(self, "state", "brief"), mouse)

    def start_credits(self):
        self.credits_t = 0.0
        self.state = "credits"

    def scene_credits(self, mouse):
        screen.fill((10, 8, 14))
        y = H - self.credits_t * 45
        for text, kind in CREDITS:
            if -60 < y < H:
                if kind == "title":
                    pix(screen, text, (640, y), (242, 218, 164), 6, center=True)
                elif kind == "head":
                    pix(screen, text, (640, y), (196, 120, 100), 2, center=True)
                elif text:
                    self.serif(text, (640, y), CREAM, center=True)
            y += 66 if kind == "title" else 30 if kind == "head" else 34
        if y < 80:                      # всё уехало вверх — возвращаемся в меню
            self.reset()
            return
        self.button(pygame.Rect(1090, 660, 170, 40), "В МЕНЮ", self.reset, mouse)

    def draw_settings(self, mouse):
        self.buttons = []
        self.shade(200)
        self.panel(pygame.Rect(280, 40, 720, 640), (36, 28, 28))
        pix(screen, "НАСТРОЙКИ", (640, 62), (242, 218, 164), 4, center=True)

        def label(text, y):
            pix(screen, text, (316, y + 11), CREAM, 2)

        def chooser(y, text, value, fn):
            label(text, y)
            self.button(pygame.Rect(640, y, 40, 36), "«", lambda: fn(-1), mouse)
            pix(screen, value, (810, y + 11), (255, 226, 160), 2, center=True)
            self.button(pygame.Rect(940, y, 40, 36), "»", lambda: fn(1), mouse)

        def switch(y, text, key):
            label(text, y)
            self.button(pygame.Rect(720, y, 180, 36), "ВКЛ" if SETTINGS[key] else "ВЫКЛ", lambda: SETTINGS.flip(key), mouse, SETTINGS[key])

        def slider(y, text, key):
            label(text, y)
            self.button(pygame.Rect(640, y, 40, 36), "-", lambda: SETTINGS.volume(key, SETTINGS[key] - 10), mouse)
            for i in range(10):
                cell = pygame.Rect(692 + i * 22, y + 4, 18, 28)
                pygame.draw.rect(screen, (214, 168, 80) if SETTINGS[key] > i * 10 else (70, 58, 54), cell, border_radius=3)
                self.buttons.append((cell, lambda i=i: SETTINGS.volume(key, (i + 1) * 10)))
            self.button(pygame.Rect(916, y, 40, 36), "+", lambda: SETTINGS.volume(key, SETTINGS[key] + 10), mouse)
            pix(screen, str(SETTINGS[key]), (962, y + 14), CREAM, 1)

        pix(screen, "ГРАФИКА", (316, 108), (196, 120, 100), 2)
        size = menu.RESOLUTIONS[SETTINGS["res"]]
        res = "ПО ЭКРАНУ" if SETTINGS["mode"] == 1 else f"{size[0]} Х {size[1]}"
        chooser(130, "РАЗРЕШЕНИЕ", res, lambda s: SETTINGS.cycle("res", s, len(menu.RESOLUTIONS)))
        chooser(172, "РЕЖИМ ЭКРАНА", menu.MODES[SETTINGS["mode"]], lambda s: SETTINGS.cycle("mode", s, len(menu.MODES)))
        chooser(214, "КАДРОВ В СЕК.", str(menu.FPS[SETTINGS["fps"]]), lambda s: SETTINGS.cycle("fps", s, len(menu.FPS)))
        switch(256, "ФИЛЬТР КАДРА", "filter")
        switch(298, "ДОЖДЬ", "rain")
        switch(340, "ТРЯСКА ЭКРАНА", "shake")
        pix(screen, "ЗВУК", (316, 400), (196, 120, 100), 2)
        slider(422, "ОБЩАЯ", "master")
        slider(464, "ЭФФЕКТЫ", "sfx")
        slider(506, "МУЗЫКА", "music")
        self.button(pygame.Rect(500, 608, 280, 48), "НАЗАД", lambda: setattr(self, "settings_open", False), mouse)

    def scene_brief(self, mouse):
        body = DAYS[self.day]["brief"] + "\n\nУстав Бюро лежит книгой в левом нижнем углу. Щёлкните по штемпелям справа, чтобы выдвинуть их. Часы и календарь висят на стене. Пробел — пауза."
        self.page(f"ДЕНЬ {self.day + 1}", body, "К ОКОШКУ", self.start_day, mouse)

    def scene_report(self, mouse):
        self.shade(120)
        screen.blit(art.paper(900, 580, (218, 208, 180), 12, wear=0.6), (190, 40))
        pix(screen, "ИТОГИ СМЕНЫ", (640, 66), INK, 4, center=True)
        y = 116
        for line, pay, good in self.log:
            for i, part in enumerate(wrap(line, lambda s: art.F_TEXT.size(s)[0], 780)):
                self.serif(part, (225, y), INK if good else (150, 30, 24))
                if i == 0:
                    self.serif(f"{pay:+d}", (1020, y))
                y += 21
            y += 6
        for part in wrap(DAYS[self.day]["home"], lambda s: art.F_TEXT.size(s)[0], 820):
            self.serif(part, (225, y + 6), (90, 60, 40))
            y += 21
        pix(screen, f"МАРКИ: {self.money}   АРЕНДА: 10   МИША: {self.misha}%", (640, 460), INK, 2, center=True)
        for i, (k, label, cost) in enumerate((("med", "ЛЕКАРСТВО", 15), ("coal", "УГОЛЬ", 8))):
            self.button(pygame.Rect(340 + i * 320, 492, 280, 46), f"{label} - {cost}", lambda k=k, cost=cost: self.toggle(k, cost), mouse, self.buy[k])
        self.button(pygame.Rect(500, 556, 280, 46), "ЗАКОНЧИТЬ ДЕНЬ", self.end_evening, mouse)

    def scene_scene(self, mouse):
        self.shade(190)
        title, body = DAYS[self.day]["scene"]
        last = self.day + 1 >= len(DAYS)
        end = self.page(title, body, "ПОВЕСТКА" if last else "СЛЕДУЮЩИЙ ДЕНЬ", self.next_day, mouse, (210, 196, 166))
        if self.day == 0:
            art.signature(screen, 770, min(end + 20, 570), 777, w=160)
            pygame.draw.rect(screen, (150, 36, 30), (264, 90, 14, 520))

    def scene_fail(self, mouse):
        self.shade(210)
        self.page(self.fail[0], self.fail[1], "В МЕНЮ", self.reset, mouse, (196, 186, 170))
    def scene_choice(self, mouse):
        self.shade(200)
        screen.blit(art.paper(760, 640, (214, 202, 172), 21, wear=0.6), (260, 40))
        pix(screen, "ПЯТНИЦА", (640, 70), INK, 4, center=True)
        self.serif("До Инспекции один вечер. Что вы сделаете?", (640, 120), INK, center=True)
        y = 164
        for key, label, hint, allowed in endings.CHOICES:
            r = pygame.Rect(390, y, 500, 46)
            if allowed(self):
                self.button(r, label, lambda k=key: self.finish_story(k), mouse)
            else:
                self.panel(r, (150, 140, 120), (110, 100, 84))
                pix(screen, label, (r.centerx, r.y + 4), (96, 86, 72), 2, center=True)
                self.serif(hint, (r.centerx, r.y + 20), (80, 60, 46), center=True)
            y += 70

    def scene_ending(self, mouse):
        self.shade(220)
        title, body = endings.TEXTS[self.ending]
        screen.blit(art.paper(900, 640, (214, 202, 172), 33, wear=0.5), (190, 20))
        pix(screen, "КОНЦОВКА", (640, 46), (120, 34, 28), 2, center=True)
        pix(screen, title, (640, 74), INK, 4, center=True)
        y = 124
        for text, col in ((body, INK), (endings.epilogue(self, self.ending), (96, 54, 36))):
            for line in wrap(text, lambda s: art.F_TEXT.size(s)[0], 820):
                self.serif(line, (230, y), col)
                y += 24
            y += 20
        pix(screen, f"МАРКИ: {self.money}   ОШИБКИ: {self.mistakes}   МИША: {self.misha}%", (640, 612), INK, 2, center=True)
        self.button(pygame.Rect(500, 668, 280, 44), "ТИТРЫ", self.start_credits, mouse)


# ------------------------------------------------------------------ запуск
def selftest(shot_dir):
    g = Game()

    def frames(n=1, mouse=(0, 0)):
        for _ in range(n):
            g.update(1 / 30)
            g.draw(mouse)

    def shot(name, mouse=(0, 0)):
        g.draw(mouse)
        if shot_dir:
            big = pygame._pg.transform.scale(screen.s, (1920, 1080))
            pygame._pg.image.save(big, os.path.join(shot_dir, name + ".png"))

    frames(20)
    shot("title")
    g.about_open = True
    shot("about")
    g.about_open = False
    g.state = "intro"
    for i in range(len(INTRO)):
        frames()
        shot("intro%d" % i)
        g.next_intro()
    assert g.state == "brief"
    g.state = "title"
    g.open_settings()
    shot("settings")
    for i in range(3):
        SETTINGS.cycle("mode", 1, 3)
        SETTINGS.present(screen)
    SETTINGS.cycle("res", 3, len(menu.RESOLUTIONS))
    SETTINGS.present(screen)
    assert SETTINGS.to_game(SETTINGS.view.center) in ((640, 360), (639, 359))
    g.settings_open = False
    assert screen.s.get_size() == (640, 360)
    for day in range(len(DAYS)):
        g.state = "brief"
        frames()
        g.start_day()
        while g.state == "work":
            frames(60)
            if g.overlay == "mail":
                shot("mail%d" % day)
                g.answer_mail(g.mail["choices"][1])
            c = g.case
            if day == 0 and c["id"] == "lunin":
                shot("handover")
                for name in ("book", "log", "time", "cards"):
                    g.open(name)
                    frames(2)
                    g.close()
            for n, d in enumerate(g.docs):
                if d.kind == "pass" and d.surf is d.cover:
                    d.toggle_open()
                if d.counter is not None:
                    d.counter = None
                    d.x, d.y = [(420, 450), (730, 470), (590, 580)][n % 3]
            g.pull_card(c["card"])
            if c["id"] in ("timka", "stal", "vera"):
                shot("case_" + c["id"])
            if c["correct"] == "police":
                g.call_police()
                g.call_police()
            else:
                app = next(d for d in g.docs if d.kind == "app")
                key = "ok" if c["correct"] in ("ok", "moral") else "no"
                g.toggle_rail()
                frames(30)
                app.x, app.y = g.stamp_heads()[key].centerx, 440
                g.docs.remove(app)
                g.docs.append(app)
                if c["id"] == "lunin":
                    shot("rail")
                g.press(key)
                frames(20)
                assert app.stamp == key, (c["id"], app.stamp)
                if key == "ok" and c["type"]:
                    g.open("type")
                    g.typed = ""
                    for ch in c["type"]:
                        g.type_char(ch.lower())
                    g.finish_type()
                else:
                    g.submit("")
            frames(40)
        assert g.state == "report", (day, g.state)
        shot("report%d" % day)
        g.money = max(g.money, 40)
        g.loyalty = max(g.loyalty, 40)
        g.buy = {"med": True, "coal": True}
        g.end_evening()
        frames()
        assert g.state == "scene", g.state
        shot("scene%d" % day)
        g.next_day()
    assert g.state == "choice"
    shot("choice")
    g.flags |= {"vera_helped", "agata_helped"}
    g.trust, g.loyalty, g.money = 90, 70, 90
    for key, _, _, allowed in endings.CHOICES:
        assert allowed(g), key
    for key in endings.TEXTS:
        g.finish_story(key)
        frames()
        shot("ending_" + key)
    g.start_credits()
    frames(330)
    shot("credits")
    for _ in range(900):
        if g.state != "credits":
            break
        frames()
    assert g.state == "title"
    g.mistakes = 0
    assert g.mistakes == 0, g.log
    # нехватка времени завершает смену
    g.day = 0
    g.start_day()
    g.elapsed = SHIFT_SECONDS - 0.01
    frames(3)
    assert g.state == "report" and "Не успели" in g.log[-1][0], g.log
    print("selftest ok: money", g.money, "misha", g.misha)


def main():
    if "--selftest" in sys.argv:
        i = sys.argv.index("--selftest")
        selftest(sys.argv[i + 1] if len(sys.argv) > i + 1 else None)
        return
    g = Game()
    running = True
    while running:
        dt = min(clock.tick(menu.FPS[SETTINGS["fps"]]) / 1000.0, 0.05)
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                running = False
            elif ev.type == pygame.KEYDOWN:
                g.keydown(ev)
            elif ev.type == pygame.MOUSEBUTTONDOWN:
                g.mouse = SETTINGS.to_game(ev.pos)
                g.mousedown(g.mouse, ev.button)
            elif ev.type == pygame.MOUSEBUTTONUP and ev.button == 1:
                g.mouseup(SETTINGS.to_game(ev.pos))
            elif ev.type == pygame.MOUSEWHEEL:
                g.wheel(ev.y)
        mouse = SETTINGS.to_game(pygame.mouse.get_pos())
        g.mouse = mouse
        g.update(dt)
        g.draw(mouse)
        SETTINGS.present(screen)
    pygame.quit()


if __name__ == "__main__":
    main()
