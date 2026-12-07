package main

import (
	"bytes"
	"fmt"
	"image"
	"image/color"
	"image/draw"
	"image/png"
	"math"
)

// Dress is what is done to a face's pictures before they are put: a backdrop drawn behind the face,
// inside the face's own square, and the face's colors turned round the color wheel. Both are worked
// out on the device when a face is put, so every face has every backdrop without shipping it.
type Dress struct {
	Backdrop string // one of Backdrops, "" or "None" for none
	Color    string // one of BackColors, the backdrop's color
	Hue      int    // degrees the face's colors are turned by, 0 to 359
}

// Backdrops are the backdrops offered, as addon.json lists them; the first is none.
var Backdrops = []string{"None", "Soft glow", "Disc", "Tile", "Ring", "Stars", "Sunset", "Grid"}

// BackColors are the backdrop's colors by the names addon.json lists, in its order.
var BackColors = []struct {
	Name string
	C    [3]float64
}{
	{"Night", [3]float64{70, 80, 124}},
	{"Blue", [3]float64{60, 140, 255}},
	{"Violet", [3]float64{150, 100, 255}},
	{"Green", [3]float64{60, 200, 130}},
	{"Red", [3]float64{240, 80, 80}},
	{"Amber", [3]float64{255, 180, 60}},
	{"White", [3]float64{255, 255, 255}},
}

// faceInBackdrop is how much of the square the face takes when a backdrop is behind it, so the
// backdrop shows round it.
const faceInBackdrop = 0.8

func (d Dress) none() bool { return d.Backdrop == "" || d.Backdrop == Backdrops[0] }

// Dressed is a face's pictures as d makes them, by the same names. loud are the frames drawn over the
// others by the voice's loudness (the mouth): they are moved with the face but get no backdrop of
// their own. A face that is not changed is given back as shipped.
func Dressed(pngs map[string][]byte, loud []string, d Dress) (map[string][]byte, error) {
	if d.none() && d.Hue%360 == 0 {
		return pngs, nil
	}
	isLoud := map[string]bool{}
	for _, n := range loud {
		isLoud[n] = true
	}
	var back *image.NRGBA
	if !d.none() {
		back = backdrop(d.Backdrop, backColor(d.Color))
	}
	out := make(map[string][]byte, len(pngs))
	for name, b := range pngs {
		src, err := png.Decode(bytes.NewReader(b))
		if err != nil {
			return nil, fmt.Errorf("frame %s: %w", name, err)
		}
		img := image.NewNRGBA(src.Bounds().Sub(src.Bounds().Min))
		draw.Draw(img, img.Bounds(), src, src.Bounds().Min, draw.Src)
		if d.Hue%360 != 0 {
			turnHue(img, d.Hue)
		}
		if back != nil {
			img = shrink(img, faceInBackdrop)
			if !isLoud[name] {
				img = over(back, img)
			}
		}
		var buf bytes.Buffer
		if err := png.Encode(&buf, img); err != nil {
			return nil, fmt.Errorf("frame %s: %w", name, err)
		}
		out[name] = buf.Bytes()
	}
	return out, nil
}

func backColor(name string) [3]float64 {
	for _, c := range BackColors {
		if c.Name == name {
			return c.C
		}
	}
	return BackColors[0].C
}

// turnHue turns every color of img round the color wheel by deg degrees, keeping how light it is.
func turnHue(img *image.NRGBA, deg int) {
	s, c := math.Sincos(float64(deg) * math.Pi / 180)
	m := [9]float64{
		.299 + .701*c + .168*s, .587 - .587*c + .330*s, .114 - .114*c - .497*s,
		.299 - .299*c - .328*s, .587 + .413*c + .035*s, .114 - .114*c + .292*s,
		.299 - .300*c + 1.25*s, .587 - .588*c - 1.05*s, .114 + .886*c - .203*s,
	}
	p := img.Pix
	for i := 0; i+3 < len(p); i += 4 {
		if p[i+3] == 0 {
			continue
		}
		r, g, b := float64(p[i]), float64(p[i+1]), float64(p[i+2])
		p[i] = clamp8(m[0]*r + m[1]*g + m[2]*b)
		p[i+1] = clamp8(m[3]*r + m[4]*g + m[5]*b)
		p[i+2] = clamp8(m[6]*r + m[7]*g + m[8]*b)
	}
}

func clamp8(v float64) uint8 {
	if v <= 0 {
		return 0
	}
	if v >= 255 {
		return 255
	}
	return uint8(v + .5)
}

// shrink is img drawn f times its size in the middle of a picture as large as img, the rest clear.
func shrink(img *image.NRGBA, f float64) *image.NRGBA {
	b := img.Bounds()
	w, h := b.Dx(), b.Dy()
	out := image.NewNRGBA(b)
	at := func(x, y int) (r, g, bl, a float64) {
		if x < 0 || y < 0 || x >= w || y >= h {
			return
		}
		i := img.PixOffset(x, y)
		a = float64(img.Pix[i+3])
		return float64(img.Pix[i]) * a, float64(img.Pix[i+1]) * a, float64(img.Pix[i+2]) * a, a
	}
	for y := 0; y < h; y++ {
		sy := (float64(y)+.5-float64(h)/2)/f + float64(h)/2 - .5
		y0 := int(math.Floor(sy))
		fy := sy - float64(y0)
		for x := 0; x < w; x++ {
			sx := (float64(x)+.5-float64(w)/2)/f + float64(w)/2 - .5
			x0 := int(math.Floor(sx))
			fx := sx - float64(x0)
			var r, g, bl, a float64
			for _, k := range [4]struct {
				dx, dy int
				wt     float64
			}{{0, 0, (1 - fx) * (1 - fy)}, {1, 0, fx * (1 - fy)}, {0, 1, (1 - fx) * fy}, {1, 1, fx * fy}} {
				pr, pg, pb, pa := at(x0+k.dx, y0+k.dy)
				r, g, bl, a = r+pr*k.wt, g+pg*k.wt, bl+pb*k.wt, a+pa*k.wt
			}
			if a < .5 {
				continue
			}
			out.SetNRGBA(x, y, color.NRGBA{clamp8(r / a), clamp8(g / a), clamp8(bl / a), clamp8(a)})
		}
	}
	return out
}

