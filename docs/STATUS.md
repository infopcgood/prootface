# Integration status

## Implemented

- Shared validated observation construction for UDP and ROS OSFData.
- Decoded-measurement ingestion and calibration HTTP hosting without a UDP socket.
- Headless EGL/GLES schema-2 atlas renderer, depth/texture handling and BGR readback.
- Latest-only render worker with graphics-thread ownership and bounded handoff.
- ROS node, startup screen-control request, 24 Hz controller and 24/12/6 fps output.
- Existing Image transport carrying synchronized, independently projected sides.
- Atlas-aware WS backend with explicit coordinate mapping and RGB conversion.
- Optional package-owned input adapter: datagram validation, multi-face support
  and clean shutdown; existing receiver code remains unchanged.
- Explicit ROS launch configuration; legacy renderer/backends remain available.

## Validation checkpoint

Local core suite: 88 tests passed. Browser geometry suite: 20 tests passed.
Pure LED-map suite: 3 tests passed. Package
wheel creation succeeded and includes only the public Python package. EGL tests
exercise original synthetic geometry, side selection, one mirror, depth and BGR.

The initial ROS Jazzy build covered seven packages; the isolated integration
now builds only the unchanged interface/dispatcher packages and prootface_pkg. The real
runtime suite passed UDP/message conversion, EGL rendering, calibration HTTP and
profile saving, dispatcher ownership, driver-byte output and an installed-launch
smoke test. It uses original synthetic geometry and a recording hardware driver.
See the [integration workflow](https://github.com/infopcgood/proto-ros2/actions/workflows/prootface-integration.yml)
for pinned core revisions and the status of each ROS commit.

Review hardening adds transactional command validation, shared Python/HTTP style
bounds, stale-contact clearing, monotonic measurement selection, strict sparse
indices, and cleanup after graphics/ROS failures. Runtime interfaces are listed
in [API.md](API.md). Startup-only ROS settings are explicitly read-only; shared
input queues retain a multi-face burst before filtering. Additional Jazzy tests
cover that burst and steady watchdog progress while simulated ROS time is paused.

## Device-dependent work

The actual dense panel coordinate file and a matching smileds driver build are
required for physical WS output. No driver wiring map is inferred or bundled;
the included fabrication coordinates are for visual review only.
CM4 performance, Hailo deployment, wearer tracking and LED output still require
on-device validation. Software Mesa and synthetic-driver tests do not establish
those results. Private continuity and asset details are not part of public docs.

## Existing-package boundary

The ROS integration restores all pre-existing package trees to their revision
before Prootface work. Its optional input, preview, atlas modules and associated
tests now live in prootface_pkg. The only permitted future changes to existing
packages are adding parameters in param_server_pkg or adding new interface
definitions in interface_pkg. Existing behavior and definitions remain intact.

## Externally selected expressions

Implemented expression-specific closed/open/wide/round banks, independent eye
and mouth selection, 24 Hz preset transitions, latched external commands and
optional timed returns. Both generic renderers consume the same sparse context
weights. New tests cover bank reconstruction, front restraint, contact, blinks,
interruption, persistence, invalid commands and HTTP selection. Non-neutral
expressions require compiled banks. The current compiled runtime model is now
included in assets/current at the owner's request, with all five banks. Original
source archives, import mappings and wearer recordings remain private.

Expression compilation now requires an authored mouth source. Authored shape
corrections and their rest cancellation remain independent of anterior speech
restraint; optional articulation scaling uses separate motion targets. Endpoint
tests cover that separation at multiple restraint values. The review tool keeps
eyes neutral in the comparison by default so mouth identity can be judged.

## Display placement and runnable review

Optional post-render regions move complete emitted features without changing
the authored geometry or target deltas. Native/Canvas tests cover reflection,
source preservation, zero-placement recovery and emission union. The standalone
panel demo adds recorded replay, external expression buttons, before/after
placement, held presentation rates and optional UDP input; replay does not bind
a tracker socket. Visual layout files are separate from physical wiring maps.

Pose-driven display offsets permit mouth retraction from a seam target while
the nose stays fixed. Tests cover current-pose motion, contact independence,
opposite-side reflection, zero-placement recovery and the browser comparison
toggle. Existing assets without pose_offsets retain their static placement.

Repository preparation creates corrected private assets in an ignored working
folder. Schema-3 column profiles lower only neutral/happy rear corners while
preserving the front lip, nose, lip closure and other expressions. Synthetic
tests cover side reflection, emission preservation, expression selection and
repeatable preparation without modifying source assets or copying calibration.

The repository includes the current corrected mesh, matching texture, style and
visual panel layout. Its 24 Hz sample is generated from scripted controls and
contains no wearer recording. A fresh checkout runs the panel demo directly;
the preparation command remains available for separately managed private assets.

## Performance diagnostics and native replay

Browser review uses fixed source resolution, contiguous corner-copy runs and
latest-only HTTP pulls. It reports local stage times and actual display rate.
HTTP reports bounded controller timings; native EGL and RenderWorker add stage,
queue and drop metrics. CLI probes measure HTTP/controller progress or unpaced
native rendering with the published model. ROS adds replay of that sample,
current-model defaults, producer/driver metrics and explicit map conversion.
CM4 throughput and real LED latency still require device measurements; CI checks
software behavior and original synthetic driver output only.
