# Working instructions

- This repository owns deterministic calibration, retargeting, temporal animation
  and rendering downstream of OpenSeeFace. Keep measurement, wearer normalization,
  character style, presentation cadence and physical LED mapping separate.
- Keep current style defaults unless directed otherwise. Preserve rest identity,
  readable closures, expression during speech and fast contact interruption.
- The controller uses current/past measurements only at 24 Hz. Presentation can
  hold poses at 24/12/6 fps. Do not add future phonemes or browser interpolation.
- Both anatomical side views share one timed pose. Keep side selection distinct
  from display mirroring, and mirror once. Output atlases use top-left BGR bytes.
- The user explicitly authorized publishing the current compiled runtime model,
  texture, style and visual panel layout in assets/current/. Keep its latest
  approved mouth correction. This exception does not include original source
  archives, import settings, wearer recordings/profiles or private notes; those
  stay under ignored local/. Never copy private continuity into public docs.
- Preserve original landmark indices when refining imported geometry. Deformation
  boundaries must not move stationary features through coarse masking triangles.
  Validate sparse blending and side/depth behavior in native and offscreen paths.
- ROS integration lives in infopcgood/proto-ros2. Consume its OSFData topic,
  screen ownership and interface messages. The standalone server must not bind
  UDP when the ROS receiver owns the port. Calibration HTTP hosts shared state.
- EGL contexts belong to the render worker thread. Keep one latest pending pose
  and one latest completed frame; no unbounded queues of old expressions.
- Read README.md, docs/PIPELINE.md and docs/STATUS.md for public interfaces and
  validation status. Private continuity belongs in local/private-notes/.
- Use meaningful input, contact, concurrency, rendering and ROS integration tests.
  Distinguish software Mesa/CI results from actual CM4, Hailo and LED measurements.
- Never fabricate a panel map. Validate physical strip order/count against the
  installed driver and use actual panel coordinates. Legacy backends remain usable.
- Publish with an expected branch SHA, inspect concurrent changes and never
  force-push over another change. No private files enter public CI artifacts.

- User boundary: leave existing ROS packages unchanged except for adding
  parameters in param_server_pkg or new definitions in interface_pkg. Keep all
  Prootface input/output adapters, tests and dependencies in prootface_pkg.

- Manual expression selection comes from external commands/buttons. Follow face
  is opt-in and uses sustained visible gestures from OpenSeeFace to select
  authored banks. Keep speech independent and preserve full contact and blinks.
  Keep manual selections during tracking loss. Automatic expressions return
  to neutral when valid tracking stops.
- Anchor expression banks in authored mouth targets. Do not replace their
  identity with curve-only fields to hide blending artifacts. Review mouths
  with neutral eyes and compare rest endpoints to the authored references.
  Keep emotion corrections independent of anterior articulation restraint.
- Display placement must preserve the approved source contours. Keep post-render
  feature placement consistent in native and browser paths, and distinguish a
  visual panel layout from a measured driver map. Never split one side's
  fabrication grid into anatomical halves without physical evidence.
- Seam contact is a rest/forward placement target. Mouths may detach during
  pullback; do not force continuous seam attachment or move the fixed nose.
  Keep lip-contact closure independent of feature placement.
- Keep neutral/happy eye-side mouth corners clear of the eyes. Localize that
  correction to the posterior mouth; preserve nose/front placement and other
  expressions. Setup and asset correction must be runnable from the repository
  against existing private assets. The authorized assets/current/ snapshot must
  also run directly from a checkout without another code ZIP or private download.

- Keep performance reporting bounded and identify the measurement boundary.
  Browser client work is not CM4 native work; driver send time is not photon
  latency. Latest-state polling must have at most one in-flight request.
  Preserve 24 Hz control and held 24/12/6 presentation when optimizing.
