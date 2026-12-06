package main

import (
	"embed"
	"fmt"
	"io/fs"
	"sort"
	"strings"

	"github.com/HuskerMinion/techo5/echod/pkg/addonapi"
)

// The faces are drawn ahead and shipped inside the program: 256 by 256 PNGs with nothing round the
// face, so whatever they do not cover is the page. A face is at most 45 frames, which is what the
// device's 12 MB for a look holds at that size.
//
//go:embed faces/*/*.png
var shipped embed.FS

// Face is one face: the name the owner picks it by, and the folder its frames are in.
type Face struct {
	Name string
	dir  string
	// How fast its frames play, a second: while it listens and thinks, while it answers, and the
	// runs played once at the end of a turn.
	loop, reply, end int
}

// Faces are the faces offered, the first the one used when nothing is chosen. addon.json lists the
// same names, in the same order, for the Face setting and the Face select.
var Faces = []Face{
	{"Big face", "big", 8, 6, 8},
	{"Cat", "cat", 8, 6, 8},
	{"Pixel robot", "robot", 8, 6, 8},
	{"Hologram", "hologram", 4, 4, 5},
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
	l := Layout{Over: addonapi.TurnOverRainbow, Place: addonapi.TurnBeside, Shade: addonapi.DefaultTurnShade, Words: true}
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
	if b, ok := v["words"].(bool); ok {
		l.Words = b
	}
	return l
}

// Pack is the look for a face and its frames in a layout. With plain it is the look as a device from before
// over, at, shade and words takes it: the face on a page of its own, beside or above the words.
func Pack(f Face, by map[string][]string, l Layout, plain bool) addonapi.TurnPack {
	p := addonapi.TurnPack{Place: l.Place, Phases: map[string]addonapi.TurnPhase{
		addonapi.TurnListening: {Frames: by["listen"], FPS: f.loop},
		addonapi.TurnThinking:  {Frames: by["think"], FPS: f.loop},
		addonapi.TurnReplying:  {Frames: by["reply"], FPS: f.reply, Loud: by["mouth"]},
		addonapi.TurnDone:      {Frames: by["done"], FPS: f.end, Once: true},
		addonapi.TurnFailed:    {Frames: by["failed"], FPS: f.end, Once: true},
	}}
	if plain {
		return p
	}
	if !l.Words {
		p.Words = &addonapi.TurnWords{None: true}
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
