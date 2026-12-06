# How the Big face was drawn

The Big face is the face of "Rainbow and big face", a turn screen the author wrote for TECHO5 itself
([HuskerMinion/techo5#854](https://github.com/HuskerMinion/techo5/pull/854), closed in favour of
add-on looks). Its frames are that renderer's output, written out as stills:

- `turn_face_big.go` is the renderer, as in the pull request plus `bigParts`, which draws the eyes
  alone (the `reply` frames) or the mouth alone (the `mouth` frames).
- `bigframes_test.go` plays each phase and writes the 45 frames.

They are part of TECHO5's `display` package and build only there. To draw the frames again, check out
the pull request's branch (`Wadim-dev/techo5`, branch `claude/project-thread-kciqyb`, commit
`bbbf1233`), copy both files into `echod/internal/feature/display/` (replacing `turn_face_big.go`),
and run, from `echod`:

```
BIGFRAMES=/path/to/faces/big go test -run TestWriteBigFrames ./internal/feature/display/
```

The folder's name starts with an underscore so that Go leaves it out of this module's build.
