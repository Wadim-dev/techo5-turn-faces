package main

import (
	"embed"
	"fmt"
	"io/fs"
	"math"
	"slices"
	"sort"
	"strings"

	"github.com/HuskerMinion/techo5/echod/pkg/addonapi"
)

// The faces are drawn ahead and shipped inside the program: 256 by 256 PNGs with nothing round the
// face, so whatever they do not cover is the page. A face is at most 45 frames, which is what the
// device's 12 MB for a look holds at that size. scripts/ draws every one of them.
//
//go:embed faces/*/*.png
var shipped embed.FS

// Face is one face: the name the owner picks it by, the folder its frames are in, and which of the two
// lists it is offered in (a list on the setup page holds at most 32).
type Face struct {
	Name string
	dir  string
	// How fast its frames play, a second: while it listens and thinks, while it answers, and the
	// runs played once at the end of a turn.
	loop, reply, end int
	// Second: the face is in the second list (sky, machines, lights), not the first (people,
	// animals, creatures).
	Second bool
}

// Faces are the faces offered, the first the one used when nothing is chosen. addon.json lists the
// same names, in the same order, in its two Face settings and its two Face selects.
var Faces = []Face{
	{"Big face", "big", 8, 6, 8, false},
	{"Sketch", "sketch", 8, 6, 8, false},
	{"Eye", "cyclops", 8, 6, 8, false},
	{"Woman", "woman", 8, 6, 8, false},
	{"Man", "man", 8, 6, 8, false},
	{"Girl", "girl", 8, 6, 8, false},
	{"Boy", "boy", 8, 6, 8, false},
	{"Grandma", "grandma", 8, 6, 8, false},
	{"Grandpa", "grandpa", 8, 6, 8, false},
	{"Baby", "baby", 8, 6, 8, false},
	{"Chef", "chef", 8, 6, 8, false},
	{"Pirate", "pirate", 8, 6, 8, false},
	{"Wizard", "wizard", 8, 6, 8, false},
	{"Astronaut", "astronaut", 8, 6, 8, false},
	{"Ninja", "ninja", 8, 6, 8, false},
	{"Cat", "cat", 8, 6, 8, false},
	{"Dog", "dog", 8, 6, 8, false},
	{"Owl", "owl", 8, 6, 8, false},
	{"Fox", "fox", 8, 6, 8, false},
	{"Panda", "panda", 8, 6, 8, false},
	{"Frog", "frog", 8, 6, 8, false},
	{"Bunny", "bunny", 8, 6, 8, false},
	{"Penguin", "penguin", 8, 6, 8, false},
	{"Octopus", "octopus", 8, 6, 8, false},
	{"Ghost", "ghost", 8, 6, 8, false},
	{"Alien", "alien", 8, 6, 8, false},
	{"Skull", "skull", 8, 6, 8, false},
	{"Pumpkin", "pumpkin", 8, 6, 8, false},
	{"Monster", "monster", 8, 6, 8, false},
	{"Blob", "blob", 8, 6, 8, false},
	{"Snowman", "snowman", 8, 6, 8, false},
	{"Sun", "sun", 8, 6, 8, true},
	{"Moon", "moon", 8, 6, 8, true},
	{"Cloud", "cloud", 8, 6, 8, true},
	{"Flame", "flame", 8, 6, 8, true},
	{"Planet", "planet", 8, 6, 8, true},
	{"Pixel robot", "robot", 8, 6, 8, true},
	{"Visor", "visor", 8, 6, 8, true},
	{"Tin robot", "tinbot", 8, 6, 8, true},
	{"Scope", "scope", 8, 6, 8, true},
	{"Television", "tv", 8, 6, 8, true},
	{"Terminal", "terminal", 8, 6, 8, true},
	{"LED matrix", "matrix", 8, 6, 8, true},
	{"Computer", "computer", 8, 6, 8, true},
	{"Chip", "chip", 8, 6, 8, true},
	{"Lens", "lens", 8, 6, 8, true},
	{"Radar", "radar", 8, 6, 8, true},
	{"Speaker", "speaker", 8, 6, 8, true},
	{"Neon", "neon", 8, 6, 8, true},
	{"Bars", "bars", 8, 6, 8, true},
	{"Wave", "wave", 8, 6, 8, true},
	{"LED ring", "ledring", 8, 6, 8, true},
	{"Scanner", "scanner", 8, 6, 8, true},
	{"Dots", "dots", 8, 6, 8, true},
	{"Aurora", "aurora", 8, 6, 8, true},
	{"Pulse", "pulse", 8, 6, 8, true},
	{"Spiral", "spiral", 8, 6, 8, true},
	{"Fireflies", "fireflies", 8, 6, 8, true},
	{"Nova ring", "novaring", 8, 10, 8, true},
}

