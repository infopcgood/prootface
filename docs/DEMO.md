# Runnable panel review

```sh
python -m prootface.demo --assets /path/to/private/demo/assets
```

Open http://127.0.0.1:8080. Use --port 8081 if another server owns that port.
The server needs Python 3.10+ and its standard library. The browser needs WebGL.
No ROS, camera, LED driver, Blender, inference model or pip install is needed
when the Python package is included in a private demo bundle.

The private assets folder contains character.json, its PNG texture, poses.json,
panel-layout.json and optional style.json. Character geometry and recordings
are never included in this public repository or CI. The visual layout declares
visual_layout_only=true, physical LED center positions, frame_size, and a fixed
fit with mm_per_pixel and offset_mm. It is not a physical driver map. A complete
fabrication layout is not automatically split into two anatomical displays.

Recorded replay runs at 24 Hz. Presentation may hold frames at 24, 12 or 6 fps.
Pause holds the recorded pose while expression transitions continue. Manual
checks expose closed, open, wide and rounded controls. Expression buttons use
the existing external-command API. No emotion inference occurs.

Before/after and independent forward-placement sliders affect only the browser
review. The corrected character metadata is the runtime default. Original
geometry, blendshape deltas, texture and speech timing are unchanged. The native
and browser renderers apply the same post-render display placement. Physical
panel sampling clips emitting shapes at its populated edge; it cannot fill an
unpopulated seam or establish an installed mounting angle.

Rest/forward placement is a target, not a continuous attachment. When a private
character supplies pose_offsets, the mouth may leave a gap while retracting;
a separate nose region stays fixed. The Allow mouth pullback checkbox compares
this motion with static placement using the same rendered pose. It starts on.

For optional OpenSeeFace input:

```sh
python -m prootface.demo --assets /path/to/private/demo/assets --udp-port 11573
```

Choose Live UDP. Configure the tracker to send to 127.0.0.1:11573. The
Tracking/calibration link opens the original five-stage calibration UI at
/index.html. Save a wearer profile before evaluating real input. Without
--udp-port no UDP socket is created. Do not run a second receiver on an occupied
port; the existing ROS receiver continues to own its socket independently.

The same corrected character/texture can be used by the ROS renderer with an
updated core. The visual panel layout supplied for the demo must not be passed
to a hardware driver as its wiring map.
