import argparse
from datetime import datetime, timedelta, timezone
import os
import shutil

import pandas as pd
from rclpy.serialization import serialize_message
import rosbag2_py
from sensor_msgs.msg import NavSatFix
from std_msgs.msg import Float64, String


def parse_ist_to_ns(time_str: str, row_idx: int = 0) -> int:
  """Converts IST timestamp (MM:SS.d, HH:MM:SS, or full date) to epoch nanoseconds."""
  ist = timezone(timedelta(hours=5, minutes=30))
  s = str(time_str).strip()

  if s.count(":") == 1:
    parts = s.split(":")
    mins = int(parts[0])
    secs = float(parts[1])
    dt = datetime(2026, 1, 1, 0, 0, 0, tzinfo=ist) + timedelta(
        minutes=mins, seconds=secs
    )
    return int(dt.timestamp() * 1e9)

  for fmt in (
      "%Y-%m-%d %H:%M:%S.%f",
      "%Y-%m-%d %H:%M:%S",
      "%H:%M:%S.%f",
      "%H:%M:%S",
  ):
    try:
      dt = datetime.strptime(s, fmt)
      if dt.year == 1900:
        dt = dt.replace(year=2026, month=1, day=1)
      dt = dt.replace(tzinfo=ist)
      return int(dt.timestamp() * 1e9)
    except ValueError:
      continue

  dt = datetime(2026, 1, 1, 11, 0, 0, tzinfo=ist) + timedelta(seconds=row_idx)
  return int(dt.timestamp() * 1e9)


def create_topic(
    writer: rosbag2_py.SequentialWriter,
    topic_id: int,
    name: str,
    msg_type: str,
):
  topic_info = rosbag2_py.TopicMetadata(
      topic_id, name, msg_type, "cdr"
  )
  writer.create_topic(topic_info)


def convert_csv_to_bag(csv_path: str, bag_path: str, storage_id: str = "sqlite3"):
  if os.path.exists(bag_path):
    shutil.rmtree(bag_path)

  df = pd.read_csv(csv_path)

  storage_options = rosbag2_py.StorageOptions(
      uri=bag_path, storage_id=storage_id
  )
  converter_options = rosbag2_py.ConverterOptions(
      input_serialization_format="cdr", output_serialization_format="cdr"
  )

  writer = rosbag2_py.SequentialWriter()
  writer.open(storage_options, converter_options)

  create_topic(writer, 0, "/drone/gnss", "sensor_msgs/msg/NavSatFix")
  create_topic(writer, 1, "/drone/heading_deg", "std_msgs/msg/Float64")
  create_topic(writer, 2, "/drone/flow_sensor", "std_msgs/msg/Float64")
  create_topic(writer, 3, "/drone/flow_rate_ml_min", "std_msgs/msg/Float64")
  create_topic(writer, 4, "/drone/spray_motor_rpm", "std_msgs/msg/Float64")
  create_topic(writer, 5, "/drone/cc_status", "std_msgs/msg/String")

  for idx, row in df.iterrows():
    ts_ns = parse_ist_to_ns(row["time_ist"], row_idx=idx)
    sec = int(ts_ns // 1_000_000_000)
    nanosec = int(ts_ns % 1_000_000_000)

    gnss_msg = NavSatFix()
    gnss_msg.header.stamp.sec = sec
    gnss_msg.header.stamp.nanosec = nanosec
    gnss_msg.header.frame_id = "gps_link"
    gnss_msg.latitude = float(row["lat"])
    gnss_msg.longitude = float(row["lon"])
    writer.write("/drone/gnss", serialize_message(gnss_msg), ts_ns)

    for col, topic in [
        ("heading_deg", "/drone/heading_deg"),
        ("flow_sensor", "/drone/flow_sensor"),
        ("flow_rate_ml_min", "/drone/flow_rate_ml_min"),
        ("spray_motor_rpm", "/drone/spray_motor_rpm"),
    ]:
      msg = Float64()
      msg.data = float(row[col])
      writer.write(topic, serialize_message(msg), ts_ns)

    status_msg = String()
    status_msg.data = f"{row['time_ist']} | {row['status']}"
    writer.write("/drone/cc_status", serialize_message(status_msg), ts_ns)

  print(f"Converted {len(df)} samples into ROS 2 bag at: {bag_path}")


def main():
  parser = argparse.ArgumentParser(
      description="Convert drone spray CSV into a 1 Hz ROS 2 bag."
  )
  parser.add_argument(
      "--csv", required=True, help="Path to spray_mission_assessment.csv"
  )
  parser.add_argument(
      "--out", default="spray_mission_bag", help="Output ROS 2 bag directory"
  )
  parser.add_argument(
      "--storage", default="sqlite3", help="Bag storage plugin (default: sqlite3)"
  )
  args = parser.parse_args()
  convert_csv_to_bag(args.csv, args.out, args.storage)


if __name__ == "__main__":
  main()
