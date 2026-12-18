from extensions import db

from patterns.traffic_strategy import TrafficController


class TrafficService:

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
            db.session.commit()

            return True

        except ValueError:
            db.session.rollback()
            return False

        except Exception:
            db.session.rollback()
            raise
