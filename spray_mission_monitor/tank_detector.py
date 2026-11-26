from dataclasses import dataclass


@dataclass
class DetectorConfig:
  pump_active_rpm_min: float = 1500.0
  low_flow_threshold_ml_min: float = 150.0
  priming_grace_sec: int = 3
  empty_confirm_sec: int = 4
  recovery_confirm_sec: int = 3
  nominal_tank_ml: float = 10000.0


class TankEmptyDetector:
  """Detects sustained dry/starved pumping using only RPM, flow rate, and dt."""

  def __init__(self, config: DetectorConfig = DetectorConfig()):
    self.cfg = config
    self.pump_on_sec = 0
    self.dry_streak_sec = 0
    self.wet_streak_sec = 0
    self.is_tank_empty = False
    self.cumulative_sprayed_ml = 0.0

  def update(
      self, rpm: float, flow_rate_ml_min: float, dt_sec: float = 1.0
  ) -> dict:
    if flow_rate_ml_min > 0:
      self.cumulative_sprayed_ml += max(0.0, flow_rate_ml_min) * (dt_sec / 60.0)

    pump_active = rpm >= self.cfg.pump_active_rpm_min

    if not pump_active:
      self.pump_on_sec = 0
      self.dry_streak_sec = 0
      self.wet_streak_sec = 0
    else:
      self.pump_on_sec += dt_sec
      if self.pump_on_sec > self.cfg.priming_grace_sec:
        if flow_rate_ml_min <= self.cfg.low_flow_threshold_ml_min:
          self.dry_streak_sec += dt_sec
          self.wet_streak_sec = 0
        else:
          self.wet_streak_sec += dt_sec
          self.dry_streak_sec = 0

      if self.dry_streak_sec >= self.cfg.empty_confirm_sec:
        self.is_tank_empty = True
      elif self.wet_streak_sec >= self.cfg.recovery_confirm_sec:
        self.is_tank_empty = False

    est_remaining_ml = max(
        0.0, self.cfg.nominal_tank_ml - self.cumulative_sprayed_ml
    )
    return {
        "is_tank_empty": self.is_tank_empty,
        "dry_streak_sec": self.dry_streak_sec,
        "cumulative_sprayed_ml": self.cumulative_sprayed_ml,
        "est_remaining_ml": est_remaining_ml,
    }
