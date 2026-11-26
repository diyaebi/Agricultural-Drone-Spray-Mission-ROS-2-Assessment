This repo consists of the following tasks:

1.Telemetry Playback & Display (Task 1 & Task 4): A ROS 2 playback pipeline and UI/HUD display showing live telemetry alongside a side-by-side comparison of the CC's logged declaration and the Revised Detector's output.

2. Root-Cause Failure Analysis (Task 2.1): Data-driven explanation of why the original CC logic falsely declared the tank empty.

3. Corrected Tank-Empty Detector (Task 2.2): A sensor-constrained detection algorithm relying strictly on existing telemetry fields (no added float switches, load cells, or current sensors).

4. Full-Log Verification (Task 2.3): Sample-by-sample evaluation across the entire flight log, including both RTL events and cumulative sprayed volume tracking (8.060 L).
-----------------------------------------------------------------------------------------------------------------------
**Original CC False Trigger:**

The CC triggered RTL due to payload tank empty at 22:14–22:25 and 24:23–24:25 despite pump RPM remaining at 2864–3140 RPM and flow remaining steady at 2553–2775ml/min. The CC's empty-tank trigger fails to cross-check sustained pump speed against flow rate causing false "RTL due to payload tank empty" assertions.

-----------------------------------------------------------------------------------------------------------------------
**Revised Detector Logic & Parameters:**

1. Active Pump Condition: RPM >= <RPM_THRESHOLD> (ensures the pump is actually commanded/spinning before evaluating flow)

2. Low-Flow Threshold: Flow <= <FLOW_THRESHOLD> (protects against false positives during normal throttle/rate modulation while catching dry-run air cavitation)

3. Debounce Window: <TIME_CONSTANT_SEC> s (<N> consecutive samples) (protects against transient sloshing, air bubbles)
-----------------------------------------------------------------------------------------------------------------------
**Whole-Log Evaluation Summary:**
- **Evaluated Scope:** All 300 samples across `takeoff`, `transit`, `spraying normal`, `RTL due to payload tank empty`, and `landed`.
- **Cumulative Sprayed Volume:** `8.060 L` (integrated from flow_rate_ml_min).
- **Revised Detector Fired Count:** 0 since no genuine dry-tank condition occurred in this log (sustained active pump paired with zero/near-zero flow did not persist).
- **CC vs. Revised Detector Disagreements:** 19 samples where the CC triggered RTL while the revised detector held False:
  - First RTL Window (22:14–22:25):CC declared RTL due to payload tank empty : Revised Detector held False because spray_motor_rpm =2894–3140 RPM and flow_rate_ml_min= 2575–2775 mL/min;flow_sensor= 232–250 remained nominal.
  - Second RTL Window (24:23–24:29):CC declared RTL due to payload tank empty : Revised Detector held False because spray_motor_rpm=2864–3203 RPM and flow_rate_ml_min= 2553–2742 mL/min; flow_sensor=230–247 remained nominal.
