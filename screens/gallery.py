"""
Gallery — images within one pack, sorted by level prefix, with lock/unlock.

File naming convention: {level}_{name}.png   (e.g.  2_forest.png → level 2)
config.json in pack root sets confirm_last: "warning" | "number_sum"
"""
import os
import re
import json
import logging
import pygame
from utils.image_utils import make_thumbnail
from utils import progress
from utils.touch import parse_touches

logger = logging.getLogger('gallery')

_IMG_EXTS = {'.png', '.jpg', '.jpeg'}

# Level prefix → column count for the puzzle grid
LEVEL_COLS = {1: 3, 2: 4, 3: 5}

_BG       = (16, 18, 28)
_HDR      = (24, 26, 42)
_CARD_BG  = (30, 33, 50)
_CARD_HL  = (50, 56, 86)
_WHITE    = (235, 235, 235)
_GREY     = (145, 150, 172)
_GREEN    = (80, 210, 100)
_GOLD     = (255, 208, 48)
_DIM      = (0, 0, 0, 170)


def _level_of(filename: str) -> int:
    m = re.match(r'^(\d+)', os.path.basename(filename))
    return int(m.group(1)) if m else 1


def _confirm_type(pack_path: str) -> str:
    try:
        with open(os.path.join(pack_path, 'config.json'), encoding='utf-8') as f:
            return json.load(f).get('confirm_last', 'warning')
    except Exception:
        return 'warning'


