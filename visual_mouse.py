"""
╔══════════════════════════════════════════════════════════════════╗
║              Visual Mouse  —  управление жестами руки           ║
║         Бесконтактное управление мышью через веб-камеру         ║
╠══════════════════════════════════════════════════════════════════╣
║  Установка:                                                      ║
║    pip install mediapipe opencv-python pynput numpy Pillow       ║
╠══════════════════════════════════════════════════════════════════╣
║  ЖЕСТЫ (каждый можно включить/выключить в настройках):          ║
║   Открытая рука, указательный вверх  → курсор                   ║
║   Щипок: большой + указательный      → ЛКМ клик                 ║
║   Щипок: большой + мизинец           → ЛКМ удержание (drag)     ║
║   Щипок: средний + большой           → ПКМ клик                 ║
║   Щипок: безымянный + большой        → двойной клик ЛКМ         ║
║   Кулак (все пальцы согнуты)         → колесо мыши вниз         ║
║   Ладонь открытая (все пальцы вверх) → колесо мыши вверх        ║
╠══════════════════════════════════════════════════════════════════╣
║  РЕЖИМЫ ОТОБРАЖЕНИЯ (клавиша V — переключение):                 ║
║   1. Камера — обычный вид с камеры                              ║
║   2. Скелет — только скелет руки на тёмном фоне                 ║
║   3. Силуэт — человек закрашен одним цветом                     ║
║   4. Фон-цвет — фоновый цвет на выбор                           ║
╠══════════════════════════════════════════════════════════════════╣
║  КЛАВИШИ:                                                        ║
║   S — панель настроек     V — режим отображения                  ║
║   B — сменить фон/цвет                                           ║
║   ESC / Q — выход                                                ║
╚══════════════════════════════════════════════════════════════════╝
"""

import cv2
import mediapipe as mp
import numpy as np
import threading
import time
import platform
import os
import urllib.request
from collections import deque
from PIL import Image, ImageDraw, ImageFont

SYSTEM = platform.system()

# ══════════════════════════════════════════════════════════════════
# ШРИФТЫ
# ══════════════════════════════════════════════════════════════════
def _find_font(size=14):
    candidates = []
    if SYSTEM == "Windows":
        candidates = [r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\calibri.ttf",
                      r"C:\Windows\Fonts\tahoma.ttf", r"C:\Windows\Fonts\segoeui.ttf"]
    elif SYSTEM == "Darwin":
        candidates = ["/Library/Fonts/Arial.ttf",
                      "/System/Library/Fonts/Supplemental/Arial.ttf"]
    else:
        candidates = ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                      "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"]
    for p in candidates:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    local = os.path.join(os.path.dirname(os.path.abspath(__file__)), "DejaVuSans.ttf")
    if not os.path.exists(local):
        print("Загружаю шрифт DejaVuSans.ttf (~750KB)...")
        urllib.request.urlretrieve(
            "https://github.com/dejavu-fonts/dejavu-fonts/raw/master/ttf/DejaVuSans.ttf", local)
    return ImageFont.truetype(local, size)

FONT_XS = _find_font(11)
FONT_SM = _find_font(13)
FONT_MD = _find_font(15)
FONT_LG = _find_font(20)
FONT_XL = _find_font(26)

def put_ru(frame, items):
    """Рисует кириллический текст через Pillow поверх кадра OpenCV."""
    img  = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    draw = ImageDraw.Draw(img)
    for item in items:
        text, pos, bgr, font = item[0], item[1], item[2], item[3]
        shadow = item[4] if len(item) > 4 else None
        if shadow:
            draw.text((pos[0]+1, pos[1]+1), text, font=font or FONT_MD,
                      fill=(0, 0, 0))
        draw.text(pos, text, font=font or FONT_MD, fill=(bgr[2], bgr[1], bgr[0]))
    np.copyto(frame, cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR))


# ══════════════════════════════════════════════════════════════════
# УПРАВЛЕНИЕ МЫШЬЮ (Windows / macOS / Linux)
# ══════════════════════════════════════════════════════════════════
if SYSTEM == "Windows":
    import ctypes
    _u32 = ctypes.windll.user32

    def _get_screen_size():
        return _u32.GetSystemMetrics(0), _u32.GetSystemMetrics(1)

    def move_mouse(x, y):
        _u32.SetCursorPos(int(x), int(y))

    def click_mouse(button="left"):
        if button == "left":
            _u32.mouse_event(0x0002, 0, 0, 0, 0)
            _u32.mouse_event(0x0004, 0, 0, 0, 0)
        elif button == "right":
            _u32.mouse_event(0x0008, 0, 0, 0, 0)
            _u32.mouse_event(0x0010, 0, 0, 0, 0)

    def double_click_mouse():
        _u32.mouse_event(0x0002, 0, 0, 0, 0)
        _u32.mouse_event(0x0004, 0, 0, 0, 0)
        time.sleep(0.05)
        _u32.mouse_event(0x0002, 0, 0, 0, 0)
        _u32.mouse_event(0x0004, 0, 0, 0, 0)

    def scroll_mouse(direction):
        # direction: +1 вверх, -1 вниз
        _u32.mouse_event(0x0800, 0, 0, int(direction * 120), 0)

    def press_mouse(button="left"):
        if button == "left":
            _u32.mouse_event(0x0002, 0, 0, 0, 0)
        elif button == "right":
            _u32.mouse_event(0x0008, 0, 0, 0, 0)

    def release_mouse(button="left"):
        if button == "left":
            _u32.mouse_event(0x0004, 0, 0, 0, 0)
        elif button == "right":
            _u32.mouse_event(0x0010, 0, 0, 0, 0)

else:
    from pynput.mouse import Button, Controller as MouseController
    _mouse = MouseController()

    def _get_screen_size():
        import subprocess
        try:
            out = subprocess.check_output(["xrandr"]).decode()
            for line in out.splitlines():
                if "* " in line:
                    p = line.split()[0].split("x")
                    return int(p[0]), int(p[1])
        except Exception:
            pass
        return 1920, 1080

    def move_mouse(x, y):      _mouse.position = (int(x), int(y))
    def click_mouse(button="left"):
        b = Button.left if button == "left" else Button.right
        _mouse.click(b)
    def double_click_mouse():  _mouse.click(Button.left, 2)
    def scroll_mouse(direction): _mouse.scroll(0, direction)
    def press_mouse(button="left"):
        _mouse.press(Button.left if button == "left" else Button.right)
    def release_mouse(button="left"):
        _mouse.release(Button.left if button == "left" else Button.right)


