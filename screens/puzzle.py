"""Full-screen puzzle with draggable tiles and optional rotations."""
import os
import math
import random
import logging
import pygame
from utils.image_utils import prepare_puzzle_pieces
from utils.navigation import is_back_event
from utils.touch import parse_touches

logger = logging.getLogger('puzzle')

# Level → minimum column count.
_LEVEL_COLS    = {1: 3, 2: 4, 3: 4, 4: 4}
_ROTATE_LEVEL  = 3
MIN_TILES      = 4
TAP_MAX        = 18
_PLACEMENT_FX_DURATION = 0.45



_BG        = (12, 12, 18)
_HUD_BG    = (0, 0, 0, 160)
_WHITE     = (238, 238, 238)
_GREY      = (155, 160, 175)
_GREEN     = (85, 215, 105)
_LINE      = (0, 0, 0)
_BTN_BG    = (50, 55, 90)
_BTN_HL    = (75, 85, 135)
_OVERLAY   = (0, 0, 0, 185)
_POPUP_BG  = (22, 25, 38)


# ---------------------------------------------------------------------------
# Slide animation
# ---------------------------------------------------------------------------

class _Anim:
    DUR = 0.13

    def __init__(self, start, end):
        self.start   = (float(start[0]), float(start[1]))
        self.end     = (float(end[0]),   float(end[1]))
        self.elapsed = 0.0

    def tick(self, dt: float) -> bool:
        """Advance; return True when finished."""
        self.elapsed = min(self.elapsed + dt, self.DUR)
        return self.elapsed >= self.DUR

    def pos(self) -> tuple[float, float]:
        t = self.elapsed / self.DUR
        t = 1.0 - (1.0 - t) ** 2          # ease-out quad
        return (
            self.start[0] + (self.end[0] - self.start[0]) * t,
            self.start[1] + (self.end[1] - self.start[1]) * t,
        )


# ---------------------------------------------------------------------------
# Simple button
# ---------------------------------------------------------------------------

class _Btn:
    def __init__(self, rect, text):
        self.rect = pygame.Rect(rect)
        self.text = text

    def draw(self, surf, font, hovered=False):
        pygame.draw.rect(surf, _BTN_HL if hovered else _BTN_BG,
                         self.rect, border_radius=7)
        t = font.render(self.text, True, _WHITE)
        surf.blit(t, t.get_rect(center=self.rect.center))

    def hit(self, pos) -> bool:
        return self.rect.collidepoint(pos)


# ---------------------------------------------------------------------------
# Puzzle screen
# ---------------------------------------------------------------------------

