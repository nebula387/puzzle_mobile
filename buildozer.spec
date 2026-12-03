[app]
title         = Puzzle Game
package.name  = puzzlegame
package.domain= org.puzzle

source.dir    = .
source.include_patterns = \
    main.py, \
    screens/*.py, \
    utils/*.py, \
    assets/packs/*/*.png, \
    assets/packs/*/*.jpg, \
    assets/packs/*/*.jpeg, \
    assets/packs/*/config.json, \
    assets/packs/*/rewards/*.png, \
    assets/packs/*/rewards/*.jpg, \
    assets/packs/*/rewards/*.jpeg

version        = 1.0
requirements   = python3,pygame,pillow

orientation    = portrait
fullscreen     = 1

android.permissions     = INTERNET
android.api             = 33
android.minapi          = 24
android.ndk             = 25b
android.archs           = arm64-v8a, armeabi-v7a

# Icons (place your own PNG at these paths)
# icon.filename = assets/icon.png
# presplash.filename = assets/presplash.png

[buildozer]
log_level = 2
