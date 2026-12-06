package main

import (
	"bytes"
	"encoding/json"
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
	var names []string
	for _, f := range Faces {
		names = append(names, f.Name)
	}
	options := map[string][]string{}
	for _, f := range m.Settings.Fields {
		options[f.Key] = f.Options
	}
	if !slices.Equal(options[settingFace], names) {
		t.Errorf("the Face setting offers %v, the program has %v", options[settingFace], names)
	}
	if len(m.Entities) != 1 || m.Entities[0].ID != entityFace || !slices.Equal(m.Entities[0].Options, names) {
		t.Errorf("the Face select is %+v, the program has %v", m.Entities, names)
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
	if l.Over != addonapi.TurnOverRainbow || l.Place != addonapi.TurnBeside || l.At != nil || l.Shade != addonapi.DefaultTurnShade || !l.Words {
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
