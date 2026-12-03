"""Save / load player progress (solved count per pack)."""
import json
import os
import logging

logger = logging.getLogger('progress')
_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'progress.json')


def load() -> dict:
    try:
        with open(_FILE, encoding='utf-8') as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def _save(data: dict) -> None:
    with open(_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def solved_count(pack_name: str) -> int:
    """How many images in this pack have been solved (0 = none)."""
    return load().get(pack_name, 0)


def mark_solved(pack_name: str, total: int, image_index: int) -> int:
    """Mark an image solved without advancing progress for replays."""
    data = load()
    solved = data.get(pack_name, 0)
    new = min(total, max(solved, image_index + 1))
    if new == solved:
        return solved
    data[pack_name] = new
    _save(data)
    logger.info(f'{pack_name}: {new}/{total} solved')
    return new


def reset() -> None:
    """Clear saved progress for every pack."""
    _save({})
    logger.info('Progress reset')
