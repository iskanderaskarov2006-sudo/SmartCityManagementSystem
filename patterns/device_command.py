from abc import ABC, abstractmethod

from extensions import db


# Command Interface
class DeviceCommand(ABC):

    @abstractmethod
    def execute(self):
        pass


# Receiver
class DeviceReceiver:

    def __init__(self, device):
        self.device = device

    def turn_on(self):
        self.device.status = "Online"
        db.session.commit()

    def turn_off(self):
        self.device.status = "Offline"
        db.session.commit()


# Concrete Command 1
class TurnOnDeviceCommand(DeviceCommand):

    def __init__(self, receiver):
        self.receiver = receiver

    def execute(self):
        self.receiver.turn_on()


# Concrete Command 2
class TurnOffDeviceCommand(DeviceCommand):

    def __init__(self, receiver):
        self.receiver = receiver

    def execute(self):
        self.receiver.turn_off()


# Invoker
class DeviceCommandInvoker:

    def __init__(self):
        self.command = None

    def set_command(self, command):
        self.command = command

    def execute_command(self):
        if self.command is None:
            raise ValueError("No command has been set")

        self.command.execute()
