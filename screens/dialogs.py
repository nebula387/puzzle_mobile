"""
Confirmation dialogs shown before the last puzzle in a pack.

WarningDialog   — text message + "Отмена" / "Согласен"
NumberDialog    — text message + number input + "Отмена" / "Согласен"
                  Returns the below/above reward branch for the entered integer.
"""
import pygame
from utils.navigation import is_back_event

_BG        = (22, 24, 38)
_BORDER    = (78, 85, 132)
_OVERLAY   = (0, 0, 0, 190)
_WHITE     = (235, 235, 235)
_GREY      = (148, 153, 174)
_GREEN_TXT = (80, 215, 105)
_RED_TXT   = (215, 72, 72)
_GOLD      = (255, 208, 48)
_BTN_CANCEL  = (55, 58, 90)
_BTN_OK      = (45, 135, 75)
_INPUT_BG    = (38, 42, 62)
_INPUT_BORDER = (88, 95, 145)


def _hl(color, amount=35):
    return tuple(min(255, c + amount) for c in color)


class _Base:
    def __init__(self, message: str = ''):
        self._fl  = pygame.font.SysFont('arial', 30, bold=True)
        self._fm  = pygame.font.SysFont('arial', 25)
        self._fs  = pygame.font.SysFont('arial', 20)
        self._msg = message or 'Подтвердите запуск последнего пазла.'

    def _overlay(self, surf):
        ov = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
        ov.fill(_OVERLAY)
        surf.blit(ov, (0, 0))

    def _box(self, surf, w, h):
        ww, wh = surf.get_size()
        bx, by = (ww - w) // 2, (wh - h) // 2
        pygame.draw.rect(surf, _BG,     (bx, by, w, h), border_radius=14)
        pygame.draw.rect(surf, _BORDER, (bx, by, w, h), 2, border_radius=14)
        return bx, by

    def _btn(self, surf, rect, text, color, font, pos):
        c = _hl(color) if rect.collidepoint(pos) else color
        pygame.draw.rect(surf, c, rect, border_radius=8)
        t = font.render(text, True, _WHITE)
        surf.blit(t, t.get_rect(center=rect.center))

    def _msg_lines(self, w: int) -> list[str]:
        """Wrap self._msg to fit width w (approx 9px per char at size 17)."""
        char_w = 12
        max_ch = max(1, (w - 20) // char_w)
        words  = self._msg.split()
        lines, cur = [], ''
        for word in words:
            test = (cur + ' ' + word).strip()
            if len(test) <= max_ch:
                cur = test
            else:
                if cur:
                    lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        return lines or [self._msg]


# ---------------------------------------------------------------------------
# Warning dialog — message + Отмена / Согласен
# ---------------------------------------------------------------------------

class WarningDialog(_Base):
    W, H = 340, 220

    def __init__(self, message: str = ''):
        super().__init__(message)
        self._r_cancel: pygame.Rect | None = None
        self._r_ok:     pygame.Rect | None = None

    def update(self, events, win_size) -> str | None:
        for ev in events:
            if is_back_event(ev):
                return 'cancel'
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                if self._r_cancel and self._r_cancel.collidepoint(ev.pos):
                    return 'cancel'
                if self._r_ok and self._r_ok.collidepoint(ev.pos):
                    return 'proceed'
            elif ev.type == pygame.FINGERUP:
                ww, wh = win_size
                px = (int(ev.x * ww), int(ev.y * wh))
                if self._r_cancel and self._r_cancel.collidepoint(px):
                    return 'cancel'
                if self._r_ok and self._r_ok.collidepoint(px):
                    return 'proceed'
        return None

    def draw(self, surf):
        self._overlay(surf)
        w, h = self.W, self.H
        bx, by = self._box(surf, w, h)
        mx, my = pygame.mouse.get_pos()

        lines = self._msg_lines(w)
        self.H = 180 + len(lines) * 32
        h = self.H
        bx, by = self._box(surf, w, h)

        for i, line in enumerate(lines):
            t = self._fm.render(line, True, _WHITE)
            surf.blit(t, t.get_rect(centerx=bx + w // 2, top=by + 18 + i * 32))

        bw, bh = 118, 42
        gap = 18
        total_w = bw * 2 + gap
        lx  = bx + (w - total_w) // 2
        by2 = by + h - bh - 14

        self._r_cancel = pygame.Rect(lx,             by2, bw, bh)
        self._r_ok     = pygame.Rect(lx + bw + gap,  by2, bw, bh)
        self._btn(surf, self._r_cancel, 'Отмена',  _BTN_CANCEL, self._fm, (mx, my))
        self._btn(surf, self._r_ok,     'Согласен', _BTN_OK,    self._fm, (mx, my))


# ---------------------------------------------------------------------------
# Number dialog — message + single integer input + Отмена / Согласен
# Selects a reward branch based on the configured threshold.
# ---------------------------------------------------------------------------

class NumberDialog(_Base):
    W, H = 360, 290

    def __init__(self, message: str = '', threshold: int = 10):
        super().__init__(message)
        self._threshold = threshold
        self._text   = ''
        self._error  = ''
        self._r_cancel:  pygame.Rect | None = None
        self._r_ok:      pygame.Rect | None = None
        self._r_input:   pygame.Rect | None = None
        pygame.key.start_text_input()

    def _parse(self) -> int | None:
        try:
            return int(self._text.strip())
        except ValueError:
            return None

    def update(self, events, win_size) -> str | None:
        for ev in events:
            if is_back_event(ev):
                pygame.key.stop_text_input()
                return 'cancel'
            if ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_BACKSPACE:
                    self._text  = self._text[:-1]
                    self._error = ''
                elif ev.unicode.lstrip('-').isdigit() or (ev.unicode == '-' and not self._text):
                    self._text += ev.unicode
                    self._error = ''

            elif ev.type in (pygame.MOUSEBUTTONDOWN, pygame.FINGERUP):
                if ev.type == pygame.FINGERUP:
                    ww, wh = win_size
                    pos = (int(ev.x * ww), int(ev.y * wh))
                else:
                    if ev.button != 1:
                        continue
                    pos = ev.pos

                if self._r_cancel and self._r_cancel.collidepoint(pos):
                    pygame.key.stop_text_input()
                    return 'cancel'
                if self._r_ok and self._r_ok.collidepoint(pos):
                    n = self._parse()
                    if n is not None:
                        pygame.key.stop_text_input()
                        return 'below' if n <= self._threshold else 'above'
                    else:
                        self._error = 'Введите целое число'
        return None

    def draw(self, surf):
        self._overlay(surf)
        w, h = self.W, self.H

        lines = self._msg_lines(w)
        h = 130 + len(lines) * 32 + 120
        bx, by = self._box(surf, w, h)
        mx, my = pygame.mouse.get_pos()

        for i, line in enumerate(lines):
            t = self._fm.render(line, True, _WHITE)
            surf.blit(t, t.get_rect(centerx=bx + w // 2, top=by + 18 + i * 32))

        # Input field
        ix  = bx + 20
        iy  = by + 28 + len(lines) * 32
        iw, ih = w - 40, 46
        self._r_input = pygame.Rect(ix, iy, iw, ih)
        pygame.draw.rect(surf, _INPUT_BG,     self._r_input, border_radius=8)
        pygame.draw.rect(surf, _INPUT_BORDER, self._r_input, 2, border_radius=8)

        cursor = '|' if (pygame.time.get_ticks() // 500) % 2 == 0 else ' '
        t = self._fm.render(self._text + cursor, True, _WHITE)
        surf.blit(t, (ix + 10, iy + (ih - t.get_height()) // 2))

        # Live status
        n = self._parse()
        if n is None and not self._text:
            stxt, scol = 'Введите число', _GREY
        elif n is None:
            stxt, scol = 'Не число', _RED_TXT
        else:
            stxt, scol = 'Число принято', _GREEN_TXT
        t = self._fs.render(stxt, True, scol)
        surf.blit(t, (ix, iy + ih + 6))

        if self._error:
            t = self._fs.render(self._error, True, _RED_TXT)
            surf.blit(t, t.get_rect(centerx=bx + w // 2, top=iy + ih + 24))

        bw1, bw2, bh = 110, 130, 44
        gap = 14
        total = bw1 + bw2 + gap
        lx  = bx + (w - total) // 2
        by2 = by + h - bh - 14

        self._r_cancel = pygame.Rect(lx,             by2, bw1, bh)
        self._r_ok     = pygame.Rect(lx + bw1 + gap, by2, bw2, bh)
        self._btn(surf, self._r_cancel, 'Отмена',   _BTN_CANCEL, self._fm, (mx, my))
        self._btn(surf, self._r_ok,     'Согласен', _BTN_OK,     self._fm, (mx, my))
