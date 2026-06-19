"""
Confirmation dialogs shown before the last puzzle in a pack.

WarningDialog  — "Cancel" / "Fire"          (default pack behaviour)
NumberDialog   — text input + "Cancel" / "Ya podtverzhdayu"
                 Passes when sum of entered space-separated numbers > 10.
"""
import pygame

_BG        = (22, 24, 38)
_BORDER    = (78, 85, 132)
_OVERLAY   = (0, 0, 0, 190)
_WHITE     = (235, 235, 235)
_GREY      = (148, 153, 174)
_GREEN_TXT = (80, 215, 105)
_RED_TXT   = (215, 72, 72)
_GOLD      = (255, 208, 48)
_BTN_CANCEL  = (55, 58, 90)
_BTN_FIRE    = (155, 45, 45)
_BTN_CONFIRM = (45, 135, 75)
_BTN_HL      = (100, 106, 155)
_INPUT_BG    = (38, 42, 62)
_INPUT_BORDER = (88, 95, 145)


def _hl(color, amount=35):
    return tuple(min(255, c + amount) for c in color)


class _Base:
    def __init__(self):
        self._fl = pygame.font.SysFont('arial', 21, bold=True)
        self._fm = pygame.font.SysFont('arial', 17)
        self._fs = pygame.font.SysFont('arial', 13)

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


# ---------------------------------------------------------------------------
# Warning dialog — Cancel / Fire
# ---------------------------------------------------------------------------

class WarningDialog(_Base):
    W, H = 340, 210

    def __init__(self):
        super().__init__()
        self._r_cancel: pygame.Rect | None = None
        self._r_fire:   pygame.Rect | None = None

    def update(self, events, win_size) -> str | None:
        for ev in events:
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                if self._r_cancel and self._r_cancel.collidepoint(ev.pos):
                    return 'cancel'
                if self._r_fire   and self._r_fire.collidepoint(ev.pos):
                    return 'proceed'
            elif ev.type == pygame.FINGERUP:
                ww, wh = win_size
                px = int(ev.x * ww), int(ev.y * wh)
                if self._r_cancel and self._r_cancel.collidepoint(px):
                    return 'cancel'
                if self._r_fire   and self._r_fire.collidepoint(px):
                    return 'proceed'
        return None

    def draw(self, surf):
        self._overlay(surf)
        w, h = self.W, self.H
        bx, by = self._box(surf, w, h)
        mx, my = pygame.mouse.get_pos()

        t = self._fl.render('Last puzzle in pack!', True, _GOLD)
        surf.blit(t, t.get_rect(centerx=bx + w // 2, top=by + 18))

        for i, line in enumerate(['This is the final image.', 'Are you ready?']):
            t = self._fm.render(line, True, _GREY)
            surf.blit(t, t.get_rect(centerx=bx + w // 2, top=by + 62 + i * 26))

        bw, bh = 118, 42
        gap = 18
        total = bw * 2 + gap
        lx = bx + (w - total) // 2
        by2 = by + h - bh - 16

        self._r_cancel = pygame.Rect(lx,          by2, bw, bh)
        self._r_fire   = pygame.Rect(lx + bw + gap, by2, bw, bh)
        self._btn(surf, self._r_cancel, 'Cancel', _BTN_CANCEL, self._fm, (mx, my))
        self._btn(surf, self._r_fire,   'Fire',   _BTN_FIRE,   self._fm, (mx, my))


# ---------------------------------------------------------------------------
# Number-sum dialog — text input + Cancel / Ya podtverzhdayu
# ---------------------------------------------------------------------------

class NumberDialog(_Base):
    """
    User enters space-separated integers.
    Proceeds when their sum > 10.
    """
    W, H = 368, 310

    def __init__(self):
        super().__init__()
        self._text  = ''
        self._error = ''
        self._r_cancel:  pygame.Rect | None = None
        self._r_confirm: pygame.Rect | None = None
        self._r_input:   pygame.Rect | None = None
        pygame.key.start_text_input()   # shows soft keyboard on Android

    def _digit_sum(self) -> int | None:
        parts = self._text.split()
        if not parts:
            return None
        try:
            return sum(int(p) for p in parts)
        except ValueError:
            return None

    def update(self, events, win_size) -> str | None:
        for ev in events:
            if ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_BACKSPACE:
                    self._text  = self._text[:-1]
                    self._error = ''
                elif ev.unicode.isdigit() or ev.unicode == ' ':
                    if not (ev.unicode == ' ' and self._text.endswith(' ')):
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

                if self._r_cancel  and self._r_cancel.collidepoint(pos):
                    pygame.key.stop_text_input()
                    return 'cancel'
                if self._r_confirm and self._r_confirm.collidepoint(pos):
                    s = self._digit_sum()
                    if s is not None and s > 10:
                        pygame.key.stop_text_input()
                        return 'proceed'
                    elif s is None:
                        self._error = 'Введите числа через пробел'
                    else:
                        self._error = f'Сумма = {s}, нужно > 10'
        return None

    def draw(self, surf):
        self._overlay(surf)
        w, h = self.W, self.H
        bx, by = self._box(surf, w, h)
        mx, my = pygame.mouse.get_pos()

        t = self._fl.render('Подтверждение', True, _WHITE)
        surf.blit(t, t.get_rect(centerx=bx + w // 2, top=by + 16))

        for i, line in enumerate(['Введите числа через пробел.', 'Их сумма должна быть > 10:']):
            t = self._fm.render(line, True, _GREY)
            surf.blit(t, t.get_rect(centerx=bx + w // 2, top=by + 58 + i * 24))

        # Input field
        ix, iy = bx + 20, by + 118
        iw, ih = w - 40, 46
        self._r_input = pygame.Rect(ix, iy, iw, ih)
        pygame.draw.rect(surf, _INPUT_BG,     self._r_input, border_radius=8)
        pygame.draw.rect(surf, _INPUT_BORDER, self._r_input, 2, border_radius=8)

        cursor = '|' if (pygame.time.get_ticks() // 500) % 2 == 0 else ''
        t = self._fm.render(self._text + cursor, True, _WHITE)
        surf.blit(t, (ix + 10, iy + (ih - t.get_height()) // 2))

        # Live sum
        s = self._digit_sum()
        if s is None:
            stxt, scol = 'Введите числа', _GREY
        elif s > 10:
            stxt, scol = f'Сумма: {s}  OK!', _GREEN_TXT
        else:
            stxt, scol = f'Сумма: {s}', _RED_TXT
        t = self._fs.render(stxt, True, scol)
        surf.blit(t, (ix, iy + ih + 6))

        if self._error:
            t = self._fs.render(self._error, True, _RED_TXT)
            surf.blit(t, t.get_rect(centerx=bx + w // 2, top=iy + ih + 22))

        # Buttons
        bw1, bw2, bh = 110, 170, 44
        gap = 14
        total = bw1 + bw2 + gap
        lx = bx + (w - total) // 2
        by2 = by + h - bh - 14

        self._r_cancel  = pygame.Rect(lx,            by2, bw1, bh)
        self._r_confirm = pygame.Rect(lx + bw1 + gap, by2, bw2, bh)
        self._btn(surf, self._r_cancel,  'Cancel',          _BTN_CANCEL,  self._fm, (mx, my))
        self._btn(surf, self._r_confirm, 'Ya podtverzhdayu', _BTN_CONFIRM, self._fs, (mx, my))
