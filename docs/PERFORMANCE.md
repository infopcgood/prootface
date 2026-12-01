# Measure on the actual machine

The panel review runs its Python controller on the server and its WebGL/Canvas
renderer in the viewing browser. Opening a CM4 URL on another computer uses that
computer for rendering. It is not a benchmark of native CM4 rendering or LEDs.

## Browser review

Update the checkout and restart the demo. Expand Performance and download the
JSON while the lag is happening. Measurements are bounded; no recording is saved.

| Measurement | Interpretation |
| --- | --- |
| Controller Hz | Server ticks per second over the last five seconds; target 24 |
| Received Hz | Distinct latest states delivered to the browser |
| Displayed fps | Actual browser renders, including both sides |
| Both-side render p95 | Full client render work; compare with 41.7 ms at 24 fps |
| scene_submit | Per-side mesh building, GL submission and Canvas placement |
| copy_readback | Per-side pixel copy/readback; may wait for queued GPU work |
| panel_draw | Per-side LED sampling and preview drawing |
| state_request | Server work, round trip, parsing and client scheduling; not pure network latency |
| graphics | Renderer reported by the viewing browser |

If the controller stays near 24 Hz but browser render p95 exceeds its budget,
the preview is overloaded on the viewing computer. If state requests are slow
while rendering is cheap, probe the server over loopback and from the other
computer to distinguish server load from the route. Browser scheduling can also
increase measured request time. A low delivered rate alone does not prove the
network or CM4 CPU is at fault.

The review now renders source images at the declared panel frame size,
independent of display DPI. Equal corner shifts are copied as contiguous runs
instead of one Canvas operation per column. Single, non-overlapping latest-state
requests prevent an old-pose stream from accumulating behind a slow renderer.
Animation remains causal at 24 Hz; 12/6 fps holds are unchanged.

On the CM4, then optionally on the other computer with its CM4 URL:

```sh
python3 -m prootface.measure --url http://127.0.0.1:8081 --seconds 10 --output local/http-measurement.json
```

Keep the browser open to reproduce the load. Compare the saved request timings,
observed controller progress and controller_work/controller_interval metrics.
The probe does not compare clocks across computers.

## Native CM4 renderer

Install the render extra and EGL dependencies described in README, in the same
Python environment used by ROS. Run this on the CM4:

```sh
python3 -m prootface.benchmark --frames 120 --output local/native-256.json
python3 -m prootface.benchmark --frames 120 --side-width 128 --side-height 72 --output local/native-128.json
```

The benchmark uses the current model and the causal Animator, cycles expressions,
and reports the actual EGL renderer, unpaced throughput and p50/p95 stage times.
It excludes camera inference, browser, ROS transport and LED sending. The frame
budget is 41.7 ms at 24 fps, 83.3 at 12 and 166.7 at 6; other pipeline stages also
need headroom. Smaller virtual dimensions must be matched by the hardware map.

mesh_blend measures sparse deformation; draw_readback includes GL submission,
GPU/software execution and blocking readback; display_placement measures the
nose/mouth/corner compositor. These are CPU wall timings, not isolated GPU timers.
The report's graphics renderer identifies the actual implementation; a software
renderer must not be mistaken for CM4 GPU acceleration.

## Native ROS output

The new package uses the existing dispatcher and Image interface. See its
[setup and wiring instructions](https://github.com/infopcgood/proto-ros2/tree/master/src/prootface_pkg).
The current model is selected automatically from the editable core checkout.

```sh
ros2 launch prootface_pkg face.launch.py input_mode:=replay backend:=none start_receiver:=false
ros2 topic echo /prootface/performance --once
```

Use backend:=ws with the actual combined two-panel map and installed driver strip
count for LED output. Use start_dispatcher:=false if a dispatcher already runs.
The existing legacy face producer must yield ownership; only one process should
control smileds at a time. No existing package is modified.

The same face report is at http://127.0.0.1:8080/api/performance. It contains
controller timings, native renderer stages, render queue wait, replaced pending/
ready counts, stale drops, frame packing, ROS publish time and pose age at the
publisher. The display reports mapping, leds_set, leds_send, received/sent rates
on /prootface/display_performance. Receive rate is not guaranteed photon rate:
the driver may buffer output. The existing Image has no timestamp, so these
reports do not claim camera-to-light or publisher-to-panel latency.

With the real pipeline running, inspect CPU and memory with top -H -p PID.
On Linux, inspect /proc/PID/status and CPU temperature/throttling using the
platform's available monitoring tools. Test native output with the browser
closed, then opened. This separates preview overhead from display throughput.
Hailo is not involved in these rendering stages.
