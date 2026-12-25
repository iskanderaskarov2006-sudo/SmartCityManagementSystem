from datetime import datetime, timedelta, timezone

from extensions import db
from models.traffic import TrafficLight
from patterns.traffic_strategy import TrafficController


class TrafficService:

    SIGNAL_DURATIONS = {
        "Red": 25,
        "Yellow": 3,
        "Green": 25
    }

    SIGNAL_SEQUENCE = ["Red", "Yellow", "Green"]

    def __init__(self, strategies):
        self.strategies = strategies

    def control_traffic(
        self,
        light,
        strategy_name,
        traffic_density,
        emergency_vehicle
    ):
        strategy = self.strategies.get(strategy_name)

        if strategy is None:
            return False

        controller = TrafficController(strategy)

        try:
            new_state = controller.control_traffic(
                light.current_state,
                traffic_density,
                emergency_vehicle
            )

            light.current_state = new_state

            if strategy_name == "fixed":
                light.fixed_timing_enabled = True

                duration = self.SIGNAL_DURATIONS.get(
                    light.current_state,
                    25
                )

                light.next_switch_at = (
                    datetime.now(timezone.utc)
                    + timedelta(seconds=duration)
                )

            else:
                light.fixed_timing_enabled = False
                light.next_switch_at = None

            db.session.commit()
            return True

        except ValueError:
            db.session.rollback()
            return False

        except Exception:
            db.session.rollback()
            raise

    def update_fixed_timing(self):
        now = datetime.now(timezone.utc)

        lights = TrafficLight.query.filter_by(
            fixed_timing_enabled=True,
            is_active=True
        ).all()

        for light in lights:

            if light.current_state not in self.SIGNAL_DURATIONS:
                light.current_state = "Red"

            if light.next_switch_at is None:
                light.next_switch_at = (
                    now + timedelta(
                        seconds=self.SIGNAL_DURATIONS[light.current_state]
                    )
                )
                continue

            next_switch = light.next_switch_at

            # SQLite may return a datetime without timezone information.
            if next_switch.tzinfo is None:
                next_switch = next_switch.replace(tzinfo=timezone.utc)

            # Process transitions even if the scheduler was delayed.
            while next_switch <= now:

                current_index = self.SIGNAL_SEQUENCE.index(
                    light.current_state
                )

                next_index = (
                    current_index + 1
                ) % len(self.SIGNAL_SEQUENCE)

                light.current_state = self.SIGNAL_SEQUENCE[next_index]

                next_switch += timedelta(
                    seconds=self.SIGNAL_DURATIONS[light.current_state]
                )

            light.next_switch_at = next_switch

        db.session.commit()
