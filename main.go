// techo5-turn-faces gives a TECHO5 device a face for its voice turns: it looks at you while it
// listens, looks away while Home Assistant thinks, moves its mouth with the voice while it answers,
// smiles when it has, and is sorry when it could not. The face can be laid over the device's own
// turn screens (Rainbow, the cue light, the captions) or stand on a page of its own.
//
// It puts the pictures and the pack after connecting and then waits; the device draws the turns
// itself, and the add-on never hears or sees what is said. The owner picks the face with the Face
// setting on the setup page or the Face select in Home Assistant (or lets it change by itself), and
// where and how it is drawn with the other settings.
package main

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"log/slog"
	"math/rand/v2"
	"os"
	"os/signal"
	"path/filepath"
	"slices"
	"syscall"
	"time"

	"github.com/HuskerMinion/techo5/echod/pkg/addonapi"
)

// The settings' keys and the entities' ids, in addon.json.
const (
	settingBackdrop = "backdrop"
	settingChange   = "change"
	entityFace      = "face"
	entityFace2     = "face2"
	entityBackdrop  = "backdrop"
	entityNext      = "next"
)

// changes are how often another face is put by itself, by the Another face setting's choices.
var changes = map[string]time.Duration{"Never": 0, "Every hour": time.Hour, "Every day": 24 * time.Hour}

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

