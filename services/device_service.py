from extensions import db

from patterns.device_command import (
    DeviceReceiver,
    TurnOnDeviceCommand,
    TurnOffDeviceCommand,
    DeviceCommandInvoker
)


class DeviceService:

    def __init__(self, factories, device_subject):
        self.factories = factories
        self.device_subject = device_subject

    def add_device(self, name, device_type, location):

        factory = self.factories.get(device_type)

        if not name or not location or factory is None:
            return False

        try:
            new_device = factory.create_device(name, location)

            db.session.add(new_device)
            db.session.commit()

            return True

        except Exception:
            db.session.rollback()
            raise

    def toggle_device(self, device):

        old_status = device.status

        receiver = DeviceReceiver(device)
        invoker = DeviceCommandInvoker()

        if old_status == "Online":
            command = TurnOffDeviceCommand(receiver)

        elif old_status == "Offline":
            command = TurnOnDeviceCommand(receiver)

        else:
            return False

        try:
            invoker.set_command(command)
            invoker.execute_command()

            message = (
                f"Device '{device.name}' changed status "
                f"from {old_status} to {device.status}."
            )

            self.device_subject.notify(message)

            return True

        except Exception:
            db.session.rollback()
            raise

    def delete_device(self, device):

        try:
            db.session.delete(device)
            db.session.commit()

            return True

        except Exception:
            db.session.rollback()
            raise
