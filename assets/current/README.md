# Current visor model

This is the current compiled visor model, published at the repository owner's
request. The character geometry and texture derive from the supplied Triwave
protogen model; the original avatar artwork is not original Prootface artwork.
Prootface adds the runtime speech/expression banks and display corrections.

- character.json and character.png: compiled mesh, authored expression targets,
  texture, forward placement, mouth pullback and lower neutral/happy rear corners.
- style.json: current articulation style, including the preferred lower lip.
- panel-layout.json: complete fabrication coordinates and fixed visual fit for
  each side. This is a visual layout, not a hardware wiring map.
- poses.json: six seconds of scripted controls passed through the causal 24 Hz
  Animator. This is not a wearer recording or OpenSeeFace measurement sample.
- manifest.json: format versions, sample origin and file digests.

From the repository root, run:

```sh
python3 -m prootface.demo --port 8081
```

Open http://127.0.0.1:8081. Expression buttons work during replay; manual controls
isolate mouth shapes. Use --udp-port 11573 and Live UDP for OpenSeeFace input.
Wearer calibration, original Blender archives, import settings and private
recordings are not included. Saved calibration.json is ignored by Git.