// Chosen is what was last chosen, kept in the state folder, each with its setting as it was then: a
// setting saved since (while the add-on was not running to hear it) wins over a choice made before
// it in Home Assistant.
type Chosen struct {
	Face            string `json:"face"`
	Setting         string `json:"setting"`
	Backdrop        string `json:"backdrop,omitempty"`
	BackdropSetting string `json:"backdrop_setting,omitempty"`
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

// StartBackdrop is the backdrop to show on connecting, by the same rule as the face.
func StartBackdrop(setting string, kept Chosen, haveKept bool) string {
	if haveKept && kept.BackdropSetting == setting && slices.Contains(Backdrops, kept.Backdrop) {
		return kept.Backdrop
	}
	return setting
}

// NextFace is the face after f in the list, the first after the last.
func NextFace(f Face) Face {
	for i, g := range Faces {
		if g.Name == f.Name {
			return Faces[(i+1)%len(Faces)]
		}
	}
	return Faces[0]
}

// session is one connection to the device.
type session struct {
	cl      *addonapi.Client
	face    Face                // the face on the device now
	dress   Dress               // how its pictures were dressed when they were put
	by      map[string][]string // its frames' names by phase
	layout  Layout              // where and how it is drawn
	setting string              // the Face setting as last heard, by a face's name
	backSet string              // the Backdrop setting as last heard
	change  time.Duration       // how often another face is put by itself, 0 for never
	plain   bool                // the device is from before over, at, shade and words
}

// read takes the settings in: the layout, and the Face and Backdrop settings as saved.
func (s *session) read(v map[string]any) (face Face, backdrop string) {
	s.layout = LayoutFrom(v)
	face = SettingFace(v)
	backdrop = Backdrops[0]
	if !s.layout.Dress.none() {
		backdrop = s.layout.Dress.Backdrop
	}
	s.change = changes[str(v[settingChange])]
	return face, backdrop
}

func (s *session) keep() {
	saveChosen(Chosen{Face: s.face.Name, Setting: s.setting, Backdrop: s.layout.Dress.Backdrop, BackdropSetting: s.backSet})
}

// serve connects, puts the chosen face, and then follows the settings and Home Assistant until the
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
	set, back := s.read(v)
	s.setting, s.backSet = set.Name, back
	kept, haveKept := loadChosen()
	s.layout.Dress.Backdrop = StartBackdrop(back, kept, haveKept)
	if err := s.put(ctx, StartFace(s.setting, kept, haveKept)); err != nil {
		return err
	}
	s.keep()

	// Another face by itself, when the owner asked for that: a timer that is set again whenever
	// the settings are saved, and never fires while it is off.
	timer := time.NewTimer(time.Hour)
	defer timer.Stop()
	arm := func() {
		timer.Stop()
		if s.change > 0 {
			timer.Reset(s.change)
		}
	}
	arm()
	for {
		select {
		case <-ctx.Done():
			return ctx.Err()
		case <-timer.C:
			if s.change <= 0 {
				continue
			}
			// Not kept: the face the owner chose is the one a restart comes back to, and the
			// state folder is not written every hour.
			f := Faces[rand.IntN(len(Faces))]
			if f.Name == s.face.Name {
				f = NextFace(f)
			}
			slog.Info("another face by itself", "face", f.Name)
			if err := s.put(ctx, f); err != nil {
				return err
			}
			arm()
		case ev, ok := <-cl.Events():
			if !ok {
				if err := cl.Err(); err != nil {
					return err
				}
				return errors.New("the device closed the connection")
			}
			was := s.change
			if err := s.event(ctx, ev); err != nil {
				return err
			}
			if s.change != was {
				arm()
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
		// A face or a backdrop picked in Home Assistant stays while its setting is as it was:
		// saving another setting, the shade say, does not change it back.
		picked := s.layout.Dress.Backdrop
		set, back := s.read(v.Values)
		f := s.face
		if set.Name != s.setting {
			f = set
		}
		if back == s.backSet {
			s.layout.Dress.Backdrop = picked
		}
		s.setting, s.backSet = set.Name, back
		slog.Info("settings from the setup page", "face", f.Name)
		if f.Name != s.face.Name || s.layout.Dress != s.dress {
			if err := s.put(ctx, f); err != nil {
				return err
			}
			s.keep()
			return nil
		}
		s.keep()
		return s.setPack(ctx)
	case addonapi.EventEntityCommand:
		var c addonapi.EntityCommand
		if json.Unmarshal(ev.Data, &c) != nil {
			return nil
		}
		name, _ := c.State.(string)
		switch c.ID {
		case entityFace, entityFace2:
			f, ok := FaceNamed(name)
			if !ok || f.Second != (c.ID == entityFace2) {
				// Not a face this select offers: say again which one is on, so it shows the truth.
				return s.say(ctx)
			}
			slog.Info("face from Home Assistant", "face", f.Name)
			return s.choose(ctx, f)
		case entityNext:
			f := NextFace(s.face)
			slog.Info("the next face, from Home Assistant", "face", f.Name)
			return s.choose(ctx, f)
		case entityBackdrop:
			if !slices.Contains(Backdrops, name) {
				return s.cl.SetEntity(ctx, entityBackdrop, s.backdropName())
			}
			slog.Info("backdrop from Home Assistant", "backdrop", name)
			s.layout.Dress.Backdrop = name
			return s.choose(ctx, s.face)
		}
	}
	return nil
}

func (s *session) backdropName() string {
	if s.dress.none() {
		return Backdrops[0]
	}
	return s.dress.Backdrop
}

// choose puts a face (or the same face dressed anew), keeps the choice, and says it to Home Assistant.
func (s *session) choose(ctx context.Context, f Face) error {
	if f.Name == s.face.Name && s.layout.Dress == s.dress {
		return s.say(ctx)
	}
	if err := s.put(ctx, f); err != nil {
		return err
	}
	s.keep()
	return nil
}

// say tells Home Assistant which face and backdrop are on.
func (s *session) say(ctx context.Context) error {
	first, second := s.face.Name, otherList
	if s.face.Second {
		first, second = otherList, s.face.Name
	}
	if err := s.cl.SetEntity(ctx, entityFace, first); err != nil {
		return err
	}
	if err := s.cl.SetEntity(ctx, entityFace2, second); err != nil {
		return err
	}
	return s.cl.SetEntity(ctx, entityBackdrop, s.backdropName())
}

// put lets the last face go, puts every frame of f and the pack, and says f to Home Assistant. The
// frames of the face before are let go first because they count toward the device's 12 MB, and two
// faces do not fit; turns look Classic for the few seconds between.
func (s *session) put(ctx context.Context, f Face) error {
	pngs, by, err := f.Frames()
	if err != nil {
		return err
	}
	dress := s.layout.Dress
	if pngs, err = Dressed(pngs, by["mouth"], dress); err != nil {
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
	s.face, s.by, s.dress = f, by, dress
	if err := s.setPack(ctx); err != nil {
		return err
	}
	slog.Info("the face is set", "face", f.Name, "backdrop", s.backdropName(), "frames", len(pngs), "bytes", used)
	return s.say(ctx)
}

// setPack gives the device the pack for the face that is put, in the layout set. A device from
// before over, at, shade and the words' styles refuses a pack with them (bad_request, as it does not know the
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
