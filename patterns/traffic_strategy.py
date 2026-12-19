from abc import ABC, abstractmethod


class TrafficStrategy(ABC):

    VALID_STATES = {"Red", "Green", "Yellow"}
    VALID_DENSITIES = {"Low", "Medium", "High"}

    def validate_input(self, current_state, traffic_density):
        if current_state not in self.VALID_STATES:
            raise ValueError("Invalid traffic light state")

        if traffic_density not in self.VALID_DENSITIES:
            raise ValueError("Invalid traffic density")

    @abstractmethod
    def calculate_signal(
        self,
        current_state,
        traffic_density,
        emergency_vehicle
    ):
        pass


class FixedTimingStrategy(TrafficStrategy):

    def calculate_signal(
        self,
        current_state,
        traffic_density,
        emergency_vehicle
    ):
        self.validate_input(current_state, traffic_density)

        signal_sequence = ["Red", "Green", "Yellow"]

        current_index = signal_sequence.index(current_state)

        next_index = (current_index + 1) % len(signal_sequence)

        return signal_sequence[next_index]


class TrafficDensityStrategy(TrafficStrategy):

    def calculate_signal(
        self,
        current_state,
        traffic_density,
        emergency_vehicle
    ):
        self.validate_input(current_state, traffic_density)

        if traffic_density == "High":
            return "Green"

        elif traffic_density == "Medium":

            if current_state == "Yellow":
                return "Green"

            return "Yellow"

        return "Red"


class EmergencyPriorityStrategy(TrafficStrategy):

    def calculate_signal(
        self,
        current_state,
        traffic_density,
        emergency_vehicle
    ):
        self.validate_input(current_state, traffic_density)

        if emergency_vehicle:
            return "Green"

        if traffic_density == "High":
            return "Green"

        elif traffic_density == "Medium":
            return "Yellow"

        return "Red"


class TrafficController:

    def __init__(self, strategy):
        self.strategy = strategy

    def set_strategy(self, strategy):
        self.strategy = strategy

    def control_traffic(
        self,
        current_state,
        traffic_density,
        emergency_vehicle
    ):
        return self.strategy.calculate_signal(
            current_state,
            traffic_density,
            emergency_vehicle
        )
