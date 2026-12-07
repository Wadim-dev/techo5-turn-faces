# Faces for TECHO5

A [TECHO5](https://github.com/HuskerMinion/techo5) add-on that gives the device a face for its voice
turns. It looks at you while it listens, looks away while Home Assistant thinks, moves its mouth with
the voice while it answers, smiles when it has, and is sorry when it could not.

There are **58 faces**: people, animals, spooky ones, sky and weather, computers and machines, and
lights with no face at all (bars, a wave, an LED ring, a scanner). Each can be laid over the device's own turn screens, so you keep Rainbow, the cue light or the
captions and get a face with them, or stand on a page of its own. A backdrop, another color, the
speed and the look of the words are settings.

![The 58 faces](docs/faces.png)

![Some faces in each phase of a turn](docs/phases.png)

![Over Rainbow on a Show 8](docs/rainbow.png)

[Deutsch](#deutsch)

## What you need

- An Echo Show or Echo Spot running TECHO5.
- **v1.6.65 or newer** to lay the face over the page (Rainbow, cue light, captions, the page alone),
  to place it freely, to hide the words and to style them.
- On v1.6.63 and v1.6.64 the add-on still works: the face is drawn on a page of its own, beside or
  above the words. The face, its backdrop, its colors and its speed work there too; the settings
  about the page and the words are ignored.
- An Echo Dot has no screen, so there is nothing for it here.

## Install

On the device's setup page open **Add-ons**, install **Faces**, then choose **Faces** as the
**Turn screen** (in Home Assistant or on the device).

## Settings

On the setup page, on the add-on's card:

| Setting | Choices | Left empty |
| --- | --- | --- |
| **Face: people, animals, creatures** | 31 faces | Big face |
| **Face: sky, machines, lights** | None, or one of 27 faces; a face picked here wins | None |
| **Another face by itself** | Never, Every hour, Every day | Never |
| **Drawn over** | Rainbow, Cue and captions, Cue light, The page alone, A page of its own | Rainbow |
| **Place** | Beside the words, Above the words, Top left, Top right, Bottom left, Bottom right, Middle | Beside the words |
| **Size in a corner or the middle** | 10 to 100 percent of the screen's shorter side | 40 |
| **Shade behind the face** | 0 to 100 percent | 60 |
| **Backdrop behind the face** | None, Soft glow, Disc, Tile, Ring, Stars, Sunset, Grid | None |
| **Backdrop color** | Night, Blue, Violet, Green, Red, Amber, White | Night |
| **Turn the face's colors** | 0 to 330 degrees round the color wheel | 0, as drawn |
| **Speed** | Slow, Normal, Fast | Normal |
| **The words** | Shown, Bold, Hidden | Shown |
| **Phase name with the words** | None, Above the words, Below the words | None |
| **Color of what was heard**, **Color of the answer** | As the device draws them, White, Sky, Mint, Amber, Rose, Violet | the device's own |
| **Font** | the name of a font you installed on the setup page | the device's own |

- There are two **Face** lists because a list on the setup page holds 32 choices at most. To go back
  to a face of the first list, set the second to *None, use the first list*.
- **Drawn over** picks what stays on the screen with the face. *Rainbow*, *Cue and captions* and
  *Cue light* are the device's own turn screens, drawn as always. *The page alone* shows the face
  over the clock, photo or dashboard with no words of the device's. *A page of its own* is the face
  on a plain ground, as on older versions.
- A device that has no Rainbow (the Spot) draws the face on a page of its own when Rainbow is chosen.
  Pick *Cue and captions* there to keep the page.
- **Size** only applies to the corners and the middle. In the middle, a large face covers Rainbow's
  card; that is your choice to make.
- **Shade** darkens a soft oval behind the face so it stays readable over a bright photo.
- A **backdrop** is drawn inside the face's own square, behind the face, which is made a little
  smaller for it. It is the way to give the face a ground of its own over a photo or a dashboard.
  *White* is the one light ground, for the faces drawn in dark colors.
- **Turn the face's colors** moves every color of the face round the color wheel and keeps how light
  it is: a blue octopus, a green flame.
- **Another face by itself** puts a face picked at random every hour or every day. The face you chose
  is the one the add-on comes back to after a restart.
- The lights (Bars, Wave, LED ring, Scanner, Dots, Aurora, Pulse, Spiral, Fireflies) have no eyes or
  mouth: they show the phase by their color and movement, and swell with the voice.
- The settings about the words (phase name, colors, bold, font) are the device's to draw; they need
  v1.6.65 or newer, and the font must be installed on the setup page first.
- The device's light that it is listening always stays on top. No setting hides it.

![Backdrops, their colors, and a face's colors turned](docs/backdrops.png)

![Other layouts](docs/layouts.png)

## Home Assistant

The add-on adds four entities, so an automation can change the look, for example a pumpkin in
October or the moon after sunset:

- **Face** and **Face, second list**, two selects with the faces of the two lists; the one whose
  list the face is not in shows *In the other list*;
- **Backdrop**, a select with every backdrop;
- **Next face**, a button that goes on to the next face, through both lists.

What is picked there stays until that setting is saved as something else on the setup page.

Changing the face, its backdrop or its colors takes about five seconds, in which a turn looks Classic.

## What it does on the device

- It sends the pictures of one face (40 to 45 PNGs, 256 by 256) and their order to the device once
  after connecting, then waits. The device draws the turns itself. A backdrop and turned colors are
  worked into those pictures on the device before they are sent; nothing is downloaded.
- It never hears or sees what is said, opens no ports, and sends nothing anywhere.
- It writes one small file (`face.json`, under 200 bytes) to its state folder, and only when the face
  or backdrop chosen changes. A face put by **Another face by itself** is not written.

## Build and test

```
go test ./...
bash scripts/fake-device-check.sh
```

The check builds TECHO5's fake device from the commit `go.mod` pins, runs the add-on against it
through every face, a backdrop and several layouts, and leaves the drawn phases in `fake-device/`. Releases are
built by the release workflow when `addon.json` on `main` names a version that has no release yet,
with `SHA256SUMS` and a build provenance attestation.

To add a face, put its frames in `faces/<folder>/` (`listen_N`, `think_N`, `reply_N`, `mouth_N`,
`done_N`, `failed_N`, at most 12 MB decoded together, which is 45 frames at 256 by 256), add it to
`Faces` in `look.go` and to both option lists in `addon.json` (a select holds at most 32). `go test`
checks the three agree and that the face fits. The quickest way to a new face is a function in
`scripts/more_faces.py`: it gets the moves of every frame (where the eyes look, how open they are,
the mouth, the mood) and draws the face for them.

## Thanks

To HuskerMinion for TECHO5, for the turn add-on API, and for taking `over`, `at` and `shade` into it.

## License

MIT, the face art included: all of it is the author's own, drawn by code that is in this repository,
and shared under the same license. Nothing is taken from or modeled on a real person or an existing
character, and no AI-generated pictures are shipped.

- **Cat** and **Pixel robot** are drawn by `scripts/faces.py` (`python3 scripts/faces.py OUT`, needs
  Pillow), which gives the shipped frames pixel for pixel.
- The 55 faces added since are drawn by `scripts/more_faces.py` (`python3 scripts/more_faces.py
  OUT`, needs Pillow) from plain shapes: circles, lines and polygons, a few lines of code each.
- The backdrops are drawn by `dress.go` on the device.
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
| **Face: people, animals, creatures** | 31 Gesichter: Menschen, Tiere, Wesen | Big face |
| **Face: sky, machines, lights** | keins oder eines von 27: Himmel, Maschinen, Lichter; hat Vorrang | keins |
| **Another face by itself** (Gesicht wechselt von selbst) | nie, stündlich, täglich | nie |
| **Drawn over** (Untergrund) | Rainbow, Cue and captions, Cue light, The page alone, A page of its own | Rainbow |
| **Place** (Platz) | neben oder über dem Text, eine der vier Ecken, Mitte | neben dem Text |
| **Size** (Größe in Ecke oder Mitte) | 10 bis 100 Prozent der kürzeren Bildschirmseite | 40 |
| **Shade** (Schatten hinter dem Gesicht) | 0 bis 100 Prozent | 60 |
| **Backdrop** (Hintergrund hinter dem Gesicht) | keiner, Schein, Scheibe, Kachel, Ring, Sterne, Sonnenuntergang, Gitter | keiner |
| **Backdrop color** (Farbe des Hintergrunds) | Nacht, Blau, Violett, Grün, Rot, Bernstein, Weiß | Nacht |
| **Turn the face's colors** (Farbton des Gesichts drehen) | 0 bis 330 Grad | 0 |
| **Speed** (Tempo) | langsam, normal, schnell | normal |
| **The words** (Text) | anzeigen, fett, ausblenden | anzeigen |
| **Phase name with the words** (Überschrift: Zuhören, Denken, Antworten) | keine, über oder unter dem Text | keine |
| **Color of what was heard / of the answer** (Textfarben) | wie das Gerät, Weiß, Himmelblau, Mint, Bernstein, Rosa, Violett | wie das Gerät |
| **Font** (Schrift) | Name einer auf der Setup-Seite installierten Schrift | Schrift des Geräts |

Es gibt zwei Gesichter-Listen, weil eine Liste auf der Setup-Seite höchstens 32 Einträge fasst. Die
Lichter (Bars, Wave, LED ring, Scanner und weitere) haben kein Gesicht: Sie zeigen die Phase über
Farbe und Bewegung und schwellen mit der Stimme an.

In Home Assistant gibt es zusätzlich zwei Auswahlen **Face**, die Auswahl **Backdrop** und den Knopf
**Next face**, mit denen eine Automation das Aussehen wechseln kann. Ein Wechsel dauert etwa fünf
Sekunden.

Die Einstellungen zum Text (Überschrift, Farben, fett, Schrift) brauchen v1.6.65 oder neuer.

Das Add-on hört und sieht nichts von dem, was gesagt wird, öffnet keine Ports und sendet nichts.
