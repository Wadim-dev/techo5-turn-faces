package main

import (
	"bytes"
	"encoding/json"
	"fmt"
	"image/png"
	"os"
	"slices"
	"testing"

	"github.com/HuskerMinion/techo5/echod/pkg/addonapi"
)

// Every face shipped fits what a device takes for a look: each frame's name, size and bytes, the
// number of frames, and the 12 MB they may take together once decoded.
func TestFacesFit(t *testing.T) {
	for _, f := range Faces {
		pngs, by, err := f.Frames()
		if err != nil {
			t.Fatalf("%s: %v", f.Name, err)
		}
		if len(pngs) > addonapi.MaxTurnFrames {
			t.Errorf("%s has %d frames, more than %d", f.Name, len(pngs), addonapi.MaxTurnFrames)
		}
		var used int
		for name, b := range pngs {
			if len(b) > addonapi.MaxImage {
				t.Errorf("%s: %s is %d bytes", f.Name, name, len(b))
			}
			img, err := png.Decode(bytes.NewReader(b))
			if err != nil {
				t.Fatalf("%s: %s: %v", f.Name, name, err)
			}
			s := img.Bounds().Size()
			if s.X > addonapi.MaxTurnFrameSide || s.Y > addonapi.MaxTurnFrameSide {
				t.Errorf("%s: %s is %d by %d", f.Name, name, s.X, s.Y)
			}
			used += 4 * s.X * s.Y
		}
		if used > addonapi.MaxTurnBudget {
			t.Errorf("%s takes %d bytes decoded, more than %d", f.Name, used, addonapi.MaxTurnBudget)
		}
		// Every layout the settings can ask for gives a pack a device takes, and names only frames
		// the face has.
		for over := range overs {
			for _, place := range []string{"Beside the words", "Above the words", "Top left", "Bottom right", "Middle"} {
				for _, words := range []bool{true, false} {
					l := LayoutFrom(map[string]any{"over": over, "place": place, "size": 30.0, "shade": 80.0, "words": words})
					for _, plain := range []bool{false, true} {
						p := Pack(f, by, l, plain)
						if err := addonapi.ValidTurnPack(&p, func(n string) bool { return pngs[n] != nil }); err != nil {
							t.Errorf("%s over %q at %q (plain %v): %v", f.Name, over, place, plain, err)
						}
						for _, n := range p.Names() {
							if pngs[n] == nil {
								t.Errorf("%s: the pack names %s, which is not shipped", f.Name, n)
							}
						}
						if plain && (p.Over != "" || p.At != nil || p.Shade != nil || p.Words != nil) {
							t.Errorf("%s: the plain pack carries a field an older device refuses: %+v", f.Name, p)
						}
					}
				}
			}
		}
	}
}

