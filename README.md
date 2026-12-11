# ASCII Bouquet

A spinning 3D bouquet of roses, sunflowers and lavender, drawn entirely with text in your terminal.
Written in plain Python with no packages, using a small 3D renderer built from scratch.

## Run it

```bash
python3 main.py
```

Press `Ctrl+C` to quit. You need Python 3 and a terminal with 256-color support
(VSCode's terminal, macOS Terminal and iTerm all work). Make the terminal at least
36 rows tall, or raise `CAM_DIST` in `main.py` to zoom out.

## How it works

- **Points, not triangles.** Every flower is a cloud of points, each with a position, a surface direction and a color.
- **Rotate and project.** Each frame the points are spun around the vertical axis, tilted, and squashed onto the screen with perspective. Characters are about twice as tall as wide, so x is stretched by 2.
- **Depth buffer.** Only the closest point in each character cell is kept, and points facing away from the camera are skipped.
- **Shading.** Brightness comes from how directly a point faces the light, and picks a character from `" .oO0@"`.
- **Color.** 256-color ANSI codes, with a night-sky background, twinkling stars and drifting petals behind the bouquet.
- **Shapes.** Sunflower seeds use the golden-angle spiral, roses are layered curved petals, lavender is rings of small buds up a stalk, and the paper, ribbon and bow are parametric surfaces.

## Things to tweak

All settings are constants near the top of `main.py`:

| Setting              | What it does                                         |
| -------------------- | ---------------------------------------------------- |
| `FLOWER`             | `"bouquet"`, `"rose"`, `"sunflower"` or `"lavender"` |
| `SPIN_SPEED`         | how fast it rotates                                  |
| `SWAY`, `SWAY_SPEED` | the gentle nod (0 = off)                             |
| `PETAL_COUNT`        | drifting petals (0 = none)                           |
| `BACKGROUND_STOPS`   | sky colors                                           |
| `RIBBON`             | ribbon color                                         |
| `STEM_EXTRA`         | stem length                                          |
