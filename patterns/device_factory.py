from abc import ABC, abstractmethod

from models.devices import IoTDevice

# Creator
class DeviceFactory(ABC):

    @abstractmethod
    def create_device(self, name, location):
        pass


# Concrete Creator 1
class AirQualitySensorFactory(DeviceFactory):

    def create_device(self, name, location):
        return IoTDevice(
            name=name,
            device_type="Air Quality Sensor",
            location=location,
            status="Online"
        )


# Concrete Creator 2
class CameraFactory(DeviceFactory):

    def create_device(self, name, location):
        return IoTDevice(
            name=name,
            device_type="Camera",
            location=location,
            status="Online"
        )


# Concrete Creator 3
class MotionSensorFactory(DeviceFactory):

    def create_device(self, name, location):
        return IoTDevice(
            name=name,
            device_type="Motion Sensor",
            location=location,
            status="Online"
        )


# Concrete Creator 4
class TemperatureSensorFactory(DeviceFactory):

    def create_device(self, name, location):
        return IoTDevice(
            name=name,
            device_type="Temperature Sensor",
            location=location,
            status="Online"
        )