// addon.json offers exactly the faces and layouts the program knows, under the same names.
func TestManifestMatches(t *testing.T) {
	b, err := os.ReadFile("addon.json")
	if err != nil {
		t.Fatal(err)
	}
	var m struct {
		Settings struct {
			Fields []struct {
				Key     string   `json:"key"`
				Options []string `json:"options"`
			} `json:"fields"`
		} `json:"settings"`
		Entities []struct {
			ID      string   `json:"id"`
			Options []string `json:"options"`
		} `json:"entities"`
	}
	if err := json.Unmarshal(b, &m); err != nil {
		t.Fatal(err)
	}
	options := map[string][]string{}
	for _, f := range m.Settings.Fields {
		options[f.Key] = f.Options
	}
	first, second := ListNames(false), ListNames(true)
	if len(first)+len(second) != len(Faces) || len(first) == 0 || len(second) == 0 {
		t.Fatalf("the lists hold %d and %d of %d faces", len(first), len(second), len(Faces))
	}
	if !slices.Equal(options["face"], first) {
		t.Errorf("the first Face setting offers %v, the program has %v", options["face"], first)
	}
	if !slices.Equal(options["face2"], append([]string{firstList}, second...)) {
		t.Errorf("the second Face setting offers %v, the program has %v", options["face2"], second)
	}
	if len(m.Entities) != 4 || m.Entities[0].ID != entityFace || !slices.Equal(m.Entities[0].Options, append([]string{otherList}, first...)) ||
		m.Entities[1].ID != entityFace2 || !slices.Equal(m.Entities[1].Options, append([]string{otherList}, second...)) {
		t.Errorf("the Face selects are %+v", m.Entities)
	} else if m.Entities[2].ID != entityBackdrop || !slices.Equal(m.Entities[2].Options, Backdrops) || m.Entities[3].ID != entityNext {
		t.Errorf("the Backdrop select and the Next face button are %+v", m.Entities[2:])
	}
	for key, o := range options {
		if len(o) > addonapi.MaxOptions {
			t.Errorf("%s offers %d choices, more than a list holds", key, len(o))
		}
	}
	if !slices.Equal(options[settingBackdrop], Backdrops) {
		t.Errorf("the Backdrop setting offers %v, the program has %v", options[settingBackdrop], Backdrops)
	}
	var colors, words []string
	for _, c := range BackColors {
		colors = append(colors, c.Name)
	}
	for _, c := range WordColors {
		words = append(words, c.Name)
	}
	if !slices.Equal(options["backdrop_color"], colors) {
		t.Errorf("the backdrop's colors are %v, the program has %v", options["backdrop_color"], colors)
	}
	if !slices.Equal(options["heard_color"], words) || !slices.Equal(options["reply_color"], words) {
		t.Errorf("the words' colors are %v and %v, the program has %v", options["heard_color"], options["reply_color"], words)
	}
	for key, known := range map[string]int{"speed": len(speeds), "heading": len(headings), settingChange: len(changes)} {
		if len(options[key]) != known {
			t.Errorf("addon.json offers %d choices for %s, the program knows %d", len(options[key]), key, known)
		}
	}
	for _, o := range options["speed"] {
		if _, ok := speeds[o]; !ok {
			t.Errorf("the speed %q is not known", o)
		}
	}
	for _, o := range options["heading"] {
		if _, ok := headings[o]; !ok {
			t.Errorf("the heading %q is not known", o)
		}
	}
	for _, o := range options[settingChange] {
		if _, ok := changes[o]; !ok {
			t.Errorf("the change %q is not known", o)
		}
	}
	for _, o := range options["over"] {
		if _, ok := overs[o]; !ok {
			t.Errorf("addon.json offers %q to draw over, which the program does not know", o)
		}
	}
	if len(options["over"]) != len(overs) {
		t.Errorf("addon.json offers %d choices to draw over, the program knows %d", len(options["over"]), len(overs))
	}
	for _, o := range options["place"] {
		if _, ok := corners[o]; !ok && o != "Beside the words" && o != "Above the words" {
			t.Errorf("addon.json offers the place %q, which the program does not know", o)
		}
	}
	if len(options["place"]) != len(corners)+2 {
		t.Errorf("addon.json offers %d places, the program knows %d", len(options["place"]), len(corners)+2)
	}
}

// With nothing set the face is over Rainbow, beside the words, shaded, with the words.
func TestLayoutDefaults(t *testing.T) {
	l := LayoutFrom(nil)
	if l.Over != addonapi.TurnOverRainbow || l.Place != addonapi.TurnBeside || l.At != nil || l.Shade != addonapi.DefaultTurnShade || !l.Words ||
		l.Speed != 1 || !l.Dress.none() || l.Dress.Hue != 0 || l.Heading != "" || l.Heard != "" || l.Font != "" {
		t.Errorf("defaults are %+v", l)
	}
	l = LayoutFrom(map[string]any{"over": "A page of its own", "place": "Top right", "size": 500.0, "shade": -3.0})
	if l.Over != "" || l.At == nil || l.At.X != 1 || l.At.Y != 0 || l.At.Size != 0.4 || l.Shade != addonapi.DefaultTurnShade {
		t.Errorf("out of range values gave %+v at %+v", l, l.At)
	}
}

