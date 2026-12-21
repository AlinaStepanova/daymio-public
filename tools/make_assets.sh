#!/usr/bin/env bash
# Regenerates fonts, screenshots and icons from the app repo. Usage: tools/make_assets.sh <path-to-my_days>
set -euo pipefail

APP="${1:?usage: make_assets.sh <path-to-my_days>}"
SITE="$(cd "$(dirname "$0")/.." && pwd)"

mkdir -p "$SITE/assets/fonts" "$SITE/assets/icons"

# fonttools lives in a throwaway venv so nothing is installed globally
VENV="$(mktemp -d)"
trap 'rm -rf "$VENV"' EXIT
python3 -m venv "$VENV"
"$VENV/bin/pip" install --quiet fonttools brotli

subset_font() {
  local source_name="$1" output_name="$2"
  "$VENV/bin/pyftsubset" "$APP/assets/fonts/Inter/static/Inter_18pt-$source_name.ttf" \
    --flavor=woff2 --layout-features='kern,liga,calt' \
    --unicodes='U+0000-00FF,U+2013-2014,U+2018-201D,U+2022,U+2026' \
    --output-file="$SITE/assets/fonts/$output_name.woff2"
}
subset_font Regular inter-400
subset_font SemiBold inter-600
subset_font Bold inter-700
subset_font BoldItalic inter-700-italic
# Cyrillic, Regular only (the language names); browsers download it only for pages that show Cyrillic
"$VENV/bin/pyftsubset" "$APP/assets/fonts/Inter/static/Inter_18pt-Regular.ttf" \
  --flavor=woff2 --layout-features='kern,liga,calt' \
  --unicodes='U+0400-045F,U+0490-0491' \
  --output-file="$SITE/assets/fonts/inter-400-cyrillic.woff2"
cp "$APP/assets/fonts/Inter/OFL.txt" "$SITE/assets/fonts/OFL.txt"

# 520 px wide is 2x the largest display width of the phone mockups
for theme in light dark; do
  mkdir -p "$SITE/assets/img/screens/$theme"
  for name in year month log month-stats year-stats notes; do
    cwebp -quiet -q 82 -resize 520 0 \
      "$APP/docs/screenshots/$theme/$name.png" \
      -o "$SITE/assets/img/screens/$theme/$name.webp"
  done
done

sips -z 32 32 "$APP/assets/icons/app_icon.png" --out "$SITE/assets/icons/favicon-32.png" >/dev/null
sips -z 180 180 "$APP/assets/icons/app_icon.png" --out "$SITE/assets/icons/apple-touch-icon.png" >/dev/null
