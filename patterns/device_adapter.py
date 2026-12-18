from abc import ABC, abstractmethod

# Target Interface
class DeviceAdapter(ABC):

    @abstractmethod
    def get_status(self):
        pass


# External Device from Manufacturer A
class ManufacturerADevice:

    def get_connection_info(self):
        return {
            "connection": "connected"
        }


# External Device from Manufacturer B
class ManufacturerBDevice:

    def check_online(self):
        return True


# Adapter for Manufacturer A
class ManufacturerAAdapter(DeviceAdapter):

    def __init__(self, device):
        self.device = device

    def get_status(self):
        data = self.device.get_connection_info()

        connection = data.get("connection")

        if connection == "connected":
            return "Online"

        return "Offline"


# Adapter for Manufacturer B
class ManufacturerBAdapter(DeviceAdapter):

    def __init__(self, device):
        self.device = device

    def get_status(self):
        if self.device.check_online():
            return "Online"

        return "Offline"