// A face picked in Home Assistant is the one shown on the next start, until the Face setting is
// saved as another.
func TestStartFace(t *testing.T) {
	if f := StartFace("Cat", Chosen{}, false); f.Name != "Cat" {
		t.Errorf("nothing kept: %s", f.Name)
	}
	if f := StartFace("Cat", Chosen{Face: "Pixel robot", Setting: "Cat"}, true); f.Name != "Pixel robot" {
		t.Errorf("a pick with the setting as it was: %s", f.Name)
	}
	if f := StartFace("Big face", Chosen{Face: "Pixel robot", Setting: "Cat"}, true); f.Name != "Big face" {
		t.Errorf("the setting saved since: %s", f.Name)
	}
	if f := StartFace("", Chosen{}, false); f.Name != Faces[0].Name {
		t.Errorf("nothing set: %s", f.Name)
	}
	// The second list wins when it names a face; a face saved by 0.1 in the first is still found.
	if f := SettingFace(map[string]any{"face": "Cat", "face2": "Radar"}); f.Name != "Radar" {
		t.Errorf("both lists set: %s", f.Name)
	}
	if f := SettingFace(map[string]any{"face": "Cat", "face2": firstList}); f.Name != "Cat" {
		t.Errorf("the second list on none: %s", f.Name)
	}
	if f := SettingFace(map[string]any{"face": "Pixel robot"}); f.Name != "Pixel robot" {
		t.Errorf("a face of 0.1 now in the second list: %s", f.Name)
	}
}

// The choice is kept in the state folder the device names, and in the home folder where it names none.
func TestChosenPath(t *testing.T) {
	t.Setenv("HOME", "/home/x")
	t.Setenv("TECHO5_ADDON_STATE", "/data/state")
	if p := chosenPath(); p != "/data/state/face.json" {
		t.Errorf("with the state folder named: %s", p)
	}
	t.Setenv("TECHO5_ADDON_STATE", "")
	if p := chosenPath(); p != "/home/x/face.json" {
		t.Errorf("with only a home: %s", p)
	}
	t.Setenv("HOME", "")
	if p := chosenPath(); p != "" {
		t.Errorf("with neither: %s", p)
	}
}

// Every backdrop in every color, and the colors turned, give pictures a device takes: the same names,
// the same size, each under the size a frame may have.
func TestDressedFits(t *testing.T) {
	for fi, name := range []string{"Big face", "Pixel robot", "Ghost", "Television", "Aurora", "Wizard"} {
		f, ok := FaceNamed(name)
		if !ok {
			t.Fatalf("no face %s", name)
		}
		pngs, by, err := f.Frames()
		if err != nil {
			t.Fatal(err)
		}
		for i, back := range Backdrops {
			// Each face on each backdrop, the colors taking turns.
			for _, c := range BackColors[(i+fi)%len(BackColors) : (i+fi)%len(BackColors)+1] {
				out, err := Dressed(pngs, by["mouth"], Dress{Backdrop: back, Color: c.Name, Hue: 90})
				if err != nil {
					t.Fatalf("%s on %s: %v", name, back, err)
				}
				if len(out) != len(pngs) {
					t.Fatalf("%s on %s: %d frames of %d", name, back, len(out), len(pngs))
				}
				for n, b := range out {
					if len(b) > addonapi.MaxImage {
						t.Errorf("%s on %s %s: %s is %d bytes", name, back, c.Name, n, len(b))
					}
					img, err := png.Decode(bytes.NewReader(b))
					if err != nil {
						t.Fatalf("%s on %s: %s: %v", name, back, n, err)
					}
					if s := img.Bounds().Size(); s.X != backSide || s.Y != backSide {
						t.Errorf("%s on %s: %s is %d by %d", name, back, n, s.X, s.Y)
					}
				}
			}
		}
	}
	// Nothing asked for is the pictures as shipped.
	f := Faces[0]
	pngs, by, _ := f.Frames()
	out, _ := Dressed(pngs, by["mouth"], Dress{Backdrop: "None"})
	for n := range pngs {
		if &out[n][0] != &pngs[n][0] {
			t.Fatalf("%s was drawn again with nothing to do", n)
		}
	}
}

// A backdrop is behind the face and not over the mouth: a loud frame stays clear where it was.
func TestBackdropLeavesTheMouthClear(t *testing.T) {
	f, _ := FaceNamed("Cat")
	pngs, by, _ := f.Frames()
	out, err := Dressed(pngs, by["mouth"], Dress{Backdrop: "Disc", Color: "Blue"})
	if err != nil {
		t.Fatal(err)
	}
	corner := func(b []byte) uint32 {
		img, _ := png.Decode(bytes.NewReader(b))
		_, _, _, a := img.At(backSide/2, 20).RGBA()
		return a
	}
	if corner(out["mouth_0"]) != 0 {
		t.Error("the backdrop was drawn into a loud frame")
	}
	if corner(out["listen_0"]) == 0 {
		t.Error("the backdrop is not behind the face")
	}
}

