# Dashboard Pro v2.2: local AMD hardware monitoring

No trainer/SpireHost changes. Dashboard refresh samples read-only Linux sysfs
counters directly, no sudo or GPU kernels. On a host with multiple AMD GPUs, the
device reporting the uniquely largest VRAM is selected; the PCI BDF is shown.
If the choice is ambiguous or wrong, use `--gpu-device <PCI-BDF>` (or DRM card
name) after checking `lspci -nn | grep -Ei 'VGA|3D|Display'`. Do not infer that
an integrated GPU is the discrete board from its card number.

- GPU busy %, VRAM used/total (MiB)
- Edge/core, junction/hotspot and memory temperatures if labeled by amdgpu
- Reported power (average preferred, instantaneous fallback)
- Fan RPM when available, and AMD CPU Tctl when available
- 30-minute wall-clock charts; exact values and timestamps on points
- `dashboard-pro.hardware.json` beside the HTML stores bounded sensor history
  (up to 7 days or 10,000 readings), independent from training metrics.
  History starts when sampling is enabled; absent counters are not zero.
  A single reading appears immediately, charts build as refreshes occur.

Start using the same dashboard command with `--watch 120` as before.
No telemetry-specific command is required. Use `--no-gpu-telemetry` to disable
new sampling. A missing/ambiguous GPU or inaccessible sensor does not stop the
dashboard; the existing host telemetry charts remain as fallback.

Tests: 7 new mock Linux hardware tests and 14 prior tests passed. The actual
RX 9070 XT is not connected to the shared test workspace, so correct PCI
selection and supported sensor values must be checked locally. Hardware reading
is a separate dashboard activity, and on-device training throughput has not
been benchmarked. If unwanted overhead occurs, disable the hardware sampler.
Do not commit generated hardware history into Git.