class GalleryScreen:
    def __init__(self):
        self._fl = self._fm = self._fs = None
        self._pack_path: str | None = None
        self._pack_name = ''
        self._images: list[dict] = []
        self._cards:  list[dict] = []
        self._last_size = (0, 0)
        self._scroll    = 0
        self._max_scroll = 0
        self._hovered   = -1
        self._dialog    = None
        self._pending_path  = None
        self._pending_level = 1
        self._back_btn: pygame.Rect | None = None

    # ------------------------------------------------------------------

    def load_pack(self, pack_path: str):
        self._pack_path  = pack_path
        self._pack_name  = os.path.basename(pack_path)
        self._dialog     = None
        self._pending_path = None
        self._last_size  = (0, 0)
        logger.info(f'Gallery: {pack_path}')

    def on_puzzle_solved(self):
        progress.mark_solved(self._pack_name, len(self._images))
        self._last_size = (0, 0)   # force rebuild

    # ------------------------------------------------------------------

    def update(self, events, dt, win_size) -> tuple | str | None:
        """Returns (image_path, level) | 'back' | None."""
        self._ensure_fonts()
        if win_size != self._last_size:
            self._rebuild(win_size)

        # Active confirmation dialog
        if self._dialog:
            r = self._dialog.update(events, win_size)
            if r == 'proceed':
                path, lv = self._pending_path, self._pending_level
                self._dialog = self._pending_path = None
                return (path, lv)
            elif r == 'cancel':
                self._dialog = self._pending_path = None
            return None

        ww, wh = win_size
        mx, my = pygame.mouse.get_pos()
        self._hovered = self._card_idx_at((mx, my))

        for ev in events:
            if ev.type == pygame.MOUSEWHEEL:
                self._scroll = max(0, min(self._max_scroll,
                                         self._scroll - ev.y * 40))
            elif ev.type == pygame.VIDEORESIZE:
                self._rebuild(ev.size)

            for touch in parse_touches(ev, ww, wh):
                if touch['type'] == 'down':
                    pos = touch['pos']
                    if self._back_btn and self._back_btn.collidepoint(pos):
                        return 'back'
                    i = self._card_idx_at(pos)
                    if i >= 0:
                        r = self._select(i)
                        if r:
                            return r
        return None

    def draw(self, surf: pygame.Surface):
        surf.fill(_BG)
        ww, wh = surf.get_size()

        # Header
        pygame.draw.rect(surf, _HDR, (0, 0, ww, 54))
        t = self._fl.render(self._pack_name.capitalize(), True, _WHITE)
        surf.blit(t, t.get_rect(centerx=ww // 2, centery=27))

        if self._back_btn:
            mx, my = pygame.mouse.get_pos()
            hl = self._back_btn.collidepoint(mx, my)
            pygame.draw.rect(surf, (50, 55, 88) if hl else (32, 36, 60),
                             self._back_btn, border_radius=7)
            t = self._fs.render('< Packs', True, _WHITE)
            surf.blit(t, t.get_rect(center=self._back_btn.center))

        surf.set_clip(pygame.Rect(0, 54, ww, wh - 54))
        for i, card in enumerate(self._cards):
            self._draw_card(surf, card, i == self._hovered)
        surf.set_clip(None)

        if self._dialog:
            self._dialog.draw(surf)

    # ------------------------------------------------------------------

    def _ensure_fonts(self):
        if self._fl is None:
            self._fl = pygame.font.SysFont('arial', 22, bold=True)
            self._fm = pygame.font.SysFont('arial', 15)
            self._fs = pygame.font.SysFont('arial', 13)

    def _rebuild(self, win_size: tuple[int, int]):
        self._last_size = win_size
        self._cards = []
        self._scroll = 0
        self._ensure_fonts()

        if not self._pack_path:
            return

        main_dir = os.path.join(self._pack_path, 'main')
        if not os.path.exists(main_dir):
            logger.warning(f'main/ not found in {self._pack_path}')
            return

        files = sorted(
            f for f in os.listdir(main_dir)
            if os.path.splitext(f)[1].lower() in _IMG_EXTS
        )
        self._images = [
            {'filename': f,
             'path'    : os.path.join(main_dir, f),
             'level'   : _level_of(f)}
            for f in files
        ]

        solved = progress.solved_count(self._pack_name)
        total  = len(self._images)

        ww, wh = win_size
        pad    = 10
        cols   = max(2, ww // 185)
        card_w = (ww - pad * (cols + 1)) // cols
        th_px  = card_w - 10
        card_h = th_px + 46

        for idx, img in enumerate(self._images):
            unlocked = idx <= solved     # solved ones + the next one
            is_solved = idx < solved
            is_last   = idx == total - 1

            try:
                th = make_thumbnail(img['path'], th_px)
                surf = pygame.image.load(th).convert()
            except Exception as exc:
                logger.error(f'Thumb {img["filename"]}: {exc}')
                surf = pygame.Surface((th_px, th_px))
                surf.fill((48, 40, 60))

            col_n = idx % cols
            row_n = idx // cols
            x = pad + col_n * (card_w + pad)
            y = pad + row_n * (card_h + pad)

            self._cards.append({
                'rect'    : pygame.Rect(x, y, card_w, card_h),
                'path'    : img['path'],
                'filename': img['filename'],
                'level'   : img['level'],
                'surf'    : surf,
                'unlocked': unlocked,
                'is_solved': is_solved,
                'is_last' : is_last,
            })

        if self._cards:
            last = self._cards[-1]['rect']
            self._max_scroll = max(0, last.y + last.h + pad - (wh - 54))

        self._back_btn = pygame.Rect(8, 10, 80, 34)

    def _select(self, idx: int) -> tuple | None:
        card = self._cards[idx]
        if not card['unlocked'] or card['is_solved']:
            return None

        if card['is_last']:
            ct = _confirm_type(self._pack_path)
            self._pending_path  = card['path']
            self._pending_level = card['level']
            if ct == 'number_sum':
                from screens.dialogs import NumberDialog
                self._dialog = NumberDialog()
            else:
                from screens.dialogs import WarningDialog
                self._dialog = WarningDialog()
            return None       # dialog will yield result
        else:
            return (card['path'], card['level'])

    def _card_idx_at(self, pos) -> int:
        mx, my = pos
        for i, card in enumerate(self._cards):
            ry = card['rect'].y - self._scroll + 54
            if (card['rect'].x <= mx < card['rect'].right and
                    ry <= my < ry + card['rect'].h and my >= 54):
                return i
        return -1

    def _draw_card(self, surf: pygame.Surface, card: dict, hovered: bool):
        r  = card['rect']
        ry = r.y - self._scroll + 54
        if ry + r.h < 54 or ry > surf.get_height():
            return

        active = card['unlocked'] and not card['is_solved']
        bg = _CARD_HL if hovered and active else _CARD_BG
        pygame.draw.rect(surf, bg, (r.x, ry, r.w, r.h), border_radius=8)

        # Thumbnail
        surf.blit(card['surf'], (r.x + 4, ry + 4))

        # Info bar
        info_y = ry + r.h - 40

        # Level badge
        lv_txt = f'Lv.{card["level"]}'
        t = self._fs.render(lv_txt, True, _GOLD)
        surf.blit(t, (r.x + 6, info_y + 8))

        # Short name (strip leading digits/underscore)
        short = re.sub(r'^\d+_?', '', os.path.splitext(card['filename'])[0])
        t = self._fm.render(short[:16], True, _WHITE)
        surf.blit(t, t.get_rect(centerx=r.x + r.w // 2, top=info_y + 6))

        # Solved overlay
        if card['is_solved']:
            ov = pygame.Surface((r.w, r.h), pygame.SRCALPHA)
            ov.fill((0, 0, 0, 130))
            surf.blit(ov, (r.x, ry))
            t = pygame.font.SysFont('arial', 32, bold=True).render('DONE', True, _GREEN)
            surf.blit(t, t.get_rect(center=(r.x + r.w // 2, ry + r.h // 2 - 14)))

        # Locked overlay
        elif not card['unlocked']:
            ov = pygame.Surface((r.w, r.h), pygame.SRCALPHA)
            ov.fill((8, 8, 16, 175))
            surf.blit(ov, (r.x, ry))
            t = pygame.font.SysFont('arial', 20).render('[LOCKED]', True, _GREY)
            surf.blit(t, t.get_rect(center=(r.x + r.w // 2, ry + r.h // 2 - 14)))

        # "LAST" badge on last card
        if card['is_last'] and card['unlocked'] and not card['is_solved']:
            t = self._fs.render('FINAL', True, (220, 60, 60))
            surf.blit(t, (r.right - t.get_width() - 6, info_y + 8))
