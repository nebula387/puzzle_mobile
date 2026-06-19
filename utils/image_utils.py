import os
import logging
import tempfile
import shutil
from PIL import Image as PILImage

logger = logging.getLogger('image_utils')
_temp_dir: str | None = None


def _get_temp_dir() -> str:
    global _temp_dir
    if _temp_dir is None:
        _temp_dir = tempfile.mkdtemp(prefix='puzzle_')
        logger.info(f'Temp dir: {_temp_dir}')
    return _temp_dir


def cleanup_temp_pieces() -> None:
    global _temp_dir
    if _temp_dir and os.path.exists(_temp_dir):
        shutil.rmtree(_temp_dir, ignore_errors=True)
        logger.info(f'Cleaned temp dir: {_temp_dir}')
        _temp_dir = None


def prepare_puzzle_pieces(
    image_path: str,
    screen_w: int,
    screen_h: int,
    min_tiles: int = 4,
) -> tuple[int, int, list[str], int]:
    """
    Fill the screen with square tiles.

    Tile size  = shorter_screen_dimension // min_tiles  (min_tiles = 4 → minimum 4 columns).
    Grid cols  = screen_w // tile_px
    Grid rows  = screen_h // tile_px
    Image is scaled to cover the grid and center-cropped; edges are cut off.

    Returns:
        (cols, rows, piece_paths, tile_px)
        piece_paths[row * cols + col] = PNG for the solved tile at (row, col)

    Example: screen 720×1280, min_tiles=4  →  tile_px=180, cols=4, rows=7
    """
    shorter  = min(screen_w, screen_h)
    tile_px  = shorter // min_tiles
    cols     = screen_w  // tile_px
    rows     = screen_h  // tile_px
    target_w = cols * tile_px
    target_h = rows * tile_px

    logger.info(
        f'prepare_puzzle: screen={screen_w}x{screen_h}  '
        f'tile={tile_px}px  grid={cols}x{rows}'
    )

    img = PILImage.open(image_path).convert('RGB')
    iw, ih = img.size

    # Scale so the image covers the full target area (shorter side matches)
    scale = max(target_w / iw, target_h / ih)
    nw, nh = int(iw * scale), int(ih * scale)
    img = img.resize((nw, nh), PILImage.LANCZOS)

    # Center-crop exact target size (crops edges symmetrically)
    left = (nw - target_w) // 2
    top  = (nh - target_h) // 2
    img  = img.crop((left, top, left + target_w, top + target_h))

    temp_dir = _get_temp_dir()
    paths: list[str] = []
    for row in range(rows):
        for col in range(cols):
            x0, y0 = col * tile_px, row * tile_px
            piece = img.crop((x0, y0, x0 + tile_px, y0 + tile_px))
            path  = os.path.join(temp_dir, f'piece_{row}_{col}.png')
            piece.save(path)
            paths.append(path)

    logger.info(f'Saved {len(paths)} pieces')
    return cols, rows, paths, tile_px


def make_thumbnail(image_path: str, size: int = 256) -> str:
    """Center-crop to square, resize to size×size, return cached temp path."""
    img = PILImage.open(image_path).convert('RGB')
    iw, ih = img.size
    sq  = min(iw, ih)
    img = img.crop(((iw - sq) // 2, (ih - sq) // 2,
                    (iw + sq) // 2, (ih + sq) // 2))
    img = img.resize((size, size), PILImage.LANCZOS)
    temp_dir = _get_temp_dir()
    name = os.path.splitext(os.path.basename(image_path))[0]
    path = os.path.join(temp_dir, f'thumb_{name}.png')
    img.save(path)
    return path
