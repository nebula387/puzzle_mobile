"""
Puzzle Game — entry point.

State machine:
  PACK_SELECT → user chooses a pack
  GALLERY     → user picks a picture within the pack
  PUZZLE      → tile puzzle; win reveals the original or selected reward photo
"""
import os
import sys
import logging

# ------------------------------------------------------------------
# Logging
# ------------------------------------------------------------------
_BASE = os.path.dirname(os.path.abspath(__file__))
logging.basicConfig(
    filename=os.path.join(_BASE, 'game.log'),
    filemode='a',
    level=logging.DEBUG,
    format='%(asctime)s  %(levelname)-8s  %(name)s: %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
)
_ch = logging.StreamHandler(sys.stdout)
_ch.setLevel(logging.INFO)
_ch.setFormatter(logging.Formatter('%(levelname)s %(name)s: %(message)s'))
logging.getLogger().addHandler(_ch)
logger = logging.getLogger('main')

_IS_ANDROID = sys.platform == 'android' or os.path.exists('/system/bin/app_process')
if _IS_ANDROID:
    os.environ['SDL_ANDROID_TRAP_BACK_BUTTON'] = '1'

# ------------------------------------------------------------------
# pygame
# ------------------------------------------------------------------
import pygame

if _IS_ANDROID:
    import ctypes

    _sdl = ctypes.CDLL('libSDL2.so')
    _sdl.SDL_SetHintWithPriority.argtypes = [
        ctypes.c_char_p, ctypes.c_char_p, ctypes.c_int
    ]
    _sdl.SDL_SetHintWithPriority.restype = ctypes.c_int
    _sdl.SDL_GetHint.argtypes = [ctypes.c_char_p]
    _sdl.SDL_GetHint.restype = ctypes.c_char_p
    _hint_name = b'SDL_ANDROID_TRAP_BACK_BUTTON'
    _hint_set = _sdl.SDL_SetHintWithPriority(_hint_name, b'1', 2)
    if not _hint_set and _sdl.SDL_GetHint(_hint_name) != b'1':
        logger.error('Could not enable SDL Android Back handling')
    else:
        logger.info('Enabled SDL Android Back handling')

from screens.pack_select import PackSelectScreen
from screens.gallery     import GalleryScreen
from screens.puzzle      import PuzzleScreen
from utils.navigation    import is_back_event, normalize_android_back

WIN_W, WIN_H = 420, 740   # desktop default — mimics a phone

_ST_PACK    = 'pack_select'
_ST_GALLERY = 'gallery'
_ST_PUZZLE  = 'puzzle'


def main():
    pygame.init()
    flags  = pygame.RESIZABLE
    screen = pygame.display.set_mode((WIN_W, WIN_H), flags)
    pygame.display.set_caption('Puzzle Game')
    clock  = pygame.time.Clock()
    logger.info(f'Window {WIN_W}x{WIN_H}')

    pack_select = PackSelectScreen()
    gallery     = GalleryScreen()
    puzzle      = PuzzleScreen()
    state       = _ST_PACK
    active_image_path = None

    while True:
        dt     = clock.tick(60) / 1000.0
        events = pygame.event.get()
        events = normalize_android_back(events, _IS_ANDROID)

        for ev in events:
            if ev.type == pygame.QUIT:
                _shutdown()
            if state == _ST_PACK and is_back_event(ev):
                _shutdown()

        size = screen.get_size()

        if state == _ST_PACK:
            result = pack_select.update(events, dt, size)
            if result:
                logger.info(f'Pack selected: {result}')
                gallery.load_pack(result)
                state = _ST_GALLERY
            pack_select.draw(screen)

        elif state == _ST_GALLERY:
            result = gallery.update(events, dt, size)
            if result == 'back':
                logger.info('Gallery -> Pack select')
                state = _ST_PACK
            elif isinstance(result, tuple):
                img_path, level, reward_branch = result
                active_image_path = img_path
                logger.info(
                    f'Gallery -> Puzzle: {img_path}  level={level} '
                    f'reward_branch={reward_branch}'
                )
                puzzle.load(img_path, size, level, reward_branch)
                state = _ST_PUZZLE
            gallery.draw(screen)

        else:  # PUZZLE
            result = puzzle.update(events, dt, size)
            if result == 'solved':
                logger.info('Puzzle solved -> Gallery')
                gallery.on_puzzle_solved(active_image_path)
                state = _ST_GALLERY
            elif result == 'back':
                logger.info('Puzzle -> Gallery (back)')
                state = _ST_GALLERY
            puzzle.draw(screen)

        pygame.display.flip()


def _shutdown():
    logger.info('Shutdown')
    from utils.image_utils import cleanup_temp_pieces
    cleanup_temp_pieces()
    pygame.quit()
    sys.exit()


if __name__ == '__main__':
    main()