// The choice that is not a face: in the second Face setting, that the first one says the face; in a
// Face select in Home Assistant, that the face on is in the other select.
const (
	firstList = "None, use the first list"
	otherList = "In the other list"
)

// ListNames are the names of the faces in one list, in order.
func ListNames(second bool) []string {
	var names []string
	for _, f := range Faces {
		if f.Second == second {
			names = append(names, f.Name)
		}
	}
	return names
}

// SettingFace is the face the two Face settings say: the second list's when it names a face, else
// the first's, else the first face.
func SettingFace(v map[string]any) Face {
	if f, ok := FaceNamed(str(v["face2"])); ok {
		return f
	}
	f, _ := FaceNamed(str(v["face"]))
	return f
}

// FaceNamed is the face of that name.
func FaceNamed(name string) (Face, bool) {
	for _, f := range Faces {
		if f.Name == name {
			return f, true
		}
	}
	return Faces[0], false
}

// Frames are a face's pictures by the name the pack gives them, and those names by phase, in order.
func (f Face) Frames() (map[string][]byte, map[string][]string, error) {
	entries, err := fs.ReadDir(shipped, "faces/"+f.dir)
	if err != nil {
		return nil, nil, err
	}
	pngs := map[string][]byte{}
	by := map[string][]string{}
	for _, e := range entries {
		name := strings.TrimSuffix(e.Name(), ".png")
		kind, _, ok := strings.Cut(name, "_")
		if !ok {
			return nil, nil, fmt.Errorf("frame %s of %s has no number", e.Name(), f.Name)
		}
		if pngs[name], err = shipped.ReadFile("faces/" + f.dir + "/" + e.Name()); err != nil {
			return nil, nil, err
		}
		by[kind] = append(by[kind], name)
	}
	for _, names := range by {
		sort.Slice(names, func(i, j int) bool { return number(names[i]) < number(names[j]) })
	}
	for _, kind := range []string{"listen", "think", "reply", "mouth", "done", "failed"} {
		if len(by[kind]) == 0 {
			return nil, nil, fmt.Errorf("%s has no %s frames", f.Name, kind)
		}
	}
	return pngs, by, nil
}

func str(v any) string {
	s, _ := v.(string)
	return s
}

func number(name string) int {
	var n int
	_, s, _ := strings.Cut(name, "_")
	fmt.Sscanf(s, "%d", &n)
	return n
}

// Layout is where and over what the face is drawn, as the owner set it.
type Layout struct {
	Over  string // the pack's over: a turn screen's value, page, or "" for a page of the face's own
	Place string // above or beside
	At    *addonapi.TurnAt
	Shade float64 // 0 to 1
	Words bool    // false: the device draws no words
	Dress Dress   // the backdrop behind the face and its colors turned
	Speed float64 // how fast the face plays, 1 as drawn
	// How the device draws the turn's words, on a device that takes it (turn2): a heading with the
	// phase's name above or below them ("" for none), their colors as #rrggbb ("" for the device's
	// own), bold, and a font the owner installed on the setup page.
	Heading, Heard, Reply, Font string
	Bold                        bool
}

// speeds are how fast a face plays, by the Speed setting's choices.
var speeds = map[string]float64{"Slow": 0.6, "Normal": 1, "Fast": 1.6}

// headings are where the phase's name is drawn, by the Heading setting's choices.
var headings = map[string]string{"None": "", "Above the words": addonapi.TurnHeadingAbove, "Below the words": addonapi.TurnHeadingBelow}

// WordColors are the colors offered for the words, as addon.json lists them; the first is the
// device's own.
var WordColors = []struct{ Name, Hex string }{
	{"As the device draws them", ""},
	{"White", "#ffffff"},
	{"Sky", "#8ecae6"},
	{"Mint", "#8de0b0"},
	{"Amber", "#ffd166"},
	{"Rose", "#ff9bb3"},
	{"Violet", "#c3a6ff"},
}

func wordColor(name string) string {
	for _, c := range WordColors {
		if c.Name == name {
			return c.Hex
		}
	}
	return ""
}

// The settings' choices, as addon.json lists them.
var overs = map[string]string{
	"Rainbow":           addonapi.TurnOverRainbow,
	"Cue and captions":  addonapi.TurnOverCaptions,
	"Cue light":         addonapi.TurnOverCue,
	"The page alone":    addonapi.TurnOverPage,
	"A page of its own": "",
}

