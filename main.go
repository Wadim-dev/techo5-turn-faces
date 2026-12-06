// techo5-turn-faces gives a TECHO5 device a face for its voice turns: it looks at you while it
// listens, looks away while Home Assistant thinks, moves its mouth with the voice while it answers,
// smiles when it has, and is sorry when it could not. The face can be laid over the device's own
// turn screens (Rainbow, the cue light, the captions) or stand on a page of its own.
//
// It puts the pictures and the pack after connecting and then waits; the device draws the turns
// itself, and the add-on never hears or sees what is said. The owner picks the face with the Face
// setting on the setup page or the Face select in Home Assistant, and where it is drawn with the
// other settings.
package main

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"log/slog"
	"os"
	"os/signal"
	"path/filepath"
	"syscall"
	"time"

	"github.com/HuskerMinion/techo5/echod/pkg/addonapi"
)

// The Face setting's key and the Face select's id, in addon.json.
const (
	settingFace = "face"
	entityFace  = "face"
)

func main() {
	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()

	wait := time.Second
	for ctx.Err() == nil {
		started := time.Now()
		err := serve(ctx)
		if ctx.Err() != nil {
			return
		}
		if time.Since(started) > time.Minute {
			wait = time.Second
		}
		slog.Warn("connection to the device ended; trying again", "err", err, "in", wait)
		select {
		case <-ctx.Done():
			return
		case <-time.After(wait):
		}
		wait = min(wait*2, 30*time.Second)
	}
}

// Chosen is the face last chosen, kept in the state folder, and the Face setting as it was then: a
// setting saved since (while the add-on was not running to hear it) wins over a choice made before
// it in Home Assistant.
type Chosen struct {
	Face    string `json:"face"`
	Setting string `json:"setting"`
}

// chosenPath is where the choice is kept: the add-on's state folder, which the device names in
// TECHO5_ADDON_STATE (and makes its home, which is asked where that is not set).
func chosenPath() string {
	dir := os.Getenv("TECHO5_ADDON_STATE")
	if dir == "" {
		dir = os.Getenv("HOME")
	}
	if dir == "" {
		return ""
	}
	return filepath.Join(dir, "face.json")
}

func loadChosen() (Chosen, bool) {
	var c Chosen
	p := chosenPath()
	if p == "" {
		return c, false
	}
	b, err := os.ReadFile(p)
	if err != nil || json.Unmarshal(b, &c) != nil {
		return c, false
	}
	return c, true
}

// saveChosen keeps the choice, written whole or not at all, and only when it is not the one kept.
func saveChosen(c Chosen) {
	p := chosenPath()
	if p == "" {
		return
	}
	if kept, ok := loadChosen(); ok && kept == c {
		return
	}
	b, _ := json.Marshal(c)
	tmp := p + ".new"
	if err := os.WriteFile(tmp, b, 0o600); err != nil {
		slog.Warn("keeping the face", "err", err)
		return
	}
	if err := os.Rename(tmp, p); err != nil {
		slog.Warn("keeping the face", "err", err)
	}
}

// StartFace is the face to show on connecting: the one chosen last, unless the Face setting has
// changed since it was chosen, in which case the setting.
func StartFace(setting string, kept Chosen, haveKept bool) Face {
	set, _ := FaceNamed(setting)
	if haveKept && kept.Setting == set.Name {
		if f, ok := FaceNamed(kept.Face); ok {
			return f
		}
	}
	return set
}

// session is one connection to the device.
type session struct {
	cl      *addonapi.Client
	face    Face                // the face on the device now
	by      map[string][]string // its frames' names by phase
	layout  Layout              // where it is drawn
	setting string              // the Face setting as last heard, by a face's name
	plain   bool                // the device is from before over, at, shade and words
}

// serve connects, puts the chosen face, and then follows the settings and the select until the
// connection ends.
func serve(ctx context.Context) error {
	dctx, cancel := context.WithTimeout(ctx, 10*time.Second)
	cl, err := addonapi.Dial(dctx, "")
	cancel()
	if err != nil {
		return err
	}
	defer cl.Close()
	slog.Info("connected", "device", cl.Welcome().Device)

	s := &session{cl: cl}
	v, err := cl.Settings(ctx)
	if err != nil {
		slog.Warn("reading the settings; using the defaults", "err", err)
	}
	s.layout = LayoutFrom(v)
	name, _ := v[settingFace].(string)
	set, _ := FaceNamed(name)
	s.setting = set.Name
	kept, haveKept := loadChosen()
	f := StartFace(s.setting, kept, haveKept)
	if err := s.put(ctx, f); err != nil {
		return err
	}
	saveChosen(Chosen{Face: f.Name, Setting: s.setting})

	for {
		select {
		case <-ctx.Done():
			return ctx.Err()
		case ev, ok := <-cl.Events():
			if !ok {
				if err := cl.Err(); err != nil {
					return err
				}
				return errors.New("the device closed the connection")
			}
			if err := s.event(ctx, ev); err != nil {
				return err
			}
		}
	}
}

