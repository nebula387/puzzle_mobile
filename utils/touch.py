"""
Normalise desktop mouse events and Android finger events into a single
unified touch interface so screens don't need platform-specific code.

Usage:
    from utils.touch import parse_touches

    for ev in events:
        for touch in parse_touches(ev, screen_w, screen_h):
            if touch['type'] == 'down':  ...
            if touch['type'] == 'up':    ...
"""
import pygame


def parse_touches(
    ev: pygame.event.Event,
    screen_w: int,
    screen_h: int,
) -> list[dict]:
    """
    Convert one pygame event into 0–1 normalised touch dicts:
        {'type': 'down'|'up', 'pos': (px_x, px_y)}

    Handles both MOUSEBUTTONDOWN/UP (desktop) and FINGERDOWN/UP (Android).
    """
    out: list[dict] = []

    if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
        out.append({'type': 'down', 'pos': ev.pos})

    elif ev.type == pygame.MOUSEBUTTONUP and ev.button == 1:
        out.append({'type': 'up', 'pos': ev.pos})

    elif ev.type == pygame.FINGERDOWN:
        out.append({
            'type': 'down',
            'pos': (int(ev.x * screen_w), int(ev.y * screen_h)),
        })

    elif ev.type == pygame.FINGERUP:
        out.append({
            'type': 'up',
            'pos': (int(ev.x * screen_w), int(ev.y * screen_h)),
        })

    return out
