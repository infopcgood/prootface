# Runnable panel review

The repository includes the current corrected model, texture, style, all five
expression banks and visual panel layout in assets/current. For an initial checkout:

```sh
git clone https://github.com/infopcgood/prootface.git
cd prootface
python3 -m prootface.demo --port 8081
```

For an existing checkout, stop its server, run git pull --ff-only, then run
the Python command again. No preparation or separate asset download is needed.
The included six-second motion sample is scripted through the causal 24 Hz
Animator; it contains no wearer recording. Source avatar archives, private
import settings and wearer profiles remain outside Git.

Open http://127.0.0.1:8081. Choose another --port if it is occupied.
The server needs Python 3.10+ and its standard library. The browser needs WebGL.
No ROS, camera, LED driver, Blender, inference model or pip install is needed
when running from the repository checkout.

Neutral/happy rear corners are lowered by two LED rows, tapering to
zero before the front lip. The Lower eye-side mouth corners checkbox compares the
same pose with/without the correction; it does not move the nose or entire mouth.
Other mouth expressions retain their previous vertical profile. Restart the
server after preparing assets so mouth-expression weights use the updated code.

For separately managed assets or a different corner drop, prepare a private
working copy and select it explicitly:

```sh
python3 -m prootface.prepare_demo --assets assets/current --corner-rows 2
python3 -m prootface.demo --assets local/panel-demo --port 8081
```

Replace assets/current with your existing private assets folder if needed.
Preparation is repeatable, preserves its source, and never copies calibration.
Use --corner-rows 0 to disable the correction or --output for another working
directory. Select that directory with the demo's --assets option.

An assets folder contains character.json, its PNG texture, poses.json,
panel-layout.json and optional style.json. The visual layout declares
visual_layout_only=true, physical LED center positions, frame_size, and a fixed
fit with mm_per_pixel and offset_mm. It is not a physical driver map. A complete
fabrication layout is not automatically split into two anatomical displays.

Pose replay runs at 24 Hz. Presentation may hold frames at 24, 12 or 6 fps.
Pause holds the replay pose while expression transitions continue. Manual
checks expose closed, open, wide and rounded controls. Expression buttons use
the existing external-command API.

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
python3 -m prootface.demo --port 8081 --udp-port 11573
```

Choose Live UDP, then click **Follow face**. Configure the tracker to send to
127.0.0.1:11573 on the machine running the demo. A held smile selects happy.
A held frown selects sad, and a frown with lowered brows selects angry.
The face crossfades while speech and blinks continue. An expression button
pauses automatic selection until you click **Follow face** again. Follow face
uses sustained normalized tracker cues. Calibrating first helps it respond to
your natural resting face and smile.

The Tracking/calibration link opens the original five-stage calibration UI at
/index.html. Save a wearer profile before evaluating real input. Without
--udp-port no UDP socket is created. Do not run a second receiver on an occupied
port; the existing ROS receiver continues to own its socket independently.

The same corrected character/texture can be used by the ROS renderer with an
updated core. The visual panel layout supplied for the demo must not be passed
to a hardware driver as its wiring map.

## Measure lag

The Performance section reports controller/received/display rates and client
render/request p95. Download measurements during the problem. This browser uses
fixed source resolution and requests only the latest state; no old-pose queue
is retained. See [PERFORMANCE.md](PERFORMANCE.md) for loopback/network probes,
native CM4 benchmarks and ROS display-stage timings.

A restarted server changes its instance identifier, so the panel client accepts
the new sequence immediately instead of waiting for the old counter to catch up.
