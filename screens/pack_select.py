"""Pack selection screen — entry point after app launch."""
import os
import logging
import pygame
from utils.image_utils import make_thumbnail
from utils import progress
from utils.navigation import is_back_event
from utils.touch import parse_touches

logger = logging.getLogger('pack_select')

_PACKS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'assets', 'packs')
_IMG_EXTS  = {'.png', '.jpg', '.jpeg'}

_BG       = (14, 15, 22)
_HDR      = (22, 24, 38)
_CARD_BG  = (28, 31, 48)
_CARD_HL  = (46, 52, 82)
_WHITE    = (235, 235, 235)
_GREY     = (145, 150, 172)
_GREEN    = (80, 210, 100)
_GOLD     = (255, 208, 48)


class PackSelectScreen:
    def __init__(self):
        self._fl = None
        self._fm = None
        self._fs = None
        self._packs: list[dict] = []
        self._last_size = (0, 0)
        self._hovered = -1
        self._reset_btn: pygame.Rect | None = None
        self._dialog = None

    def update(self, events, dt, win_size) -> str | None:
        """Return selected pack path, or None."""
        self._ensure_fonts()
        if win_size != self._last_size:
            self._rebuild(win_size)

        if self._dialog:
            result = self._dialog.update(events, win_size)
            if result == 'proceed':
                progress.reset()
                self._dialog = None
                self._last_size = (0, 0)
            elif result == 'cancel':
                self._dialog = None
            return None

        ww, wh = win_size
        mx, my = pygame.mouse.get_pos()
        self._hovered = self._idx_at((mx, my))

        for ev in events:
            if ev.type == pygame.VIDEORESIZE:
                self._rebuild(ev.size)
            if is_back_event(ev):
                return None
            for touch in parse_touches(ev, ww, wh):
                if touch['type'] == 'down':
                    if self._reset_btn and self._reset_btn.collidepoint(touch['pos']):
                        from screens.dialogs import WarningDialog
                        self._dialog = WarningDialog(
                            'Сбросить прогресс во всех паках? Это действие нельзя отменить.'
                        )
                        return None
                    i = self._idx_at(touch['pos'])
                    if i >= 0:
                        return self._packs[i]['path']
        return None

    def draw(self, surf: pygame.Surface):
        surf.fill(_BG)
        ww = surf.get_width()

        pygame.draw.rect(surf, _HDR, (0, 0, ww, 62))
        t = self._fl.render('Select Pack', True, _WHITE)
        surf.blit(t, t.get_rect(midleft=(14, 31)))
        if self._reset_btn:
            mx, my = pygame.mouse.get_pos()
            color = (50, 55, 88) if self._reset_btn.collidepoint(mx, my) else (32, 36, 60)
            pygame.draw.rect(surf, color, self._reset_btn, border_radius=7)
            t = self._fs.render('Сброс', True, _WHITE)
            surf.blit(t, t.get_rect(center=self._reset_btn.center))

        if not self._packs:
            t = self._fm.render('No packs found. Run create_assets.py', True, (200, 80, 80))
            surf.blit(t, t.get_rect(centerx=ww // 2, centery=200))
        else:
            for i, pack in enumerate(self._packs):
                self._draw_card(surf, pack, i == self._hovered)
        if self._dialog:
            self._dialog.draw(surf)

    def _ensure_fonts(self):
        if self._fl is None:
            self._fl = pygame.font.SysFont('arial', 34, bold=True)
            self._fm = pygame.font.SysFont('arial', 28)
            self._fs = pygame.font.SysFont('arial', 22)

    def _rebuild(self, win_size: tuple[int, int]):
        self._last_size = win_size
        self._packs = []
        self._ensure_fonts()
        ww, wh = win_size
        self._reset_btn = pygame.Rect(max(14, ww - 124), 11, 110, 40)

        if not os.path.exists(_PACKS_DIR):
            logger.warning(f'Packs dir not found: {_PACKS_DIR}')
            return

        names = sorted(
            d for d in os.listdir(_PACKS_DIR)
            if os.path.isdir(os.path.join(_PACKS_DIR, d))
        )
        if not names:
            return

        pad    = 12
        cols   = max(1, min(2, ww // 200))
        card_w = (ww - pad * (cols + 1)) // cols
        card_h = card_w + 62

        for idx, name in enumerate(names):
            pack_path = os.path.join(_PACKS_DIR, name)

            files = sorted(
                f for f in os.listdir(pack_path)
                if os.path.splitext(f)[1].lower() in _IMG_EXTS
            )
            thumb_surf = None
            if files:
                try:
                    th = make_thumbnail(os.path.join(pack_path, files[0]),
                                        card_w - 12)
                    thumb_surf = pygame.image.load(th).convert()
                except Exception as exc:
                    logger.error(f'Thumb {name}: {exc}')

            col = idx % cols
            row = idx // cols
            x   = pad + col * (card_w + pad)
            y   = 74  + row * (card_h + pad)

            total  = len(files)
            solved = progress.solved_count(name)

            self._packs.append({
                'name'  : name,
                'path'  : pack_path,
                'rect'  : pygame.Rect(x, y, card_w, card_h),
                'surf'  : thumb_surf,
                'total' : total,
                'solved': solved,
            })

    def _draw_card(self, surf: pygame.Surface, pack: dict, hovered: bool):
        r   = pack['rect']
        bg  = _CARD_HL if hovered else _CARD_BG
        pygame.draw.rect(surf, bg, r, border_radius=10)

        if pack['surf']:
            th_h = r.h - 52
            scaled = pygame.transform.smoothscale(pack['surf'], (r.w - 8, th_h))
            surf.blit(scaled, (r.x + 4, r.y + 4))

        info_y = r.y + r.h - 46
        name_t = self._fm.render(pack['name'].capitalize(), True, _WHITE)
        surf.blit(name_t, (r.x + 8, info_y + 4))

        solved, total = pack['solved'], pack['total']
        col = _GREEN if solved == total > 0 else _GOLD
        prog = f'{solved}/{total}'
        pt   = self._fm.render(prog, True, col)
        surf.blit(pt, (r.right - pt.get_width() - 8, info_y + 4))

    def _idx_at(self, pos) -> int:
        for i, p in enumerate(self._packs):
            if p['rect'].collidepoint(pos):
                return i
        return -1