// event answers what the device sends: new settings, or Home Assistant's select set. Anything else
// is read and let go, so the device's queue for the add-on never fills.
func (s *session) event(ctx context.Context, ev addonapi.Event) error {
	switch ev.Event {
	case addonapi.EventSettings:
		var v addonapi.Values
		if json.Unmarshal(ev.Data, &v) != nil {
			return nil
		}
		name, _ := v.Values[settingFace].(string)
		set, _ := FaceNamed(name)
		// A face picked in Home Assistant stays while the Face setting is as it was: saving another
		// setting, the shade say, does not change the face back.
		f := s.face
		if set.Name != s.setting {
			f = set
		}
		s.setting = set.Name
		s.layout = LayoutFrom(v.Values)
		slog.Info("settings from the setup page", "face", f.Name)
		if f.Name != s.face.Name {
			return s.choose(ctx, f)
		}
		saveChosen(Chosen{Face: f.Name, Setting: s.setting})
		return s.setPack(ctx)
	case addonapi.EventEntityCommand:
		var c addonapi.EntityCommand
		if json.Unmarshal(ev.Data, &c) != nil || c.ID != entityFace {
			return nil
		}
		name, _ := c.State.(string)
		f, ok := FaceNamed(name)
		if !ok {
			// Not a face we offer: say again which one is on, so the select shows the truth.
			return s.cl.SetEntity(ctx, entityFace, s.face.Name)
		}
		slog.Info("face from Home Assistant", "face", f.Name)
		return s.choose(ctx, f)
	}
	return nil
}

// choose puts another face, keeps the choice, and says it to Home Assistant.
func (s *session) choose(ctx context.Context, f Face) error {
	if f.Name == s.face.Name {
		return s.cl.SetEntity(ctx, entityFace, f.Name)
	}
	if err := s.put(ctx, f); err != nil {
		return err
	}
	saveChosen(Chosen{Face: f.Name, Setting: s.setting})
	return nil
}

// put lets the last face go, puts every frame of f and the pack, and sets the select to f. The
// frames of the face before are let go first because they count toward the device's 12 MB, and two
// faces do not fit; turns look Classic for the few seconds between.
func (s *session) put(ctx context.Context, f Face) error {
	pngs, by, err := f.Frames()
	if err != nil {
		return err
	}
	if s.by != nil {
		if err := s.cl.ClearTurnPack(ctx); err != nil {
			return fmt.Errorf("letting the last face go: %w", err)
		}
	}
	// About ten frames a second: the device takes at most 20 requests a second.
	tick := time.NewTicker(100 * time.Millisecond)
	defer tick.Stop()
	var used int
	plain := Pack(f, by, s.layout, true)
	for _, name := range plain.Names() {
		select {
		case <-ctx.Done():
			return ctx.Err()
		case <-s.cl.Done():
			return s.cl.Err()
		case <-tick.C:
		}
		b, err := s.cl.PutTurnFrame(ctx, name, pngs[name])
		if err != nil {
			return fmt.Errorf("frame %s: %w", name, err)
		}
		used = b.Used
	}
	s.face, s.by = f, by
	if err := s.setPack(ctx); err != nil {
		return err
	}
	slog.Info("the face is set", "face", f.Name, "frames", len(pngs), "bytes", used)
	return s.cl.SetEntity(ctx, entityFace, f.Name)
}

// setPack gives the device the pack for the face that is put, in the layout set. A device from
// before over, at, shade and words refuses a pack with them (bad_request, as it does not know the
// keys): it gets the same face on a page of its own, and is not asked again on this connection.
func (s *session) setPack(ctx context.Context) error {
	if !s.plain {
		err := s.cl.SetTurnPack(ctx, Pack(s.face, s.by, s.layout, false))
		if err == nil {
			return nil
		}
		if addonapi.CodeOf(err) != addonapi.CodeBadRequest {
			return fmt.Errorf("pack: %w", err)
		}
		slog.Warn("this device does not take a face laid over the page; drawing it on a page of its own", "err", err)
		s.plain = true
	}
	if err := s.cl.SetTurnPack(ctx, Pack(s.face, s.by, s.layout, true)); err != nil {
		return fmt.Errorf("pack: %w", err)
	}
	return nil
}
