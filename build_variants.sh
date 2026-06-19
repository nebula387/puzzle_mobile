#!/usr/bin/env bash
# Build one APK per image pack.
# Run inside WSL/Linux from the project root.
#
# Usage:
#   bash build_variants.sh              # all packs
#   bash build_variants.sh abstract     # single pack

set -e

PACKS_DIR="assets/packs"
MAIN_DIR="assets/main"
HIDDEN_DIR="assets/hidden"
OUT_DIR="bin"
BASE_VERSION="1.0"

# Collect requested packs (default = all sub-dirs of assets/packs/)
if [ $# -gt 0 ]; then
    PACKS=("$@")
else
    PACKS=()
    for d in "$PACKS_DIR"/*/; do
        PACKS+=("$(basename "$d")")
    done
fi

echo "Packs to build: ${PACKS[*]}"
echo ""

mkdir -p "$OUT_DIR"

for PACK in "${PACKS[@]}"; do
    PACK_MAIN="$PACKS_DIR/$PACK/main"
    PACK_HIDDEN="$PACKS_DIR/$PACK/hidden"

    if [ ! -d "$PACK_MAIN" ]; then
        echo "SKIP $PACK — $PACK_MAIN not found"
        continue
    fi

    echo "========================================="
    echo "Building pack: $PACK"
    echo "========================================="

    # 1. Swap in this pack's images
    rm -f "$MAIN_DIR"/*.png "$MAIN_DIR"/*.jpg
    rm -f "$HIDDEN_DIR"/*.png "$HIDDEN_DIR"/*.jpg
    cp "$PACK_MAIN"/* "$MAIN_DIR"/
    [ -d "$PACK_HIDDEN" ] && cp "$PACK_HIDDEN"/* "$HIDDEN_DIR"/

    # 2. Patch buildozer.spec — version and package name
    sed -i "s/^version\s*=.*/version = $BASE_VERSION-$PACK/"         buildozer.spec
    sed -i "s/^package\.name\s*=.*/package.name = puzzlegame_$PACK/" buildozer.spec
    sed -i "s/^title\s*=.*/title = Puzzle – $PACK/"                  buildozer.spec

    # 3. Build debug APK  (use 'android release' for Play Store)
    buildozer android debug

    # 4. Rename output
    APK=$(ls bin/*.apk 2>/dev/null | head -1)
    if [ -n "$APK" ]; then
        DEST="$OUT_DIR/puzzle_${PACK}_v${BASE_VERSION}.apk"
        mv "$APK" "$DEST"
        echo "-> $DEST"
    else
        echo "WARNING: no APK produced for $PACK"
    fi

    echo ""
done

# Restore default state (first pack, or abstract if exists)
DEFAULT="abstract"
[ -d "$PACKS_DIR/$DEFAULT/main" ] && {
    cp "$PACKS_DIR/$DEFAULT/main"/*   "$MAIN_DIR"/
    cp "$PACKS_DIR/$DEFAULT/hidden"/* "$HIDDEN_DIR"/
    git checkout -- buildozer.spec 2>/dev/null || true
    echo "Restored default pack: $DEFAULT"
}

echo "Done. APKs in $OUT_DIR/"
