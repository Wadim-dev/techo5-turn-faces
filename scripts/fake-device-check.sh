#!/usr/bin/env bash
# Runs techo5-turn-faces against TECHO5's own fake device (echod/cmd/techo5-addon-fake), built from the
# TECHO5 commit go.mod pins, so the add-on talks to the device's real server code. It checks that each
# face is taken, that the selects, the Next face button and the settings change the look, and leaves each phase drawn as a Show 8 draws it in fake-device/.
set -euo pipefail
cd "$(dirname "$0")/.."

ver="$(go list -m -f '{{.Version}}' github.com/HuskerMinion/techo5/echod)"
commit="${ver##*-}"
echo "TECHO5 commit from go.mod: $commit"

work="$(mktemp -d)"
# TECHO5_SRC names a TECHO5 checkout already at that commit, to save the clone.
src="${TECHO5_SRC:-}"
if [ -z "$src" ]; then
  src="$work/techo5"
  git clone --quiet --filter=blob:none https://github.com/HuskerMinion/techo5 "$src"
  git -C "$src" checkout --quiet "$commit"
fi
(cd "$src/echod" && go build -o "$work/fake" ./cmd/techo5-addon-fake)

go build -o "$work/techo5-turn-faces" .
rm -rf fake-device && mkdir fake-device

# The add-on's state folder, its home on a device.
export HOME="$work/state" && mkdir -p "$HOME"

# A face is up to 45 frames at ten a second. The Big face over Rainbow first; then Home Assistant
# picks the Owl on the first Face select, a backdrop on the Backdrop select, and presses Next face until
# every face has been put once; then the setup page saves the Pixel robot (from the second list) in a corner of the page
# alone with no words; then the Ghost on a page of its own with everything about the words set, a
# backdrop, its colors turned and played fast. After each, keep what the fake drew.
all_faces() { jq -r '.settings.fields[] | select(.key == "face" or .key == "face2") | .options[]' addon.json | grep -v "^None, "; }
faces="$(all_faces | wc -l)"
keep() { mkdir -p "fake-device/$1" && cp fake-device/faces-turn-*.png "fake-device/$1/" 2>/dev/null || true; }
(sleep 14; keep big-rainbow
 echo 'entity face "Owl"'; sleep 12; keep owl-rainbow
 echo 'entity backdrop "Disc"'; sleep 12; keep owl-disc
 echo 'entity backdrop "None"'; sleep 12
 for n in $(seq 1 "$faces"); do echo 'push next'; sleep 10; keep "next-$n"; done
 echo 'settings {"face2": "Pixel robot", "over": "The page alone", "place": "Bottom right", "size": 30, "shade": 80, "words": "Hidden"}'; sleep 14; keep robot-corner
 echo 'settings {"face": "Ghost", "face2": "None, use the first list", "over": "A page of its own", "place": "Above the words", "heading": "Above the words", "heard_color": "Sky", "reply_color": "Amber", "words": "Bold", "font": "Comic Neue", "speed": "Fast", "backdrop": "Stars", "backdrop_color": "Violet", "hue": 60, "change": "Every hour"}'; sleep 14; keep ghost-own
 echo quit) | "$work/fake" -manifest addon.json -png fake-device/faces.png -size show8 -- "$work/techo5-turn-faces" \
  | grep -v "request turn.frame" | tee fake-device/fake.log

for want in \
  "the turn look is set: beside over rainbow, 45 frames" \
  "sets select.addon_techo5_turn_faces_face to Big face" \
  "the turn look is set: beside over rainbow, 40 frames" \
  "sets select.addon_techo5_turn_faces_face to Owl" \
  "sets select.addon_techo5_turn_faces_backdrop to Disc" \
  "the turn look is set: beside over page, 40 frames" \
  "sets select.addon_techo5_turn_faces_face2 to Pixel robot" \
  "sets select.addon_techo5_turn_faces_face to In the other list" \
  "sets select.addon_techo5_turn_faces_backdrop to Stars" \
  "the turn look is set: above, 40 frames"; do
  grep -q "$want" fake-device/fake.log || { echo "FAIL: the fake device never said: $want"; exit 1; }
done
# Next face went once round the list: every face was put, and taken.
all_faces | while read -r face; do
  grep -Eq "sets select.addon_techo5_turn_faces_face2? to $face\$" fake-device/fake.log || { echo "FAIL: the face $face was never put"; exit 1; }
done
grep -q '"face":"Ghost"' "$HOME/face.json" || { echo "FAIL: the face chosen was not kept"; exit 1; }
if grep -Eq "would draw Classic|could not be drawn|does not decode|refused|bad_request" fake-device/fake.log; then
  echo "FAIL: the fake device refused part of a look"; exit 1
fi
for d in big-rainbow owl-rainbow owl-disc robot-corner ghost-own; do
  ls "fake-device/$d"/faces-turn-*.png >/dev/null || { echo "FAIL: no phases drawn for $d"; exit 1; }
done
echo "OK: every face was taken, in each layout tried, and its phases are drawn in fake-device/"