class PuzzleScreen:
    def __init__(self):
        self._font_lg = self._font_md = self._font_sm = None
        self._image_path: str | None = None
        self._reset()

    # ------------------------------------------------------------------
    # Public
    # ------------------------------------------------------------------

    def load(
        self,
        image_path: str,
        win_size: tuple[int, int],
        level: int = 1,
        reward_branch: str | None = None,
    ):
        logger.info(f'Load: {image_path}  level={level}')
        self._reset()
        self._image_path = image_path
        self._level      = level
        self._reward_branch = reward_branch
        self._ensure_fonts()
        self._prepare(win_size)

    def update(self, events, dt: float, win_size: tuple[int, int]) -> str | None:
        self._ensure_fonts()

        # Advance animations
        done = []
        for pid, anim in self._anims.items():
            finished = anim.tick(dt)
            self._pos[pid] = anim.pos()
            if finished:
                done.append(pid)
        for pid in done:
            del self._anims[pid]

        self._placement_fx = {
            pid: remaining - dt
            for pid, remaining in self._placement_fx.items()
            if remaining > dt
        }

        # Win delay
        if self._solved and not self._show_popup:
            self._win_timer -= dt
            if self._win_timer <= 0:
                self._show_popup = True
                self._load_reward()

        ww, wh = win_size
        for ev in events:
            if is_back_event(ev):
                return 'solved' if self._solved else 'back'
            if ev.type == pygame.VIDEORESIZE and not self._show_popup:
                self._prepare(ev.size)
            for touch in parse_touches(ev, ww, wh):
                if touch['type'] == 'down':
                    self._drag_start = touch['pos']
                    self._drag_cell  = self._cell_at(touch['pos'])
                elif touch['type'] == 'up':
                    if self._drag_start is not None:
                        r = self._on_release(touch['pos'])
                        self._drag_start = None
                        self._drag_cell  = None
                        if r:
                            return r

        return None

    def draw(self, surf: pygame.Surface):
        surf.fill(_BG)
        if self._cols:
            self._draw_board(surf)
        self._draw_hud(surf)
        if self._show_popup:
            self._draw_popup(surf)

    # ------------------------------------------------------------------
    # Initialise / rebuild
    # ------------------------------------------------------------------

    def _reset(self):
        self._level     = 1
        self._cols      = 0
        self._rows      = 0
        self._tile_px   = 0
        self._board_x   = 0
        self._board_y   = 0
        self._state:    list[list[int]] = []
        self._tiles:    dict[int, pygame.Surface] = {}
        self._tile_rot: dict[int, int] = {}    # piece_id → 0/1/2/3
        self._pos:      dict[int, tuple[float, float]] = {}
        self._anims:    dict[int, _Anim] = {}
        self._placement_fx: dict[int, float] = {}
        self._moves     = 0
        self._solved    = False
        self._win_timer = 0.0
        self._show_popup = False
        self._reward_surf: pygame.Surface | None = None
        self._reward_branch: str | None = None
        self._drag_start = None
        self._drag_cell  = None
        self._btn_back:  _Btn | None = None
        self._btn_popup: _Btn | None = None

    def _ensure_fonts(self):
        if self._font_md is None:
            self._font_lg = pygame.font.SysFont('arial', 34, bold=True)
            self._font_md = pygame.font.SysFont('arial', 28)
            self._font_sm = pygame.font.SysFont('arial', 22)

    def _prepare(self, win_size: tuple[int, int]):
        if not self._image_path:
            return
        ww, wh = win_size

        min_tiles = _LEVEL_COLS.get(self._level, MIN_TILES)
        try:
            cols, rows, paths, tile_px = prepare_puzzle_pieces(
                self._image_path, ww, wh, min_tiles
            )
        except Exception as exc:
            logger.error(f'prepare: {exc}')
            return

        self._cols    = cols
        self._rows    = rows
        self._tile_px = tile_px
        # Centre remaining pixels (usually 0 or 1 px each side)
        self._board_x = (ww - cols * tile_px) // 2
        self._board_y = (wh - rows * tile_px) // 2

        # Load tile surfaces
        total = cols * rows
        self._tiles = {}
        for k in range(1, total + 1):
            rs, cs = (k - 1) // cols, (k - 1) % cols
            try:
                self._tiles[k] = pygame.image.load(paths[rs * cols + cs]).convert()
            except Exception as exc:
                logger.error(f'Tile {k}: {exc}')
                s = pygame.Surface((tile_px, tile_px))
                s.fill((60, 40, 40))
                self._tiles[k] = s

        # Solved state: tile k sits at row=(k-1)//cols, col=(k-1)%cols, rot=0.
        self._state = [[0] * cols for _ in range(rows)]
        self._tile_rot = {}
        pid = 1
        for r in range(rows):
            for c in range(cols):
                self._state[r][c] = pid
                self._tile_rot[pid] = 0
                pid += 1

        self._pos = {
            self._state[r][c]: self._tile_xy(r, c)
            for r in range(rows) for c in range(cols)
        }
        self._anims = {}
        self._btn_back = _Btn((8, 8, 78, 32), '< Back')
        self._shuffle()

    def _tile_xy(self, row: int, col: int) -> tuple[float, float]:
        ps = self._tile_px
        return (float(self._board_x + col * ps),
                float(self._board_y + row * ps))

    def _cell_at(self, pos) -> tuple[int, int] | None:
        mx, my = pos
        bx, by, ps = self._board_x, self._board_y, self._tile_px
        cols, rows = self._cols, self._rows
        if not (bx <= mx < bx + cols * ps and by <= my < by + rows * ps):
            return None
        return (my - by) // ps, (mx - bx) // ps

    # ------------------------------------------------------------------
    # Shuffle positions and, on later levels, rotations
    # ------------------------------------------------------------------

    def _shuffle(self):
        rows, cols = self._rows, self._cols
        pieces = list(range(1, rows * cols + 1))
        random.shuffle(pieces)
        if pieces == list(range(1, rows * cols + 1)):
            pieces = pieces[1:] + pieces[:1]

        for r in range(rows):
            for c in range(cols):
                self._state[r][c] = pieces[r * cols + c]

        for pid in self._tile_rot:
            self._tile_rot[pid] = (
                random.randint(0, 3) if self._level >= _ROTATE_LEVEL else 0
            )

        # Sync screen positions
        for r in range(rows):
            for c in range(cols):
                p = self._state[r][c]
                self._pos[p] = self._tile_xy(r, c)

        mode = 'position + rotation' if self._level >= _ROTATE_LEVEL else 'position'
        logger.info(f'Shuffled {rows}x{cols}  level={self._level}  mode={mode}')

    # ------------------------------------------------------------------
    # Input
    # ------------------------------------------------------------------

    def _on_release(self, up_pos) -> str | None:
        if self._show_popup:
            if self._btn_popup and self._btn_popup.hit(up_pos):
                return 'solved'
            return None

        if self._btn_back and self._btn_back.hit(up_pos):
            return 'back'

        if self._solved or self._drag_cell is None:
            return None

        dx   = up_pos[0] - self._drag_start[0]
        dy   = up_pos[1] - self._drag_start[1]
        dist = math.hypot(dx, dy)
        cr, cc = self._drag_cell

        if dist < TAP_MAX:
            if self._level >= _ROTATE_LEVEL:
                self._rotate(cr, cc)
        else:
            target = self._cell_at(up_pos)
            if target is not None:
                self._swap(cr, cc, *target)

        return None

    def _rotate(self, r: int, c: int):
        pid = self._state[r][c]
        self._tile_rot[pid] = (self._tile_rot[pid] + 1) % 4
        self._moves += 1
        self._start_placement_effect(pid)
        self._check_win_trigger()

    def _swap(self, r1: int, c1: int, r2: int, c2: int):
        if self._anims or (r1 == r2 and c1 == c2):
            return
        first = self._state[r1][c1]
        second = self._state[r2][c2]
        first_start = self._pos[first]
        second_start = self._pos[second]
        first_end = self._tile_xy(r2, c2)
        second_end = self._tile_xy(r1, c1)

        self._state[r1][c1], self._state[r2][c2] = second, first
        self._anims[first] = _Anim(first_start, first_end)
        self._anims[second] = _Anim(second_start, second_end)
        self._pos[first] = first_end
        self._pos[second] = second_end
        self._moves += 1
        self._start_placement_effect(first, second)
        self._check_win_trigger()

    def _start_placement_effect(self, *piece_ids: int):
        for pid in piece_ids:
            target_r, target_c = divmod(pid - 1, self._cols)
            if (self._state[target_r][target_c] == pid and
                    self._tile_rot[pid] == 0):
                self._placement_fx[pid] = _PLACEMENT_FX_DURATION

    def _check_win_trigger(self):
        if self._is_solved():
            self._solved    = True
            self._win_timer = 0.5
            logger.info(f'Solved in {self._moves} moves')

    def _is_solved(self) -> bool:
        rows, cols = self._rows, self._cols
        for r in range(rows):
            for c in range(cols):
                pid = r * cols + c + 1
                if self._state[r][c] != pid:
                    return False
                if self._tile_rot.get(pid, 0) != 0:
                    return False
        return True

    # ------------------------------------------------------------------
    # Drawing
    # ------------------------------------------------------------------

    def _draw_board(self, surf: pygame.Surface):
        bx, by  = self._board_x, self._board_y
        ps      = self._tile_px
        cols, rows = self._cols, self._rows

        # Tiles (rotated surfaces)
        for pid, tile in self._tiles.items():
            rot = self._tile_rot.get(pid, 0)
            img = pygame.transform.rotate(tile, -90 * rot) if rot else tile

            if pid in self._anims:
                x, y = self._anims[pid].pos()
            else:
                x, y = self._pos.get(pid, (0.0, 0.0))

            surf.blit(img, (int(x), int(y)))
            remaining = self._placement_fx.get(pid, 0.0)
            if remaining > 0:
                strength = remaining / _PLACEMENT_FX_DURATION
                effect = pygame.Surface((ps, ps), pygame.SRCALPHA)
                color = (255, 225, 105)
                pygame.draw.rect(
                    effect,
                    (*color, int(35 * strength)),
                    effect.get_rect(),
                )
                pygame.draw.rect(
                    effect,
                    (*color, int(220 * strength)),
                    effect.get_rect().inflate(-4, -4),
                    width=4,
                    border_radius=8,
                )
                surf.blit(effect, (int(x), int(y)))

        # Grid lines
        bw, bh = cols * ps, rows * ps
        for i in range(1, cols):
            x = bx + i * ps
            pygame.draw.line(surf, _LINE, (x, by), (x, by + bh), 1)
        for i in range(1, rows):
            y = by + i * ps
            pygame.draw.line(surf, _LINE, (bx, y), (bx + bw, y), 1)
        pygame.draw.rect(surf, (55, 60, 88), (bx, by, bw, bh), 2)

    def _draw_hud(self, surf: pygame.Surface):
        ww = surf.get_width()

        # Translucent bar
        bar = pygame.Surface((ww, 56), pygame.SRCALPHA)
        bar.fill(_HUD_BG)
        surf.blit(bar, (0, 0))

        if self._btn_back:
            mx, my = pygame.mouse.get_pos()
            self._btn_back.draw(surf, self._font_sm,
                                hovered=self._btn_back.hit((mx, my)))

        moves = self._font_md.render(f'Moves: {self._moves}', True, _WHITE)
        surf.blit(moves, (96, (56 - moves.get_height()) // 2))

        if self._solved:
            hint, col = f'Solved! {self._moves} moves', _GREEN
        elif self._level >= _ROTATE_LEVEL:
            hint, col = 'Drag=swap  Tap=turn', _GREY
        else:
            hint, col = 'Тяните для обмена', _GREY
        ht = self._font_sm.render(hint, True, col)
        surf.blit(ht, (ww - ht.get_width() - 8,
                       (56 - ht.get_height()) // 2))

    def _load_reward(self):
        image_path = self._image_path
        if self._reward_branch:
            pack_dir = os.path.dirname(image_path)
            if os.path.basename(pack_dir).lower() == 'main':
                pack_dir = os.path.dirname(pack_dir)
            reward = os.path.join(
                pack_dir, 'rewards', f'{self._reward_branch}.png'
            )
            if os.path.exists(reward):
                image_path = reward
            else:
                logger.warning(f'Reward image not found: {reward}; showing puzzle image')
        try:
            self._reward_surf = pygame.image.load(image_path).convert()
            logger.info(f'Revealed image: {image_path}')
        except Exception as exc:
            logger.error(f'Reward image load: {exc}')

    def _draw_popup(self, surf: pygame.Surface):
        ww, wh = surf.get_size()

        ov = pygame.Surface((ww, wh), pygame.SRCALPHA)
        ov.fill(_OVERLAY)
        surf.blit(ov, (0, 0))

        pw, ph = int(ww * 0.90), int(wh * 0.90)
        px, py = (ww - pw) // 2, (wh - ph) // 2
        pygame.draw.rect(surf, _POPUP_BG, (px, py, pw, ph), border_radius=14)
        pygame.draw.rect(surf, (70, 80, 125), (px, py, pw, ph), 2, border_radius=14)

        t = self._font_lg.render('Пазл решён!', True, (255, 218, 70))
        surf.blit(t, t.get_rect(centerx=ww // 2, top=py + 12))

        if self._reward_surf:
            scaled = _fit(self._reward_surf, pw - 20, ph - 95)
            surf.blit(scaled, scaled.get_rect(centerx=ww // 2, top=py + 48))

        bw, bh = 200, 44
        self._btn_popup = _Btn(
            (ww // 2 - bw // 2, py + ph - bh - 10, bw, bh),
            'Back to Gallery',
        )
        mx, my = pygame.mouse.get_pos()
        self._btn_popup.draw(surf, self._font_md,
                             hovered=self._btn_popup.hit((mx, my)))


def _fit(surf: pygame.Surface, max_w: int, max_h: int) -> pygame.Surface:
    sw, sh = surf.get_size()
    scale  = min(max_w / sw, max_h / sh)
    return pygame.transform.smoothscale(surf, (int(sw * scale), int(sh * scale)))
