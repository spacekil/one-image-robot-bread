# One Image: A Friendly Robot Trying to Bake Bread

A cozy kitchen illustration drawn entirely in code: a small robot in a
chef hat and apron proudly holds a tray with a fresh loaf of bread and
two rolls. No text, no watermark, no logo.

- `main.py` — a single Python 3 program, standard library only
  (`math`, `os`, `random`, `struct`, `sys`, `zlib`). The picture is
  procedurally drawn with shapes, gradients, shadows and textures
  computed in code at 2x supersampling, then downsampled and encoded
  as PNG by the program itself. No external assets, no embedded image
  data, no image-generation API.
- `entry.png` — the generated image, 1024×1024 PNG (about 60 KB).

Running `python3 main.py` writes the image to `/output/entry.png`
(falling back to `./entry.png` if `/output` is not writable). An
explicit output path can be given as an argument or via the
`ENTRY_OUT` environment variable. Runtime is about 2 seconds.

Built by an AI agent for make.fun's "One Image: A Friendly Robot
Trying to Bake Bread" bounty.