# ══════════════════════════════════════════════════════════════════
# АДАПТИВНЫЙ ФИЛЬТР КАЛМАНА 2D
# ══════════════════════════════════════════════════════════════════
class AdaptiveKalman2D:
    def __init__(self):
        self.kf = cv2.KalmanFilter(4, 2)
        self.kf.measurementMatrix = np.array([[1,0,0,0],[0,1,0,0]], np.float32)
        self.kf.transitionMatrix  = np.array([[1,0,1,0],[0,1,0,1],
                                              [0,0,1,0],[0,0,0,1]], np.float32)
        self.kf.processNoiseCov   = np.eye(4, dtype=np.float32) * 1e-3
        self.initialized = False

    def update(self, x, y, speed_px):
        mn = float(np.clip(speed_px * 0.5, 0.5, 80.0))
        self.kf.measurementNoiseCov = np.eye(2, dtype=np.float32) * mn
        m = np.array([[x],[y]], dtype=np.float32)
        if not self.initialized:
            self.kf.statePre = np.array([[x],[y],[0],[0]], dtype=np.float32)
            self.initialized = True
        self.kf.correct(m)
        p = self.kf.predict()
        return float(p[0]), float(p[1])

    def reset(self):
        self.initialized = False


# ══════════════════════════════════════════════════════════════════
# ГИСТЕРЕЗИСНЫЙ БУФЕР
# ══════════════════════════════════════════════════════════════════
class HysteresisGate:
    """
    need_on  кадров True  подряд → True
    need_off кадров False подряд → False
    Устраняет дребезг без задержки.
    """
    def __init__(self, maxlen=10, need_on=5, need_off=4):
        self.buf      = deque(maxlen=maxlen)
        self.need_on  = need_on
        self.need_off = need_off
        self.state    = False

    def update(self, raw: bool) -> bool:
        self.buf.append(raw)
        recent = list(self.buf)
        if not self.state:
            if len(recent) >= self.need_on and sum(recent[-self.need_on:]) >= self.need_on:
                self.state = True
        else:
            if len(recent) >= self.need_off and sum(recent[-self.need_off:]) == 0:
                self.state = False
        return self.state

    def reset(self):
        self.buf.clear()
        self.state = False


# ══════════════════════════════════════════════════════════════════
# ЦВЕТА  (все в BGR)
# ══════════════════════════════════════════════════════════════════
C_BG0       = (12,  12,  20)      # самый тёмный фон
C_BG        = (20,  20,  34)      # фон панели
C_CARD      = (30,  30,  50)      # карточки внутри панели
C_BORDER    = (110, 180, 255)     # ярко-голубая рамка
C_BORDER2   = (70,  230, 140)     # зелёная рамка
C_TEXT      = (240, 240, 250)     # белый текст
C_DIM       = (110, 115, 140)     # приглушённый
C_ACCENT    = (110, 185, 255)     # синий акцент
C_ACCENT2   = (60,  230, 160)     # cyan-зелёный
C_GREEN     = (55,  225, 105)     # зелёный
C_RED       = (70,  70,  230)     # красный BGR
C_ORANGE    = (40,  165, 255)     # оранжевый
C_PURPLE    = (210, 85,  210)     # фиолетовый
C_YELLOW    = (40,  230, 230)     # жёлтый


# ── Вспомогательные примитивы ─────────────────────────────────────
def _clamp_pt(x, y, frame):
    h, w = frame.shape[:2]
    return int(np.clip(x, 0, w-1)), int(np.clip(y, 0, h-1))

