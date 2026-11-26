import threading
import matplotlib.animation as animation
import matplotlib.pyplot as plt
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import NavSatFix
from spray_mission_monitor.tank_detector import TankEmptyDetector
from std_msgs.msg import Float64, String


class MissionVisualizerNode(Node):

  def __init__(self):
    super().__init__("mission_visualizer")
    self.lock = threading.Lock()
    self.detector = TankEmptyDetector()

    self.latest_lat = None
    self.latest_lon = None
    self.latest_heading = 0.0
    self.latest_flow_pulse = 0.0
    self.latest_flow_rate = 0.0
    self.latest_rpm = 0.0
    self.latest_cc_status = "WAITING..."

    self.sample_idx = []
    self.lats = []
    self.lons = []
    self.headings = []
    self.flow_pulses = []
    self.flow_rates = []
    self.rpms = []
    self.step_count = 0

    self.detector_state = {
        "is_tank_empty": False,
        "dry_streak_sec": 0,
        "cumulative_sprayed_ml": 0.0,
        "est_remaining_ml": 10000.0,
    }

    self.create_subscription(NavSatFix, "/drone/gnss", self.gnss_cb, 10)
    self.create_subscription(
        Float64, "/drone/heading_deg", self.heading_cb, 10
    )
    self.create_subscription(
        Float64, "/drone/flow_sensor", self.flow_pulse_cb, 10
    )
    self.create_subscription(
        Float64, "/drone/flow_rate_ml_min", self.flow_rate_cb, 10
    )
    self.create_subscription(
        Float64, "/drone/spray_motor_rpm", self.rpm_cb, 10
    )
    self.create_subscription(String, "/drone/cc_status", self.status_cb, 10)

  def gnss_cb(self, msg: NavSatFix):
    with self.lock:
      self.latest_lat = msg.latitude
      self.latest_lon = msg.longitude

  def heading_cb(self, msg: Float64):
    with self.lock:
      self.latest_heading = msg.data

  def flow_pulse_cb(self, msg: Float64):
    with self.lock:
      self.latest_flow_pulse = msg.data

  def flow_rate_cb(self, msg: Float64):
    with self.lock:
      self.latest_flow_rate = msg.data

  def rpm_cb(self, msg: Float64):
    with self.lock:
      self.latest_rpm = msg.data

  def status_cb(self, msg: String):
    with self.lock:
      self.latest_cc_status = msg.data
      if self.latest_lat is None:
        return
      self.step_count += 1
      self.detector_state = self.detector.update(
          rpm=self.latest_rpm, flow_rate_ml_min=self.latest_flow_rate, dt_sec=1.0
      )
      self.sample_idx.append(self.step_count)
      self.lats.append(self.latest_lat)
      self.lons.append(self.latest_lon)
      self.headings.append(self.latest_heading)
      self.flow_pulses.append(self.latest_flow_pulse)
      self.flow_rates.append(self.latest_flow_rate)
      self.rpms.append(self.latest_rpm)


def run_gui(node: MissionVisualizerNode):
  plt.style.use("seaborn-v0_8-darkgrid")
  fig = plt.figure(figsize=(15, 9))
  gs = fig.add_gridspec(4, 2, width_ratios=[1.1, 1.4], hspace=0.45, wspace=0.25)

  ax_map = fig.add_subplot(gs[:, 0])
  ax_flow = fig.add_subplot(gs[0, 1])
  ax_pulse = fig.add_subplot(gs[1, 1])
  ax_rpm = fig.add_subplot(gs[2, 1])
  ax_hdg = fig.add_subplot(gs[3, 1])

  banner = fig.suptitle(
      "Waiting for ROS 2 Bag Playback...", fontsize=12, fontweight="bold"
  )

  def update_plots(_frame):
    with node.lock:
      if not node.sample_idx:
        return
      t = list(node.sample_idx)
      lats = list(node.lats)
      lons = list(node.lons)
      flow = list(node.flow_rates)
      pulse = list(node.flow_pulses)
      rpm = list(node.rpms)
      hdg = list(node.headings)
      cc_status = node.latest_cc_status
      det = dict(node.detector_state)

    rev_text = (
        "TANK EMPTY"
        if det["is_tank_empty"]
        else f"OK (dry={int(det['dry_streak_sec'])}s)"
    )
    cc_alert = "EMPTY" in cc_status.upper() or "RTL" in cc_status.upper()
    banner.set_text(
        f"t={t[-1]}s | CC: [{cc_status}] | Revised Detector: [{rev_text}] | "
        f"Sprayed: {det['cumulative_sprayed_ml']/1000:.2f} L (Est. Rem: {det['est_remaining_ml']/1000:.2f} L)"
    )
    banner.set_color(
        "crimson" if (det["is_tank_empty"] or cc_alert) else "darkgreen"
    )

    ax_map.clear()
    ax_map.plot(
        lons, lats, color="steelblue", linewidth=1.5, alpha=0.75, label="Path"
    )
    sp_lon = [lo for lo, fl in zip(lons, flow) if fl > 150]
    sp_lat = [la for la, fl in zip(lats, flow) if fl > 150]
    ax_map.scatter(
        sp_lon, sp_lat, color="limegreen", s=12, label="Flow > 150 mL/min"
    )
    ax_map.scatter(
        lons[-1], lats[-1], color="red", s=65, zorder=5, label="Current Pos"
    )
    ax_map.set_title("GNSS Trajectory")
    ax_map.set_xlabel("Longitude (deg)")
    ax_map.set_ylabel("Latitude (deg)")
    ax_map.ticklabel_format(useOffset=False, style="plain")
    ax_map.legend(loc="upper right", fontsize=8)

    ax_flow.clear()
    ax_flow.plot(t, flow, color="teal", linewidth=1.5)
    ax_flow.axhline(
        150.0,
        color="red",
        linestyle="--",
        linewidth=1,
        label="150 mL/min Threshold",
    )
    ax_flow.set_ylabel("mL/min")
    ax_flow.set_title("Flow Rate")
    ax_flow.legend(loc="upper right", fontsize=7)

    ax_pulse.clear()
    ax_pulse.plot(t, pulse, color="darkcyan", linewidth=1.5)
    ax_pulse.set_ylabel("Pulses")
    ax_pulse.set_title("Flow Sensor")

    ax_rpm.clear()
    ax_rpm.plot(t, rpm, color="darkorange", linewidth=1.5)
    ax_rpm.axhline(
        1500.0, color="gray", linestyle="--", linewidth=1, label="1500 RPM Gate"
    )
    ax_rpm.set_ylabel("RPM")
    ax_rpm.set_title("Spray Motor RPM")
    ax_rpm.legend(loc="upper right", fontsize=7)

    ax_hdg.clear()
    ax_hdg.plot(t, hdg, color="purple", linewidth=1.5)
    ax_hdg.set_ylabel("Deg")
    ax_hdg.set_xlabel("Elapsed Samples (s)")
    ax_hdg.set_title("Heading")

  _ani = animation.FuncAnimation(
      fig, update_plots, interval=250, cache_frame_data=False
  )
  plt.show()


def main(args=None):
  rclpy.init(args=args)
  node = MissionVisualizerNode()
  spin_thread = threading.Thread(
      target=rclpy.spin, args=(node,), daemon=True
  )
  spin_thread.start()
  try:
    run_gui(node)
  except KeyboardInterrupt:
    pass
  finally:
    node.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":
  main()