// corners are the places of the face's own, by the middle of the face across and down the screen
// before the device keeps it on the screen: a corner is asked for at the very corner, and the device
// moves the face in until all of it shows.
var corners = map[string][2]float64{
	"Top left":     {0, 0},
	"Top right":    {1, 0},
	"Bottom left":  {0, 1},
	"Bottom right": {1, 1},
	"Middle":       {0.5, 0.5},
}

// LayoutFrom reads the settings as saved. Anything left out or not understood is the default: over
// Rainbow, beside the words, shaded by 0.6, with the words.
func LayoutFrom(v map[string]any) Layout {
	l := Layout{Over: addonapi.TurnOverRainbow, Place: addonapi.TurnBeside, Shade: addonapi.DefaultTurnShade, Words: true, Speed: 1,
		Dress: Dress{Backdrop: Backdrops[0], Color: BackColors[0].Name}}
	if s, _ := v["over"].(string); s != "" {
		if o, ok := overs[s]; ok {
			l.Over = o
		}
	}
	size := 0.4
	if n, ok := v["size"].(float64); ok && n >= 10 && n <= 100 {
		size = n / 100
	}
	switch s, _ := v["place"].(string); s {
	case "Above the words":
		l.Place = addonapi.TurnAbove
	default:
		if c, ok := corners[s]; ok {
			l.At = &addonapi.TurnAt{X: c[0], Y: c[1], Size: size}
		}
	}
	if n, ok := v["shade"].(float64); ok && n >= 0 && n <= 100 {
		l.Shade = n / 100
	}
	// The Words setting, or the box it was in 0.1: shown, shown bold, or hidden.
	switch w := v["words"].(type) {
	case bool:
		l.Words = w
	case string:
		l.Words, l.Bold = w != "Hidden", w == "Bold"
	}
	if s, _ := v["backdrop"].(string); slices.Contains(Backdrops, s) {
		l.Dress.Backdrop = s
	}
	if s := str(v["backdrop_color"]); slices.ContainsFunc(BackColors, func(c struct {
		Name string
		C    [3]float64
	}) bool {
		return c.Name == s
	}) {
		l.Dress.Color = s
	}
	if n, ok := v["hue"].(float64); ok && n > 0 && n < 360 {
		l.Dress.Hue = int(n)
	}
	if f, ok := speeds[str(v["speed"])]; ok {
		l.Speed = f
	}
	l.Heading = headings[str(v["heading"])]
	l.Heard, l.Reply = wordColor(str(v["heard_color"])), wordColor(str(v["reply_color"]))
	if s := strings.TrimSpace(str(v["font"])); len(s) <= addonapi.MaxTurnFont {
		l.Font = s
	}
	return l
}

// Pack is the look for a face and its frames in a layout. With plain it is the look as a device from before
// over, at, shade and words takes it: the face on a page of its own, beside or above the words.
func Pack(f Face, by map[string][]string, l Layout, plain bool) addonapi.TurnPack {
	fps := func(n int) int {
		if l.Speed > 0 {
			n = int(math.Round(float64(n) * l.Speed))
		}
		return min(max(n, 1), addonapi.MaxTurnFPS)
	}
	p := addonapi.TurnPack{Place: l.Place, Phases: map[string]addonapi.TurnPhase{
		addonapi.TurnListening: {Frames: by["listen"], FPS: fps(f.loop)},
		addonapi.TurnThinking:  {Frames: by["think"], FPS: fps(f.loop)},
		addonapi.TurnReplying:  {Frames: by["reply"], FPS: fps(f.reply), Loud: by["mouth"]},
		addonapi.TurnDone:      {Frames: by["done"], FPS: fps(f.end), Once: true},
		addonapi.TurnFailed:    {Frames: by["failed"], FPS: fps(f.end), Once: true},
	}}
	if plain {
		return p
	}
	if !l.Words {
		p.Words = &addonapi.TurnWords{None: true}
	} else {
		if l.Heard != "" || l.Reply != "" || l.Bold {
			p.Words = &addonapi.TurnWords{HeardColor: l.Heard, ReplyColor: l.Reply}
			if l.Bold {
				p.Words.Weight = addonapi.TurnWeightBold
			}
		}
		if l.Heading != "" {
			name := addonapi.TurnHeadingPhase{PhaseName: true}
			p.Heading = &addonapi.TurnHeading{Position: l.Heading, Phases: map[string]addonapi.TurnHeadingPhase{
				addonapi.TurnListening: name, addonapi.TurnThinking: name, addonapi.TurnReplying: name}}
		}
		p.Font = l.Font
	}
	if l.Over == "" {
		return p
	}
	p.Over = l.Over
	shade := l.Shade
	p.Shade = &shade
	p.At = l.At
	return p
}
