# Dashboard Pro 2.3 — hardware monitoring

- Hardware sampling remains outside the trainer; no policy, checkpoint, or training configuration changes.
- GPU edge, hotspot, memory temperature and CPU control temperature are plotted separately when available. Thermal reference uses the lower positive driver-reported maximum/critical value, with an amber caution reference 10 °C below it. This margin is a monitoring policy, not a manufacturer specification.
- VRAM pressure reference is 90% of reported capacity. Power cap is informational. High GPU utilization is expected in training.
- Health summary shows current readings and sampled peaks over the preceding 30 minutes; unavailable readings/limits are not assumed safe.
- The existing hardware sidecar and historical training metrics are retained. Restart only the dashboard watcher to install. With a 120-second watch interval, brief excursions can be missed. No alarm or automatic stop is implemented.
- Verify locally that the intended discrete GPU is selected and that the plotted limits agree with the driver. Unit tests exercise simulated sensors and missing values; actual hardware was not available in the development environment.

Run the new tests from py/ with python -B -m pytest -q tests/test_dashboard_pro_limits.py.