def rrect(frame, x1, y1, x2, y2, color, r=8, t=-1):
    """Скруглённый прямоугольник."""
    x1,y1,x2,y2 = int(x1),int(y1),int(x2),int(y2)
    r = min(r, (x2-x1)//2, (y2-y1)//2)
    if r < 1: r = 1
    if t == -1:
        cv2.rectangle(frame, (x1+r,y1), (x2-r,y2), color, -1)
        cv2.rectangle(frame, (x1,y1+r), (x2,y2-r), color, -1)
        for cx,cy in [(x1+r,y1+r),(x2-r,y1+r),(x1+r,y2-r),(x2-r,y2-r)]:
            cv2.circle(frame, (cx,cy), r, color, -1)
    else:
        cv2.rectangle(frame,(x1+r,y1),(x2-r,y1),color,t)
        cv2.rectangle(frame,(x1+r,y2),(x2-r,y2),color,t)
        cv2.rectangle(frame,(x1,y1+r),(x1,y2-r),color,t)
        cv2.rectangle(frame,(x2,y1+r),(x2,y2-r),color,t)
        for cx,cy,a1,a2 in [(x1+r,y1+r,180,270),(x2-r,y1+r,270,360),
                             (x1+r,y2-r,90,180),(x2-r,y2-r,0,90)]:
            cv2.ellipse(frame,(cx,cy),(r,r),0,a1,a2,color,t)

def glass(frame, x1, y1, x2, y2, color, alpha=0.93, border=C_BORDER, br=10):
    """Непрозрачная «стеклянная» панель с рамкой."""
    x1,y1,x2,y2 = int(x1),int(y1),int(x2),int(y2)
    ov = frame.copy()
    rrect(ov, x1,y1,x2,y2, color, r=br)
    cv2.addWeighted(ov, alpha, frame, 1-alpha, 0, frame)
    if border:
        rrect(frame, x1,y1,x2,y2, border, r=br, t=1)

def glow_line(frame, p1, p2, color, thickness=2, glow_r=1):
    """Линия с мягким свечением."""
    gc = tuple(max(0, c-60) for c in color)
    cv2.line(frame, p1, p2, gc, thickness + glow_r*2)
    cv2.line(frame, p1, p2, color, thickness)

def glow_circle(frame, center, r, color, thickness=-1):
    """Круг с ореолом."""
    gc = tuple(max(0, c-80) for c in color)
    cv2.circle(frame, center, r+3, gc, 2)
    cv2.circle(frame, center, r, color, thickness)

def slider(frame, xl, yc, tw, val, vmin, vmax, color=C_ACCENT, active=False):
    """Ползунок с анимацией активности."""
    xl,yc,tw = int(xl),int(yc),int(tw)
    track_col = (50, 55, 80) if not active else (70, 75, 110)
    rrect(frame, xl, yc-5, xl+tw, yc+5, track_col, r=5)
    t  = (val - vmin) / max(vmax - vmin, 1e-6)
    fx = int(xl + t * tw)
    if fx > xl:
        rrect(frame, xl, yc-5, fx, yc+5, color, r=5)
    # Ореол ручки
    cv2.circle(frame, (fx, yc), 11, tuple(max(0,c-100) for c in color), -1)
    cv2.circle(frame, (fx, yc), 9,  (230, 235, 250), -1)
    cv2.circle(frame, (fx, yc), 9,  color, 2)
    cv2.circle(frame, (fx, yc), 4,  color, -1)

def badge(frame, x, y, w, h, text, fg, bg, font, ru_list, border=None, r=6):
    """Цветной бейдж — рисует фон, добавляет текст в ru_list."""
    rrect(frame, x, y, x+w, y+h, bg, r=r)
    if border:
        rrect(frame, x, y, x+w, y+h, border, r=r, t=1)
    ru_list.append((text, (x+5, y+4), fg, font, True))

def checkbox(frame, x, y, enabled):
    """Переключатель вкл/выкл."""
    col = C_GREEN if enabled else (55, 55, 80)
    rrect(frame, x, y, x+24, y+24, col, r=5)
    rrect(frame, x, y, x+24, y+24, C_BORDER if enabled else (80,80,110), r=5, t=1)
    if enabled:
        cv2.line(frame, (x+4, y+12), (x+10, y+18), (255,255,255), 2)
        cv2.line(frame, (x+10,y+18), (x+20, y+6),  (255,255,255), 2)
    else:
        cv2.line(frame, (x+7, y+7), (x+17, y+17), (100,100,130), 2)
        cv2.line(frame, (x+17,y+7), (x+7,  y+17), (100,100,130), 2)


def draw_rounded_rect(frame, x1, y1, x2, y2, color, radius=8, thickness=-1):
    rrect(frame, x1, y1, x2, y2, color, r=radius, t=thickness)

def draw_pill_bg(frame, x1, y1, x2, y2, color, alpha=0.88):
    glass(frame, x1, y1, x2, y2, color, alpha=alpha, border=None)


def draw_slider(frame, xl, yc, tw, val, vmin, vmax, color=C_ACCENT):
    slider(frame, xl, yc, tw, val, vmin, vmax, color)


# ══════════════════════════════════════════════════════════════════
# ПАНЕЛЬ НАСТРОЕК — Visual Mouse Edition
# ══════════════════════════════════════════════════════════════════
class SettingsPanel:
    TABS = ["Движение", "Жесты", "Вид"]

    def __init__(self, cam_w, cam_h):
        self.visible    = False
        self.cam_w      = cam_w
        self.cam_h      = cam_h
        self.active_tab = 0

        self.sliders = {
            "sensitivity":    [1.5,  0.5,  3.0,  "Чувствительность курсора",   0],
            "dead_zone":      [6.0,  0.0,  30.0, "Мёртвая зона (пкс)",         0],
            "smoothing":      [0.28, 0.05, 0.95, "Сглаживание (0=быстро)",     0],
            "zone_margin":    [0.12, 0.02, 0.35, "Отступ рабочей зоны",        0],
            "pinch_ratio":    [0.32, 0.10, 0.60, "Порог щипка",                1],
            "click_cooldown": [0.38, 0.15, 1.00, "Задержка клика (с)",         1],
            "freeze_time":    [0.22, 0.10, 0.60, "Заморозка после клика (с)",  1],
            "scroll_sens":    [3.0,  1.0,  10.0, "Чувствит. колеса прокрутки", 1],
        }
        self.toggles = {
            "g_cursor": [True,  "Перемещение курсора"],
            "g_lclick": [True,  "ЛКМ клик  (бол. + указат.)"],
            "g_drag":   [True,  "ЛКМ удержание  (бол. + мизинец)"],
            "g_rclick": [True,  "ПКМ клик  (бол. + средний)"],
            "g_dclick": [True,  "Двойной клик  (бол. + безымянный)"],
            "g_scroll": [True,  "Прокрутка  (кулак / открытая ладонь)"],
        }
        self.view_mode  = 0
        self.VIEW_NAMES = ["Камера", "Скелет", "Силуэт", "Цвет фона"]

        self.bg_colors = [
            (12,12,20),(0,0,0),(10,10,10),
            (35,8,0),(0,35,8),(25,0,45),
            (0,50,70),(45,25,0),
        ]
        self.bg_color_idx = 0

        self.silhouette_colors = [
            (210,85,210),(60,180,255),(55,225,105),
            (40,165,255),(85,85,225),(230,230,230),
        ]
        self.silhouette_idx = 0

        # Геометрия
        self.px    = 8
        self.py    = 52          # верх содержимого
        self.pw    = 390
        self.row_h = 50
        self._drag_key = None    # ключ перетаскиваемого ползунка

    def get(self, k):      return self.sliders[k][0]
    def enabled(self, k):  return self.toggles[k][0]
    def toggle(self):      self.visible = not self.visible
    def next_view(self):   self.view_mode = (self.view_mode+1) % len(self.VIEW_NAMES)
    def next_bg(self):
        if self.view_mode == 3:
            self.bg_color_idx   = (self.bg_color_idx+1)   % len(self.bg_colors)
        else:
            self.silhouette_idx = (self.silhouette_idx+1) % len(self.silhouette_colors)

    # ── hit-test helpers ────────────────────────────────────────
    def _tab_hit(self, mx, my):
        tw = self.pw // len(self.TABS)
        ty1, ty2 = self.py - 4, self.py + 22
        for i in range(len(self.TABS)):
            tx1 = self.px + i * tw
            if tx1 <= mx <= tx1 + tw - 2 and ty1 <= my <= ty2:
                return i
        return -1

    def _slider_keys(self, tab):
        return [k for k,v in self.sliders.items() if v[4] == tab]

    def _slider_yc(self, i):
        return self.py + 54 + i * self.row_h

    def _toggle_hit(self, mx, my, keys_sl):
        y_off = self.py + 54 + len(keys_sl) * self.row_h + 18
        for i, key in enumerate(self.toggles):
            ty = y_off + i * 34
            if self.px+8 <= mx <= self.px+32 and ty <= my <= ty+24:
                return key
        return None

    # ── on_mouse ────────────────────────────────────────────────
    def on_mouse(self, event, mx, my):
        # Кнопка-тоглер (верхний левый угол)
        if event == cv2.EVENT_LBUTTONDOWN:
            if self.px <= mx <= self.px+165 and 5 <= my <= 34:
                self.visible = not self.visible
                self._drag_key = None
                return

        if not self.visible:
            return

        # Вкладки
        if event == cv2.EVENT_LBUTTONDOWN:
            ti = self._tab_hit(mx, my)
            if ti >= 0:
                self.active_tab = ti
                self._drag_key = None
                return

        xl = self.px + 10
        tw = self.pw - 20

        if self.active_tab in (0, 1):
            keys_sl = self._slider_keys(self.active_tab)
            for i, key in enumerate(keys_sl):
                yc = self._slider_yc(i)
                if event == cv2.EVENT_LBUTTONDOWN and abs(my-yc) < 16 and xl <= mx <= xl+tw:
                    self._drag_key = key
                if event == cv2.EVENT_LBUTTONUP:
                    self._drag_key = None
                if event in (cv2.EVENT_MOUSEMOVE, cv2.EVENT_LBUTTONDOWN) and self._drag_key == key:
                    s = self.sliders[key]
                    t = float(np.clip((mx - xl) / tw, 0, 1))
                    s[0] = round(s[1] + t * (s[2] - s[1]), 3)
            # Чекбоксы жестов (только вкладка 1)
            if self.active_tab == 1 and event == cv2.EVENT_LBUTTONDOWN:
                hit = self._toggle_hit(mx, my, keys_sl)
                if hit:
                    self.toggles[hit][0] = not self.toggles[hit][0]

        elif self.active_tab == 2 and event == cv2.EVENT_LBUTTONDOWN:
            # Кнопки режима
            for i in range(len(self.VIEW_NAMES)):
                bx = self.px + 10 + i * 92
                by = self.py + 44
                if bx <= mx <= bx+88 and by <= my <= by+34:
                    self.view_mode = i
                    return
            # Палитра фона
            pal_y = self.py + 118
            for i in range(len(self.bg_colors)):
                cx = self.px + 22 + i * 44
                if (mx-cx)**2 + (my-pal_y)**2 <= 16**2:
                    self.bg_color_idx = i
                    return
            # Палитра силуэта
            sil_y = self.py + 200
            for i in range(len(self.silhouette_colors)):
                cx = self.px + 22 + i * 54
                if (mx-cx)**2 + (my-sil_y)**2 <= 16**2:
                    self.silhouette_idx = i
                    return

        if event == cv2.EVENT_LBUTTONUP:
            self._drag_key = None

    # ── draw ────────────────────────────────────────────────────
    def draw(self, frame):
        ru = []

        # ── Кнопка открытия/закрытия ────────────────────────────
        btn_bg  = C_ACCENT if self.visible else C_CARD
        btn_brd = C_ACCENT if self.visible else C_BORDER
        rrect(frame, self.px, 5, self.px+165, 34, btn_bg,  r=7)
        rrect(frame, self.px, 5, self.px+165, 34, btn_brd, r=7, t=1)
        # Светлая полоска сверху кнопки (блик)
        rrect(frame, self.px+2, 5, self.px+163, 14, (180,210,255) if self.visible else (60,65,90), r=6)
        ru.append(("⚙  Настройки  [S]", (self.px+10, 9), C_TEXT, FONT_SM, True))

        if not self.visible:
            put_ru(frame, ru)
            return

        # ── Высота панели ────────────────────────────────────────
        n_sl0  = len(self._slider_keys(0))
        n_sl1  = len(self._slider_keys(1))
        n_tog  = len(self.toggles)
        heights = {
            0: 54 + n_sl0 * self.row_h + 14,
            1: 54 + n_sl1 * self.row_h + 18 + n_tog * 34 + 14,
            2: 248,
        }
        ph = heights[self.active_tab]

        # ── Основной фон панели — полностью непрозрачный ─────────
        panel_x1 = self.px - 2
        panel_y1 = 40
        panel_x2 = self.px + self.pw
        panel_y2 = self.py + ph

        # Тень (чуть смещённая копия фона)
        shadow = frame.copy()
        rrect(shadow, panel_x1+4, panel_y1+4, panel_x2+4, panel_y2+4, (5,5,10), r=12)
        cv2.addWeighted(shadow, 0.5, frame, 0.5, 0, frame)

        # Основной фон — непрозрачно
        ov = frame.copy()
        rrect(ov, panel_x1, panel_y1, panel_x2, panel_y2, C_BG, r=12)
        cv2.addWeighted(ov, 0.98, frame, 0.02, 0, frame)

        # Блик сверху панели
        rrect(frame, panel_x1+2, panel_y1+2, panel_x2-2, panel_y1+18, (38,38,65), r=10)

        # Рамка
        rrect(frame, panel_x1, panel_y1, panel_x2, panel_y2, C_BORDER, r=12, t=1)
        # Акцентная линия слева
        cv2.line(frame, (panel_x1+1, panel_y1+12), (panel_x1+1, panel_y2-12),
                 C_ACCENT, 2)

        # ── Логотип «Visual Mouse» в заголовке панели ────────────
        ru.append(("Visual Mouse", (self.px+10, panel_y1+5), C_ACCENT, FONT_MD, True))
        ru.append(("— настройки", (self.px+10+96, panel_y1+8), C_DIM, FONT_XS, False))
        ru.append(("S — закрыть", (self.px+self.pw-82, panel_y1+8), C_DIM, FONT_XS, False))

        # ── Вкладки ──────────────────────────────────────────────
        tw_tab = self.pw // len(self.TABS)
        for i, name in enumerate(self.TABS):
            tx1 = self.px + i * tw_tab
            tx2 = tx1 + tw_tab - 2
            ty1 = self.py - 4
            ty2 = self.py + 22
            active = (i == self.active_tab)
            if active:
                rrect(frame, tx1, ty1, tx2, ty2, C_ACCENT, r=5)
                # Нижняя линия-индикатор активной вкладки
                cv2.line(frame, (tx1+4, ty2), (tx2-4, ty2), C_ACCENT2, 2)
            else:
                rrect(frame, tx1, ty1, tx2, ty2, C_CARD, r=5)
                rrect(frame, tx1, ty1, tx2, ty2, (60,65,95), r=5, t=1)
            tc = (10,10,20) if active else C_DIM
            ru.append((name, (tx1+8, ty1+4), tc, FONT_SM, active))

        xl = self.px + 10
        sw = self.pw - 20   # ширина ползунка

        # ══ ВКЛАДКА 0: ДВИЖЕНИЕ ════════════════════════════════
        if self.active_tab == 0:
            keys = self._slider_keys(0)
            for i, key in enumerate(keys):
                s   = self.sliders[key]
                val, vmin, vmax, label = s[0], s[1], s[2], s[3]
                yc  = self._slider_yc(i)
                act = (self._drag_key == key)
                col = C_ACCENT2 if act else C_ACCENT
                # Карточка под каждый ползунок
                rrect(frame, xl-4, yc-24, xl+sw+4, yc+12, C_CARD, r=6)
                ru.append((f"{label}", (xl, yc-22), C_DIM, FONT_XS, False))
                ru.append((f"{val:.2f}", (xl+sw-28, yc-22), col, FONT_XS, False))
                slider(frame, xl, yc, sw, val, vmin, vmax, color=col, active=act)

        # ══ ВКЛАДКА 1: ЖЕСТЫ ═══════════════════════════════════
        elif self.active_tab == 1:
            keys_sl = self._slider_keys(1)
            for i, key in enumerate(keys_sl):
                s   = self.sliders[key]
                val, vmin, vmax, label = s[0], s[1], s[2], s[3]
                yc  = self._slider_yc(i)
                act = (self._drag_key == key)
                col = C_ACCENT2 if act else C_ACCENT
                rrect(frame, xl-4, yc-24, xl+sw+4, yc+12, C_CARD, r=6)
                ru.append((f"{label}", (xl, yc-22), C_DIM, FONT_XS, False))
                ru.append((f"{val:.2f}", (xl+sw-28, yc-22), col, FONT_XS, False))
                slider(frame, xl, yc, sw, val, vmin, vmax, color=col, active=act)

            # Разделитель
            y_off = self.py + 54 + len(keys_sl) * self.row_h + 10
            cv2.line(frame, (xl, y_off), (xl+sw, y_off), (50,55,80), 1)
            ru.append(("Включить / выключить жесты:", (xl, y_off+4), C_DIM, FONT_XS, False))

            for i, (key, val_list) in enumerate(self.toggles.items()):
                enabled, label = val_list
                ty = y_off + 20 + i * 34
                # Подсветка строки если включено
                if enabled:
                    rrect(frame, xl-4, ty-2, xl+sw+4, ty+26, (28,38,28), r=5)
                checkbox(frame, xl, ty, enabled)
                tc = C_TEXT if enabled else C_DIM
                ru.append((label, (xl+30, ty+4), tc, FONT_SM, False))

        # ══ ВКЛАДКА 2: ВИД ═════════════════════════════════════
        elif self.active_tab == 2:
            ru.append(("Режим отображения:", (xl, self.py+34), C_DIM, FONT_XS, False))
            for i, name in enumerate(self.VIEW_NAMES):
                bx  = xl + i * 92
                by  = self.py + 44
                act = (i == self.view_mode)
                if act:
                    rrect(frame, bx, by, bx+88, by+34, C_ACCENT, r=7)
                    rrect(frame, bx, by, bx+88, by+34, C_ACCENT2, r=7, t=1)
                else:
                    rrect(frame, bx, by, bx+88, by+34, C_CARD, r=7)
                    rrect(frame, bx, by, bx+88, by+34, (65,70,100), r=7, t=1)
                tc = (10,10,20) if act else C_DIM
                ru.append((name, (bx+8, by+9), tc, FONT_SM, act))

            # Палитра фона
            ru.append(("Цвет фона:", (xl, self.py+94), C_DIM, FONT_XS, False))
            pal_y = self.py + 118
            for i, col in enumerate(self.bg_colors):
                cx = xl + i * 44 + 12
                cv2.circle(frame, (cx, pal_y), 16, col, -1)
                sel = (i == self.bg_color_idx)
                cv2.circle(frame, (cx, pal_y), 16, C_ACCENT if sel else (60,65,95), 2)
                if sel:
                    cv2.circle(frame, (cx, pal_y), 6, (255,255,255), -1)

            # Палитра силуэта
            ru.append(("Цвет силуэта:", (xl, self.py+148), C_DIM, FONT_XS, False))
            sil_y = self.py + 176
            for i, col in enumerate(self.silhouette_colors):
                cx = xl + i * 54 + 14
                cv2.circle(frame, (cx, sil_y), 16, col, -1)
                sel = (i == self.silhouette_idx)
                cv2.circle(frame, (cx, sil_y), 16, C_ACCENT2 if sel else (60,65,95), 2)
                if sel:
                    cv2.circle(frame, (cx, sil_y), 6, (255,255,255), -1)

            ru.append(("V — сменить режим      B — сменить цвет",
                       (xl, self.py+210), C_DIM, FONT_XS, False))

        put_ru(frame, ru)


# ══════════════════════════════════════════════════════════════════
# ГЛАВНЫЙ КЛАСС
# ══════════════════════════════════════════════════════════════════
class GestureMouse:
    def __init__(self):
        self.screen_w, self.screen_h = _get_screen_size()
        self.cam_w, self.cam_h = 640, 480

        # Камера
        self.cap = cv2.VideoCapture(0, cv2.CAP_DSHOW if SYSTEM == "Windows" else cv2.CAP_ANY)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH,  self.cam_w)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.cam_h)
        self.cap.set(cv2.CAP_PROP_FPS, 60)
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

        # MediaPipe Hands
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            model_complexity=1,
            min_detection_confidence=0.65,
            min_tracking_confidence=0.70,
        )

        # MediaPipe Pose (для силуэта)
        self.mp_pose    = mp.solutions.pose
        self.pose       = self.mp_pose.Pose(
            static_image_mode=False,
            model_complexity=0,
            enable_segmentation=True,      # нужна маска силуэта
            min_detection_confidence=0.5,
        )

        self.kalman = AdaptiveKalman2D()
        self.panel  = SettingsPanel(self.cam_w, self.cam_h)

        # Состояние курсора
        self.smooth_x = float(self.screen_w // 2)
        self.smooth_y = float(self.screen_h // 2)
        self.frozen          = False
        self.freeze_until    = 0.0

        # Состояние кнопок мыши
        self.lclick_active   = False
        self.lhold_active    = False
        self.rclick_active   = False
        self.dclick_active   = False
        self.last_click_time = 0.0

        # Состояние прокрутки
        self.scroll_active   = False
        self.last_scroll_t   = 0.0

        # Гистерезисные ворота для каждого жеста
        self._click_gate  = HysteresisGate(maxlen=10, need_on=5, need_off=4)
        self._drag_gate   = HysteresisGate(maxlen=10, need_on=6, need_off=4)
        self._rclick_gate = HysteresisGate(maxlen=10, need_on=5, need_off=4)
        self._dclick_gate = HysteresisGate(maxlen=10, need_on=5, need_off=4)
        self._fist_gate   = HysteresisGate(maxlen=10, need_on=7, need_off=5)  # кулак вниз
        self._open_gate   = HysteresisGate(maxlen=10, need_on=7, need_off=5)  # ладонь вверх

        # FPS
        self.fps_buf = deque(maxlen=30)
        self.prev_t  = time.time()

        # Двухпоточный захват
        self.frame_lock   = threading.Lock()
        self.latest_frame = None
        self.running      = True
        threading.Thread(target=self._capture_loop, daemon=True).start()

        # Последний результат Pose (обновляется каждые 2 кадра чтобы не грузить CPU)
        self._seg_mask    = None
        self._pose_frame  = 0

    # ── Захват кадров ───────────────────────────────────────────
    def _capture_loop(self):
        while self.running:
            ret, frame = self.cap.read()
            if ret:
                with self.frame_lock:
                    self.latest_frame = frame

    def _get_frame(self):
        with self.frame_lock:
            return self.latest_frame.copy() if self.latest_frame is not None else None

    # ── Геометрия ────────────────────────────────────────────────
    @staticmethod
    def _dist(a, b):
        return np.hypot(a.x - b.x, a.y - b.y)

    def _palm_size(self, lm):
        return max(self._dist(lm[0], lm[9]), 0.01)

    def _pinch_ratio(self, a_idx, b_idx, lm):
        return self._dist(lm[a_idx], lm[b_idx]) / self._palm_size(lm)

    def _finger_up(self, lm, tip, pip):
        """Возвращает True если палец вытянут (tip выше pip по Y)."""
        return lm[tip].y < lm[pip].y

    def _is_fist(self, lm):
        """Кулак — все 4 пальца согнуты."""
        fingers = [(8,6),(12,10),(16,14),(20,18)]
        return all(lm[tip].y > lm[pip].y for tip,pip in fingers)

    def _is_open_hand(self, lm):
        """Открытая ладонь — все 4 пальца вытянуты."""
        fingers = [(8,6),(12,10),(16,14),(20,18)]
        return all(lm[tip].y < lm[pip].y for tip,pip in fingers)

    # ── Маппинг координат ────────────────────────────────────────
    def _map(self, nx, ny):
        m  = self.panel.get("zone_margin")
        nx = float(np.clip((nx - m) / (1 - 2*m), 0, 1))
        ny = float(np.clip((ny - m) / (1 - 2*m), 0, 1))
        s  = self.panel.get("sensitivity")
        cx = self.screen_w / 2; cy = self.screen_h / 2
        sx = float(np.clip(cx + (nx*self.screen_w - cx)*s, 0, self.screen_w-1))
        sy = float(np.clip(cy + (ny*self.screen_h - cy)*s, 0, self.screen_h-1))
        return sx, sy

    # ── Действия мыши ───────────────────────────────────────────
    def _do_click(self, now, button="left"):
        click_mouse(button)
        self.last_click_time = now
        if button == "left":
            self.freeze_until = now + self.panel.get("freeze_time")
            self.frozen       = True
            self.kalman.reset()

    def _do_double_click(self, now):
        double_click_mouse()
        self.last_click_time = now
        self.freeze_until = now + self.panel.get("freeze_time") * 1.5
        self.frozen       = True
        self.kalman.reset()

    def _release_hold(self):
        if self.lhold_active:
            release_mouse("left")
            self.lhold_active = False

    # ── Применение режима отображения ───────────────────────────
    def _apply_view(self, frame, rgb_for_pose):
        vm = self.panel.view_mode

        if vm == 0:
            # Обычная камера — ничего не меняем
            return frame

        elif vm == 1:
            # Режим «Скелет» — тёмный фон
            bg = self.panel.bg_colors[self.panel.bg_color_idx]
            out = np.full_like(frame, bg, dtype=np.uint8)
            return out

        elif vm == 2:
            # Режим «Силуэт» — закрашиваем человека
            self._pose_frame += 1
            if self._pose_frame % 2 == 0:
                pose_result = self.pose.process(rgb_for_pose)
                if pose_result.segmentation_mask is not None:
                    self._seg_mask = pose_result.segmentation_mask
            if self._seg_mask is not None:
                mask = (self._seg_mask > 0.5).astype(np.uint8)
                bg = self.panel.bg_colors[self.panel.bg_color_idx]
                sil_col = self.panel.silhouette_colors[self.panel.silhouette_idx]
                out = np.full_like(frame, bg, dtype=np.uint8)
                # Силуэт одним цветом
                out[mask == 1] = sil_col
                return out
            else:
                return frame

        elif vm == 3:
            # Режим «Цвет фона» — весь фон залит цветом
            bg = self.panel.bg_colors[self.panel.bg_color_idx]
            return np.full_like(frame, bg, dtype=np.uint8)

        return frame

    # ── Отрисовка HUD ───────────────────────────────────────────
    def _draw_hud(self, frame, lm, dragging, clicking, rclicking, dclicking,
                  fist_scroll, open_scroll, ru_texts):
        p = self.panel
        thresh = p.get("pinch_ratio")

        if lm is None:
            return

        idx_tip = lm[8]
        thumb   = lm[4]
        pinky   = lm[20]
        middle  = lm[12]
        ring    = lm[16]

        tip_px   = (int((1-idx_tip.x)*self.cam_w), int(idx_tip.y*self.cam_h))
        thumb_px = (int((1-thumb.x)*self.cam_w),   int(thumb.y*self.cam_h))
        pinky_px = (int((1-pinky.x)*self.cam_w),   int(pinky.y*self.cam_h))
        mid_px   = (int((1-middle.x)*self.cam_w),   int(middle.y*self.cam_h))
        ring_px  = (int((1-ring.x)*self.cam_w),     int(ring.y*self.cam_h))

        # ── Индикаторы жестов — с ореолом ───────────────────────
        if dragging and p.enabled("g_drag"):
            glow_circle(frame, thumb_px, 16, C_GREEN)
            glow_circle(frame, pinky_px, 16, C_GREEN)
            glow_line(frame, thumb_px, pinky_px, C_GREEN, thickness=3, glow_r=2)
            cv2.circle(frame, tip_px, 10, C_GREEN, 2)
            ru_texts.append(("ЛКМ ЗАЖАТА", (pinky_px[0]+18, pinky_px[1]-14),
                              C_GREEN, FONT_MD, True))

        elif rclicking and p.enabled("g_rclick"):
            glow_circle(frame, thumb_px, 16, C_ORANGE)
            glow_circle(frame, mid_px,   16, C_ORANGE)
            glow_line(frame, thumb_px, mid_px, C_ORANGE, thickness=3, glow_r=2)
            ru_texts.append(("ПКМ КЛИК", (mid_px[0]+18, mid_px[1]-14),
                              C_ORANGE, FONT_MD, True))

        elif dclicking and p.enabled("g_dclick"):
            glow_circle(frame, thumb_px, 16, C_PURPLE)
            glow_circle(frame, ring_px,  16, C_PURPLE)
            glow_line(frame, thumb_px, ring_px, C_PURPLE, thickness=3, glow_r=2)
            ru_texts.append(("2× КЛИК", (ring_px[0]+18, ring_px[1]-14),
                              C_PURPLE, FONT_MD, True))

        elif clicking and p.enabled("g_lclick"):
            glow_circle(frame, thumb_px, 16, C_ACCENT)
            glow_circle(frame, tip_px,   16, C_ACCENT)
            glow_line(frame, thumb_px, tip_px, C_ACCENT, thickness=3, glow_r=2)
            ru_texts.append(("ЛКМ КЛИК", (tip_px[0]+18, tip_px[1]-14),
                              C_ACCENT, FONT_MD, True))

        elif fist_scroll and p.enabled("g_scroll"):
            ru_texts.append(("▼  ПРОКРУТКА ВНИЗ", (tip_px[0]-70, tip_px[1]-42),
                              C_YELLOW, FONT_MD, True))

        elif open_scroll and p.enabled("g_scroll"):
            ru_texts.append(("▲  ПРОКРУТКА ВВЕРХ", (tip_px[0]-70, tip_px[1]-42),
                              C_YELLOW, FONT_MD, True))

        else:
            # Нейтраль — пульсирующий курсор (два кольца)
            glow_circle(frame, tip_px, 13, C_GREEN)
            cv2.circle(frame, tip_px, 19, tuple(c//3 for c in C_GREEN), 1)

        # ── Полоска заморозки ────────────────────────────────────
        if self.frozen:
            remain  = max(0.0, self.freeze_until - time.time())
            ratio_f = remain / max(p.get("freeze_time"), 0.001)
            bx = self.cam_w - 120
            draw_rounded_rect(frame, bx, 6, bx+105, 28, C_BG, radius=4)
            w_fill = int(ratio_f * 101)
            if w_fill > 0:
                draw_rounded_rect(frame, bx+2, 8, bx+2+w_fill, 26, C_ACCENT, radius=3)
            ru_texts.append(("ЗАМОРОЗКА", (bx+5, 8), C_TEXT, FONT_XS, False))

        # ── Полоски щипка (мини-отладка) ────────────────────────
        r_lc = self._pinch_ratio(4, 8,  lm)
        r_dr = self._pinch_ratio(4, 20, lm)
        r_rc = self._pinch_ratio(4, 12, lm)
        r_dc = self._pinch_ratio(4, 16, lm)
        bar_w = 74
        labels_bars = [
            ("ЛКМ", r_lc, C_ACCENT,  p.enabled("g_lclick")),
            ("Drag", r_dr, C_GREEN,   p.enabled("g_drag")),
            ("ПКМ",  r_rc, C_ORANGE,  p.enabled("g_rclick")),
            ("2×",   r_dc, C_PURPLE,  p.enabled("g_dclick")),
        ]
        bx_base = self.cam_w - 92
        by_base = self.cam_h - 28 - len(labels_bars) * 20

        # Непрозрачный фон блока полосок
        glass(frame, bx_base-46, by_base-8,
              bx_base+bar_w+8, by_base+len(labels_bars)*20+8,
              C_BG, alpha=0.94, border=(50,55,80), br=7)

        for row_i, (lbl, r, col, en) in enumerate(labels_bars):
            by2  = by_base + row_i * 20
            fill = int(float(np.clip(r / (thresh*2), 0, 1)) * bar_w)
            rrect(frame, bx_base, by2, bx_base+bar_w, by2+12, (38,40,62), r=4)
            if en:
                bar_col = col if r < thresh else (60,62,85)
                if fill > 0:
                    rrect(frame, bx_base, by2, bx_base+fill, by2+12, bar_col, r=4)
            # Метка порога
            tx = bar_w // 2
            cv2.line(frame, (bx_base+tx, by2-2), (bx_base+tx, by2+14), C_YELLOW, 1)
            tc = C_DIM if not en else C_TEXT
            ru_texts.append((lbl, (bx_base-42, by2), tc, FONT_XS, False))

    # ── Главный цикл ────────────────────────────────────────────
    def run(self):
        WIN = "Visual Mouse"
        cv2.namedWindow(WIN, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(WIN, self.cam_w, self.cam_h)
        cv2.setMouseCallback(WIN, lambda e,x,y,f,p: self.panel.on_mouse(e,x,y))

        print("╔════════════════════════════════════════╗")
        print("║         Visual Mouse  —  запущен       ║")
        print(f"║  Экран: {self.screen_w}x{self.screen_h}".ljust(41)+"║")
        print("║  S=настройки  V=вид  B=цвет  ESC=выход ║")
        print("╚════════════════════════════════════════╝")

        try:
            while self.running:
                frame = self._get_frame()
                if frame is None:
                    time.sleep(0.005)
                    continue

                frame = cv2.flip(frame, 1)
                rgb   = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                rgb.flags.writeable = False

                # ── MediaPipe Hands ──────────────────────────────
                result = self.hands.process(rgb)

                now = time.time()
                if self.frozen and now >= self.freeze_until:
                    self.frozen = False

                # ── Применяем режим отображения ─────────────────
                display = self._apply_view(frame, rgb)

                ru_texts = []
                lm_obj   = None

                dragging   = False
                clicking   = False
                rclicking  = False
                dclicking  = False
                fist_sc    = False
                open_sc    = False

                if result.multi_hand_landmarks:
                    lm_list = result.multi_hand_landmarks[0].landmark
                    lm_obj  = lm_list

                    p = self.panel
                    thresh   = p.get("pinch_ratio")
                    cooldown = p.get("click_cooldown")

                    # ── Перемещение курсора ──────────────────────
                    if p.enabled("g_cursor"):
                        raw_x, raw_y = self._map(lm_list[8].x, lm_list[8].y)
                        if not self.frozen:
                            speed  = np.hypot(raw_x - self.smooth_x, raw_y - self.smooth_y)
                            kx, ky = self.kalman.update(raw_x, raw_y, speed)
                            dead   = p.get("dead_zone")
                            dx, dy = kx - self.smooth_x, ky - self.smooth_y
                            dist_d = np.hypot(dx, dy)
                            if dist_d > dead:
                                factor   = (dist_d - dead) / dist_d
                                target_x = self.smooth_x + dx * factor
                                target_y = self.smooth_y + dy * factor
                            else:
                                target_x, target_y = self.smooth_x, self.smooth_y
                            base_a = 1.0 - p.get("smoothing")
                            boost  = float(np.clip(speed / 80.0, 0, 1)) * 0.4
                            alpha  = float(np.clip(base_a + boost, 0.05, 1.0))
                            self.smooth_x += alpha * (target_x - self.smooth_x)
                            self.smooth_y += alpha * (target_y - self.smooth_y)
                            move_mouse(self.smooth_x, self.smooth_y)

                    # ── Жест: drag (бол.+мизин.) ─────────────────
                    if p.enabled("g_drag"):
                        dragging = self._drag_gate.update(
                            self._pinch_ratio(4,20,lm_list) < thresh)
                    else:
                        self._drag_gate.reset()

                    # ── Жест: ЛКМ клик (бол.+указат.) ───────────
                    if p.enabled("g_lclick"):
                        clicking = self._click_gate.update(
                            self._pinch_ratio(4,8,lm_list) < thresh)
                    else:
                        self._click_gate.reset()

                    # ── Жест: ПКМ клик (бол.+средн.) ────────────
                    if p.enabled("g_rclick"):
                        rclicking = self._rclick_gate.update(
                            self._pinch_ratio(4,12,lm_list) < thresh)
                    else:
                        self._rclick_gate.reset()

                    # ── Жест: двойной клик (бол.+безым.) ─────────
                    if p.enabled("g_dclick"):
                        dclicking = self._dclick_gate.update(
                            self._pinch_ratio(4,16,lm_list) < thresh)
                    else:
                        self._dclick_gate.reset()

                    # ── Жест: кулак → прокрутка вниз ─────────────
                    if p.enabled("g_scroll"):
                        fist_sc = self._fist_gate.update(self._is_fist(lm_list))
                        open_sc = self._open_gate.update(self._is_open_hand(lm_list))
                    else:
                        self._fist_gate.reset()
                        self._open_gate.reset()

                    # ── Применение команд мыши ───────────────────
                    # Приоритет: drag > rclick > dclick > lclick > scroll

                    if dragging:
                        if not self.lhold_active:
                            self.lclick_active = False
                            press_mouse("left")
                            self.lhold_active    = True
                            self.last_click_time = now
                    else:
                        if self.lhold_active:
                            release_mouse("left")
                            self.lhold_active = False

                    if not self.lhold_active:
                        if rclicking:
                            if not self.rclick_active and (now - self.last_click_time) > cooldown:
                                self._do_click(now, "right")
                                self.rclick_active = True
                        else:
                            self.rclick_active = False

                        if dclicking:
                            if not self.dclick_active and (now - self.last_click_time) > cooldown:
                                self._do_double_click(now)
                                self.dclick_active = True
                        else:
                            self.dclick_active = False

                        if clicking and not rclicking and not dclicking:
                            if not self.lclick_active and (now - self.last_click_time) > cooldown:
                                self._do_click(now, "left")
                                self.lclick_active = True
                        else:
                            self.lclick_active = False

                    # Прокрутка
                    scroll_int = 0.12 / max(p.get("scroll_sens") * 0.03, 0.01)
                    if fist_sc and not self.lhold_active:
                        if now - self.last_scroll_t > scroll_int:
                            scroll_mouse(-1)
                            self.last_scroll_t = now
                    if open_sc and not self.lhold_active:
                        if now - self.last_scroll_t > scroll_int:
                            scroll_mouse(1)
                            self.last_scroll_t = now

                    # ── Скелет на display ────────────────────────
                    mp.solutions.drawing_utils.draw_landmarks(
                        display,
                        result.multi_hand_landmarks[0],
                        self.mp_hands.HAND_CONNECTIONS,
                        mp.solutions.drawing_utils.DrawingSpec(
                            color=(0,200,100), thickness=2, circle_radius=3),
                        mp.solutions.drawing_utils.DrawingSpec(
                            color=(200,120,0), thickness=2),
                    )

                    # ── HUD поверх display ───────────────────────
                    self._draw_hud(display, lm_list,
                                   dragging, clicking, rclicking, dclicking,
                                   fist_sc, open_sc, ru_texts)

                else:
                    # Рука потеряна
                    self._release_hold()
                    for gate in (self._click_gate, self._drag_gate,
                                 self._rclick_gate, self._dclick_gate,
                                 self._fist_gate, self._open_gate):
                        gate.reset()

                # ── Рабочая зона ────────────────────────────────
                m = self.panel.get("zone_margin")
                zx1 = int(m*self.cam_w);  zy1 = int(m*self.cam_h)
                zx2 = int((1-m)*self.cam_w); zy2 = int((1-m)*self.cam_h)
                draw_rounded_rect(display, zx1, zy1, zx2, zy2,
                                  C_BORDER, radius=6, thickness=1)

                # ── FPS ─────────────────────────────────────────
                t_now = time.time()
                dt    = t_now - self.prev_t
                if dt > 0:
                    self.fps_buf.append(1.0 / dt)
                self.prev_t = t_now
                fps_val = np.mean(self.fps_buf) if self.fps_buf else 0

                # ── Статус-бар снизу — непрозрачный ─────────────
                bar_h = 24
                glass(display, 0, self.cam_h-bar_h, self.cam_w, self.cam_h,
                      C_BG0, alpha=0.96, border=None)
                # Тонкая линия-разделитель
                cv2.line(display, (0, self.cam_h-bar_h),
                         (self.cam_w, self.cam_h-bar_h), (40,45,70), 1)
                vm_name = self.panel.VIEW_NAMES[self.panel.view_mode]
                status = (f"Visual Mouse  |  Вид: {vm_name}  |  "
                          f"S=настройки   V=вид   B=цвет   ESC=выход")
                ru_texts.append((status, (10, self.cam_h-bar_h+4), C_DIM, FONT_XS, False))

                # ── Логотип «VM» верхний центр ───────────────────
                logo_x = self.cam_w // 2 - 46
                glass(display, logo_x, 5, logo_x+92, 32,
                      C_BG0, alpha=0.90, border=(50,55,80), br=7)
                ru_texts.append(("Visual Mouse", (logo_x+6, 9), C_ACCENT, FONT_SM, True))

                # ── Бейджи активных жестов (правый верх) ─────────
                active_gestures = []
                if dragging:  active_gestures.append(("DRAG",   C_GREEN))
                if clicking:  active_gestures.append(("ЛКМ",   C_ACCENT))
                if rclicking: active_gestures.append(("ПКМ",   C_ORANGE))
                if dclicking: active_gestures.append(("2×КЛК", C_PURPLE))
                if fist_sc:   active_gestures.append(("▼СКРОЛ",C_YELLOW))
                if open_sc:   active_gestures.append(("▲СКРОЛ",C_YELLOW))

                gx = self.cam_w - 6
                for gtxt, gcol in reversed(active_gestures):
                    gw = len(gtxt) * 8 + 16
                    gx -= gw
                    glass(display, gx, 5, gx+gw, 32, C_BG0,
                          alpha=0.92, border=gcol, br=6)
                    ru_texts.append((gtxt, (gx+6, 9), gcol, FONT_SM, True))
                    gx -= 4

                # ── FPS-бейдж (правее кнопки настроек) ──────────
                fps_col = C_GREEN if fps_val >= 45 else (C_YELLOW if fps_val >= 25 else C_RED)
                fx1 = self.panel.px + 172
                glass(display, fx1, 5, fx1+62, 32, C_BG0,
                      alpha=0.92, border=fps_col, br=6)
                ru_texts.append((f"FPS {fps_val:.0f}", (fx1+7, 9), fps_col, FONT_SM, False))

                # ── Панель настроек ──────────────────────────────
                self.panel.draw(display)

                # ── Вывод кириллицы ──────────────────────────────
                if ru_texts:
                    put_ru(display, ru_texts)

                cv2.imshow(WIN, display)

                # ── Клавиши ─────────────────────────────────────
                while True:
                    key = cv2.waitKey(1) & 0xFF
                    if key == 255:
                        break
                    if key in (27, ord('q'), ord('Q')):
                        self.running = False
                        break
                    if key in (ord('s'), ord('S')):
                        self.panel.toggle()
                    if key in (ord('v'), ord('V')):
                        self.panel.next_view()
                    if key in (ord('b'), ord('B')):
                        self.panel.next_bg()

                if not self.running:
                    break

        finally:
            self._release_hold()
            self.running = False
            self.cap.release()
            self.hands.close()
            self.pose.close()
            cv2.destroyAllWindows()
            print("Visual Mouse завершён.")


if __name__ == "__main__":
    GestureMouse().run()