// The words' styles are in the pack a newer device gets, and never in the plain one.
func TestPackWords(t *testing.T) {
	f := Faces[0]
	pngs, by, _ := f.Frames()
	l := LayoutFrom(map[string]any{"heading": "Below the words", "heard_color": "Sky", "reply_color": "Amber", "words": "Bold",
		"font": " Comic Neue ", "speed": "Fast", "backdrop": "Stars", "backdrop_color": "Violet", "hue": 120.0})
	if l.Dress != (Dress{"Stars", "Violet", 120}) || l.Speed != 1.6 {
		t.Errorf("the layout is %+v", l)
	}
	p := Pack(f, by, l, false)
	if err := addonapi.ValidTurnPack(&p, func(n string) bool { return pngs[n] != nil }); err != nil {
		t.Fatal(err)
	}
	if p.Heading == nil || p.Heading.Position != addonapi.TurnHeadingBelow || p.Words == nil || p.Words.HeardColor != "#8ecae6" ||
		p.Words.ReplyColor != "#ffd166" || p.Words.Weight != addonapi.TurnWeightBold || p.Font != "Comic Neue" {
		t.Errorf("the pack is %+v", p)
	}
	if got := p.Phases[addonapi.TurnListening].FPS; got != 13 {
		t.Errorf("fast listening plays at %d", got)
	}
	plain := Pack(f, by, l, true)
	if plain.Heading != nil || plain.Words != nil || plain.Font != "" || plain.FPS != 0 {
		t.Errorf("the plain pack carries a field an older device refuses: %+v", plain)
	}
	// The box of 0.1 is still read, and hidden words leave nothing to style.
	if old := LayoutFrom(map[string]any{"words": false}); old.Words || old.Bold {
		t.Errorf("the old box gave %+v", old)
	}
	l.Words = false
	if p := Pack(f, by, l, false); p.Words == nil || !p.Words.None || p.Heading != nil || p.Font != "" {
		t.Errorf("without words the pack is %+v", p)
	}
}

// The next face goes round the list, and a backdrop picked in Home Assistant stays until its setting
// is saved as another.
func TestNextAndBackdrop(t *testing.T) {
	if f := NextFace(Faces[len(Faces)-1]); f.Name != Faces[0].Name {
		t.Errorf("after the last face comes %s", f.Name)
	}
	if f := NextFace(Faces[0]); f.Name != Faces[1].Name {
		t.Errorf("after the first face comes %s", f.Name)
	}
	if b := StartBackdrop("None", Chosen{Backdrop: "Disc", BackdropSetting: "None"}, true); b != "Disc" {
		t.Errorf("a pick with the setting as it was: %s", b)
	}
	if b := StartBackdrop("Tile", Chosen{Backdrop: "Disc", BackdropSetting: "None"}, true); b != "Tile" {
		t.Errorf("the setting saved since: %s", b)
	}
}

// With FACES_PREVIEW naming a folder, the backdrops and the turned colors are written there as
// pictures, for the README: go test -run Preview.
func TestPreview(t *testing.T) {
	dir := os.Getenv("FACES_PREVIEW")
	if dir == "" {
		t.Skip("FACES_PREVIEW is not set")
	}
	write := func(file string, f Face, d Dress) {
		pngs, by, _ := f.Frames()
		out, err := Dressed(pngs, by["mouth"], d)
		if err != nil {
			t.Fatal(err)
		}
		if err := os.WriteFile(dir+"/"+file+".png", out["listen_0"], 0o644); err != nil {
			t.Fatal(err)
		}
	}
	for i, back := range Backdrops {
		f := Faces[(i*7+3)%len(Faces)]
		write("back-"+back, f, Dress{Backdrop: back, Color: BackColors[i%len(BackColors)].Name})
	}
	for i, c := range BackColors {
		write("color-"+c.Name, Faces[16+i*5], Dress{Backdrop: "Disc", Color: c.Name})
	}
	for _, hue := range []int{0, 60, 120, 180, 240, 300} {
		write(fmt.Sprintf("hue-%03d", hue), Faces[23], Dress{Hue: hue})
	}
}
