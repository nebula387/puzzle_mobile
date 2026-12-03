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
source.exclude_dirs = venv, venv311

version        = 1.0
requirements   = python3==3.10.20,hostpython3==3.10.20,pygame,pillow

orientation    = portrait
fullscreen     = 1

android.permissions     = INTERNET
android.api             = 36
android.minapi          = 24
android.ndk             = 28c
android.archs           = arm64-v8a, armeabi-v7a
android.extra_manifest_application_arguments = extra_manifest_application_arguments.xml

# Icons (place your own PNG at these paths)
# icon.filename = assets/icon.png
# presplash.filename = assets/presplash.png

[buildozer]
log_level = 2
