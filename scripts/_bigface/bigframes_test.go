//go:build !dot && !spot

package display

// Not part of the change: writes the big face as still pictures for a turn1 add-on look, into
// $BIGFRAMES, when that is set.

import (
	"fmt"
	"image"
	"image/color"
	"image/png"
	"math"
	"os"
	"path/filepath"
	"testing"
	"time"
)

const bfSize, bfFPS = 256, 8

func bfDraw(f bigLook, open float64, phase, mood string) *image.RGBA {
	img := image.NewRGBA(image.Rect(0, 0, bfSize, bfSize))
	for i := 3; i < len(img.Pix); i += 4 {
		img.Pix[i] = 255
	}
	drawBigLook(img, img.Rect, f, open, phase, mood, 1)
	// Drawn over black: turned into light with its own alpha, so it lies over any ground as it lies
	// over black.
	out := image.NewNRGBA(img.Rect)
	for i := 0; i < len(img.Pix); i += 4 {
		r, g, b := img.Pix[i], img.Pix[i+1], img.Pix[i+2]
		a := max(r, g, b)
		if a == 0 {
			continue
		}
		k := 255 / float64(a)
		out.Pix[i] = uint8(math.Min(255, float64(r)*k+0.5))
		out.Pix[i+1] = uint8(math.Min(255, float64(g)*k+0.5))
		out.Pix[i+2] = uint8(math.Min(255, float64(b)*k+0.5))
		out.Pix[i+3] = a
	}
	_ = color.RGBA{}
	return bfToRGBA(out)
}

func bfToRGBA(n *image.NRGBA) *image.RGBA {
	r := image.NewRGBA(n.Rect)
	copy(r.Pix, n.Pix) // kept unpremultiplied; written back out as NRGBA
	return r
}

func bfSave(t *testing.T, dir, name string, img *image.RGBA) {
	n := &image.NRGBA{Pix: img.Pix, Stride: img.Stride, Rect: img.Rect}
	fh, err := os.Create(filepath.Join(dir, name))
	if err != nil {
		t.Fatal(err)
	}
	defer fh.Close()
	enc := png.Encoder{CompressionLevel: png.BestCompression}
	if err := enc.Encode(fh, n); err != nil {
		t.Fatal(err)
	}
}

// bfBlink is how open the eyes are at frame i of a loop with a blink starting at frame at.
func bfBlink(i, at int) float64 {
	switch i - at {
	case 0, 3:
		return 0.45
	case 1, 2:
		return 0.05
	}
	return 1
}

func TestWriteBigFrames(t *testing.T) {
	dir := os.Getenv("BIGFRAMES")
	if dir == "" {
		t.Skip("BIGFRAMES not set")
	}
	n := 0
	put := func(name string, i int, img *image.RGBA) {
		bfSave(t, dir, fmt.Sprintf("%s_%d.png", name, i), img)
		n++
	}
	tau := 2 * math.Pi
	// listening: head on one side and the other, nodding, one blink.
	for i := range 10 {
		p := float64(i) / 10
		f := bigRest
		f.tilt = 0.08 * math.Sin(tau*p)
		sw := 0.5 + 0.5*math.Sin(tau*2*p)
		f.eyeH, f.eyeW = 0.39+0.04*sw, 0.25+0.015*sw
		f.lookX, f.lookY = 0.02*math.Sin(tau*p+1), -0.012
		f.mouthW, f.mouthSmile = 0.2, 0.035
		f.bob = 0.015 * sw
		open := 1.0
		if i == 7 {
			open = 0.08
		}
		put("listen", i, bfDraw(f, open, "listening", ""))
	}
	for i := range 10 {
		p := float64(i) / 10
		f := bigRest
		f.lidTop, f.squint = 0.3, 0.16
		f.lookX = 0.075 * math.Cos(tau*p)
		f.lookY = -0.065 + 0.025*math.Sin(tau*p)
		f.tilt = -0.06
		f.mouthW, f.mouthX, f.mouthSmile = 0.15, 0.08, -0.004
		f.mouthSkew = -0.03 + 0.012*math.Sin(tau*2*p)
		put("think", i, bfDraw(f, 1, "thinking", ""))
	}
	// replying: the eyes alone, the mouth drawn over them by the voice.
	replyBase := func(p float64) bigLook {
		f := bigRest
		f.lookX, f.lookY = 0.02*math.Sin(tau*p), 0.006*math.Sin(tau*2*p)
		f.eyeH, f.eyeW, f.mouthSmile = 0.37, 0.25, 0.045
		return f
	}
	bigParts = 1
	for i := range 6 {
		open := 1.0
		if i == 4 {
			open = 0.08
		}
		put("reply", i, bfDraw(replyBase(float64(i)/6), open, "replying", ""))
	}
	bigParts = 2
	for k := range 8 {
		e := float64(k) / 7
		f := replyBase(0)
		f.lookX, f.lookY = 0, 0
		f.mouthOpen = 0.2 * e
		f.mouthW = 0.3 - 0.12*0.3*e
		put("mouth", k, bfDraw(f, 1, "replying", ""))
	}
	bigParts = 0
	settle := func(name, mood string, count int, target func(since float64) bigLook) {
		bigSpring.set = false
		start := time.Unix(1000, 0)
		bigNow(replyBase(0), start)
		for i := range count {
			now := start.Add(time.Duration(i+1) * time.Second / bfFPS)
			f := bigNow(target(float64(i+1)/bfFPS), now)
			if i == count-1 {
				f = target(1)
			}
			put(name, i, bfDraw(f, 1, "lingering", mood))
		}
	}
	settle("done", "", 6, func(since float64) bigLook { return bigFor("lingering", "", 0, since, 0, 0, 0) })
	settle("failed", "sad", 5, func(since float64) bigLook { return bigFor("lingering", "sad", 0, since, 0, 0, 0) })
	t.Logf("%d frames", n)
}
