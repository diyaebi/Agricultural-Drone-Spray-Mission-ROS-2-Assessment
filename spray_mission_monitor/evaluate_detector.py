import argparse
import pandas as pd
from spray_mission_monitor.tank_detector import TankEmptyDetector


def run_evaluation(csv_path: str):
  df = pd.read_csv(csv_path)
  detector = TankEmptyDetector()

  disagreements = []
  detector_triggers = []

  for idx, row in df.iterrows():
    res = detector.update(
        rpm=float(row["spray_motor_rpm"]),
        flow_rate_ml_min=float(row["flow_rate_ml_min"]),
        dt_sec=1.0,
    )
    cc_empty = "empty" in str(row["status"]).lower()
    det_empty = bool(res["is_tank_empty"])

    if det_empty:
      detector_triggers.append((idx, row["time_ist"], row["status"]))

    if cc_empty != det_empty:
      disagreements.append((
          idx,
          row["time_ist"],
          row["status"],
          det_empty,
          row["spray_motor_rpm"],
          row["flow_rate_ml_min"],
      ))

  print(f"Total rows evaluated: {len(df)}")
  print(f"Revised detector fired count: {len(detector_triggers)}")
  print(f"CC vs. Revised Detector disagreements: {len(disagreements)}")
  print("\nSample disagreements (CC status vs. Revised Detector):")
  for item in disagreements[:15]:
    idx, t_str, cc_st, det_emp, rpm, flow = item
    print(
        f"  Row {idx:3d} ({t_str}): CC='{cc_st}' | Revised_Empty={det_emp} | RPM={rpm} | Flow={flow}"
    )
  print(
      f"\nCumulative sprayed volume across log: {detector.cumulative_sprayed_ml / 1000.0:.3f} L"
  )


def main():
  parser = argparse.ArgumentParser(
      description="Evaluate tank-empty detector across a CSV log."
  )
  parser.add_argument(
      "--csv", required=True, help="Path to spray_mission_assessment.csv"
  )
  args = parser.parse_args()
  run_evaluation(args.csv)


if __name__ == "__main__":
  main()
