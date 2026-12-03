import pygame

_BACK_KEYS = {pygame.K_ESCAPE}
_ANDROID_BACK = getattr(pygame, 'K_AC_BACK', None)
if _ANDROID_BACK is not None:
    _BACK_KEYS.add(_ANDROID_BACK)


def is_back_event(event: pygame.event.Event) -> bool:
    return event.type == pygame.KEYDOWN and event.key in _BACK_KEYS


def normalize_android_back(events: list, is_android: bool) -> list:
    if not is_android:
        return events

    back_key = getattr(pygame, 'K_AC_BACK', pygame.K_ESCAPE)
    back_event = pygame.event.Event(pygame.KEYDOWN, key=back_key)
    return [
        back_event if event.type == pygame.QUIT else event
        for event in events
    ]
