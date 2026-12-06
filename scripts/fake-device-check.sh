#!/usr/bin/env bash
# Runs techo5-turn-faces against TECHO5's own fake device (echod/cmd/techo5-addon-fake), built from the
# TECHO5 commit go.mod pins, so the add-on talks to the device's real server code. It checks that each
# face is taken in the layouts the settings offer, that the Face select and the settings change the
# look, and leaves each phase drawn as a Show 8 draws it in fake-device/.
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
# picks the Cat on the Face select; then the setup page saves the Pixel robot in a corner of the page
# alone with no words; then the Cat again on a page of its own; then Home
# Assistant picks the Hologram. After each, keep what the fake drew.
keep() { mkdir -p "fake-device/$1" && cp fake-device/faces-turn-*.png "fake-device/$1/" 2>/dev/null || true; }
(sleep 14; keep big-rainbow
 echo 'entity face "Cat"'; sleep 14; keep cat-rainbow
 echo 'settings {"face": "Pixel robot", "over": "The page alone", "place": "Bottom right", "size": 30, "shade": 80, "words": false}'; sleep 14; keep robot-corner
 echo 'settings {"face": "Cat", "over": "A page of its own", "place": "Above the words"}'; sleep 14; keep cat-own
 echo 'entity face "Hologram"'; sleep 14; keep hologram-own
 echo quit) | "$work/fake" -manifest addon.json -png fake-device/faces.png -size show8 -- "$work/techo5-turn-faces" \
  | grep -v "request turn.frame" | tee fake-device/fake.log

for want in \
  "the turn look is set: beside over rainbow, 45 frames" \
  "sets select.addon_techo5_turn_faces_face to Big face" \
  "the turn look is set: beside over rainbow, 44 frames" \
  "sets select.addon_techo5_turn_faces_face to Cat" \
  "the turn look is set: beside over page, 40 frames" \
  "sets select.addon_techo5_turn_faces_face to Pixel robot" \
  "the turn look is set: above, 44 frames" \
  "sets select.addon_techo5_turn_faces_face to Hologram" \
  "the turn look is set: above, 45 frames"; do
  grep -q "$want" fake-device/fake.log || { echo "FAIL: the fake device never said: $want"; exit 1; }
done
grep -q '"face":"Hologram"' "$HOME/face.json" || { echo "FAIL: the face chosen was not kept"; exit 1; }
if grep -Eq "would draw Classic|could not be drawn|does not decode|refused|bad_request" fake-device/fake.log; then
  echo "FAIL: the fake device refused part of a look"; exit 1
fi
for d in big-rainbow cat-rainbow robot-corner cat-own hologram-own; do
  ls "fake-device/$d"/faces-turn-*.png >/dev/null || { echo "FAIL: no phases drawn for $d"; exit 1; }
done
echo "OK: every face was taken in each layout, and its phases are drawn in fake-device/"