// over is top laid over bottom, both as large as each other.
func over(bottom, top *image.NRGBA) *image.NRGBA {
	out := image.NewNRGBA(bottom.Bounds())
	for i := 0; i+3 < len(out.Pix); i += 4 {
		ta := float64(top.Pix[i+3]) / 255
		ba := float64(bottom.Pix[i+3]) / 255 * (1 - ta)
		a := ta + ba
		if a == 0 {
			continue
		}
		for k := 0; k < 3; k++ {
			out.Pix[i+k] = clamp8((float64(top.Pix[i+k])*ta + float64(bottom.Pix[i+k])*ba) / a)
		}
		out.Pix[i+3] = clamp8(a * 255)
	}
	return out
}

// backSide is the side of the faces' pictures, and so of a backdrop.
const backSide = 256

func smooth(a, b, x float64) float64 {
	t := math.Min(1, math.Max(0, (x-a)/(b-a)))
	return t * t * (3 - 2*t)
}

// backdrop draws one backdrop in a color: light of that color, or a dark ground tinted with it and
// rimmed in it. White is the one light ground, for the faces drawn in dark lines.
func backdrop(kind string, c [3]float64) *image.NRGBA {
	img := image.NewNRGBA(image.Rect(0, 0, backSide, backSide))
	fill := [3]float64{c[0] * .3, c[1] * .3, c[2] * .3}
	rim := c
	if c == [3]float64{255, 255, 255} {
		fill = [3]float64{236, 238, 246}
	}
	mix := func(a, b [3]float64, t float64) [3]float64 {
		return [3]float64{a[0] + (b[0]-a[0])*t, a[1] + (b[1]-a[1])*t, a[2] + (b[2]-a[2])*t}
	}
	set := func(x, y int, col [3]float64, a float64) {
		if a <= 0 {
			return
		}
		img.SetNRGBA(x, y, color.NRGBA{clamp8(col[0]), clamp8(col[1]), clamp8(col[2]), clamp8(a * 255)})
	}
	const half = backSide / 2
	for y := 0; y < backSide; y++ {
		for x := 0; x < backSide; x++ {
			px, py := float64(x)+.5-half, float64(y)+.5-half
			d := math.Hypot(px, py) / half
			// How far outside a square with round corners the pixel is, in pixels.
			qx, qy := math.Abs(px)-(half-4-44), math.Abs(py)-(half-4-44)
			sq := math.Hypot(math.Max(qx, 0), math.Max(qy, 0)) + math.Min(math.Max(qx, qy), 0) - 44
			disc := 1 - smooth(.955, .975, d)
			switch kind {
			case "Soft glow":
				set(x, y, c, .9*math.Pow(math.Max(0, 1-d), 1.5))
			case "Disc":
				set(x, y, mix(fill, rim, smooth(.9, .92, d)), .94*disc)
			case "Tile":
				set(x, y, mix(fill, rim, smooth(-6, -4, sq)), .94*(1-smooth(-1, 1, sq)))
			case "Ring":
				band := smooth(.83, .85, d) * (1 - smooth(.93, .95, d))
				set(x, y, c, math.Max(band, .3*math.Pow(d, 3)*(1-smooth(.83, .85, d))))
			case "Stars":
				set(x, y, fill, .94*disc)
			case "Sunset":
				t := float64(y) / backSide
				a := .94 * disc
				if t > .58 && math.Mod((t-.58)*backSide, 14) > 14-(t-.58)*26 {
					a = 0 // the low sun is cut by lines that grow toward the foot
				}
				set(x, y, mix(c, [3]float64{255, 120, 90}, t), a)
			case "Grid":
				col := fill
				if x%32 == 0 || y%32 == 0 {
					col = mix(fill, rim, .55)
				}
				set(x, y, mix(col, rim, smooth(-6, -4, sq)), .94*(1-smooth(-1, 1, sq)))
			}
		}
	}
	if kind == "Stars" {
		// The same stars every time: a small generator with a fixed start.
		seed := uint32(20261207)
		next := func() float64 {
			seed = seed*1664525 + 1013904223
			return float64(seed>>8) / float64(1<<24)
		}
		for n := 0; n < 46; n++ {
			a, r, size := next()*2*math.Pi, math.Sqrt(next())*.9*half, .8+next()*1.6
			cx, cy := half+r*math.Cos(a), half+r*math.Sin(a)
			for y := int(cy - 3); y <= int(cy+3); y++ {
				for x := int(cx - 3); x <= int(cx+3); x++ {
					if !image.Pt(x, y).In(img.Bounds()) {
						continue
					}
					k := 1 - smooth(size-.7, size+.7, math.Hypot(float64(x)+.5-cx, float64(y)+.5-cy))
					if k > 0 {
						i := img.PixOffset(x, y)
						for j := 0; j < 3; j++ {
							img.Pix[i+j] = clamp8(float64(img.Pix[i+j]) + (255-float64(img.Pix[i+j]))*k)
						}
					}
				}
			}
		}
	}
	return img
}
