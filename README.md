# Faces for TECHO5

A [TECHO5](https://github.com/HuskerMinion/techo5) add-on that gives the device a face for its voice
turns. It looks at you while it listens, looks away while Home Assistant thinks, moves its mouth with
the voice while it answers, smiles when it has, and is sorry when it could not.

The face can be laid over the device's own turn screens, so you keep Rainbow, the cue light or the
captions and get a face with them, or it can stand on a page of its own.

![The faces in each phase of a turn](docs/faces.png)

![Over Rainbow on a Show 8](docs/rainbow.png)

[Deutsch](#deutsch)

## What you need

- An Echo Show or Echo Spot running TECHO5.
- **v1.6.65 or newer** to lay the face over the page (Rainbow, cue light, captions, the page alone),
  to place it freely and to hide the words.
- On v1.6.63 and v1.6.64 the add-on still works: the face is drawn on a page of its own, beside or
  above the words. The other settings are ignored there.
- An Echo Dot has no screen, so there is nothing for it here.

## Install

On the device's setup page open **Add-ons**, install **Faces**, then choose **Faces** as the
**Turn screen** (in Home Assistant or on the device).

## Settings

On the setup page, on the add-on's card:

| Setting | Choices | Left empty |
| --- | --- | --- |
| **Face** | Big face, Cat, Pixel robot | Big face |
| **Drawn over** | Rainbow, Cue and captions, Cue light, The page alone, A page of its own | Rainbow |
| **Place** | Beside the words, Above the words, Top left, Top right, Bottom left, Bottom right, Middle | Beside the words |
| **Size in a corner or the middle** | 10 to 100 percent of the screen's shorter side | 40 |
| **Shade behind the face** | 0 to 100 percent | 60 |
| **Show the words** | on or off | on |

- **Drawn over** picks what stays on the screen with the face. *Rainbow*, *Cue and captions* and
  *Cue light* are the device's own turn screens, drawn as always. *The page alone* shows the face
  over the clock, photo or dashboard with no words of the device's. *A page of its own* is the face
  on a plain ground, as on older versions.
- A device that has no Rainbow (the Spot) draws the face on a page of its own when Rainbow is chosen.
  Pick *Cue and captions* there to keep the page.
- **Size** only applies to the corners and the middle. In the middle, a large face covers Rainbow's
  card; that is your choice to make.
- **Shade** darkens a soft oval behind the face so it stays readable over a bright photo.
- The device's light that it is listening always stays on top. No setting hides it.

![Other layouts](docs/layouts.png)

## Home Assistant

The add-on adds a select, **Face** (`select.<device>_addon_techo5_turn_faces_face`), so an automation
can change the face, for example a cat for the children's room in the evening. A face picked there
stays until the **Face** setting on the setup page is saved as another one.

Changing the face takes about five seconds, in which a turn looks Classic.

## What it does on the device

- It sends the pictures of one face (40 to 45 PNGs, 256 by 256) and their order to the device once
  after connecting, then waits. The device draws the turns itself.
- It never hears or sees what is said, opens no ports, and sends nothing anywhere.
- It writes one small file (`face.json`, under 100 bytes) to its state folder, and only when the face
  chosen changes.

## Build and test

```
go test ./...
bash scripts/fake-device-check.sh
```

The check builds TECHO5's fake device from the commit `go.mod` pins, runs the add-on against it
through every face and several layouts, and leaves the drawn phases in `fake-device/`. Releases are
built by the release workflow when `addon.json` on `main` names a version that has no release yet,
with `SHA256SUMS` and a build provenance attestation.

To add a face, put its frames in `faces/<folder>/` (`listen_N`, `think_N`, `reply_N`, `mouth_N`,
`done_N`, `failed_N`, at most 12 MB decoded together, which is 45 frames at 256 by 256), add it to
`Faces` in `look.go` and to both option lists in `addon.json`. `go test` checks the three agree and
that the face fits.

## Thanks

To HuskerMinion for TECHO5, for the turn add-on API, and for taking `over`, `at` and `shade` into it.

## License

MIT, the face art included: all of it is the author's own, drawn by code that is in this repository,
and shared under the same license. Nothing is taken from or modeled on a real person or an existing
character, and no AI-generated pictures are shipped.

- **Cat** and **Pixel robot** are drawn by `scripts/faces.py` (`python3 scripts/faces.py OUT`, needs
  Pillow), which gives the shipped frames pixel for pixel.
- **Big face** is the output of the renderer the author wrote for TECHO5 in
  [HuskerMinion/techo5#854](https://github.com/HuskerMinion/techo5/pull/854); the renderer and the
  test that writes the frames are in `scripts/_bigface/`, with how to run them.

---

## Deutsch

Ein Add-on für [TECHO5](https://github.com/HuskerMinion/techo5), das dem Gerät beim Sprechen ein
Gesicht gibt: Es schaut dich beim Zuhören an, schaut beim Nachdenken weg, bewegt den Mund mit der
Stimme, lächelt nach der Antwort und ist traurig, wenn es nicht geklappt hat.

Das Gesicht kann über den eigenen Anzeigen des Geräts liegen (Rainbow, Lichtleiste, Untertitel) oder
auf einer eigenen Seite stehen.

**Voraussetzung:** Echo Show oder Echo Spot mit TECHO5. Ab **v1.6.65** mit allen Einstellungen; auf
v1.6.63 und v1.6.64 erscheint das Gesicht auf einer eigenen Seite.

**Einrichten:** Auf der Setup-Seite unter **Add-ons** *Faces* installieren und danach als
**Turn screen** wählen.

**Einstellungen** (Karte des Add-ons auf der Setup-Seite):

| Einstellung | Auswahl | Ohne Angabe |
| --- | --- | --- |
| **Face** | Big face, Cat, Pixel robot | Big face |
| **Drawn over** (Untergrund) | Rainbow, Cue and captions, Cue light, The page alone, A page of its own | Rainbow |
| **Place** (Platz) | neben oder über dem Text, eine der vier Ecken, Mitte | neben dem Text |
| **Size** (Größe in Ecke oder Mitte) | 10 bis 100 Prozent der kürzeren Bildschirmseite | 40 |
| **Shade** (Schatten hinter dem Gesicht) | 0 bis 100 Prozent | 60 |
| **Show the words** (Text anzeigen) | an oder aus | an |

In Home Assistant gibt es zusätzlich die Auswahl **Face**, mit der eine Automation das Gesicht
wechseln kann. Der Wechsel dauert etwa fünf Sekunden.

Das Add-on hört und sieht nichts von dem, was gesagt wird, öffnet keine Ports und sendet nichts.
