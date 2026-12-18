from abc import ABC, abstractmethod

from extensions import db
from models.notifications import Notification


# Observer interface
class Observer(ABC):

    @abstractmethod
    def update(self, message):
        pass


# Concrete Observer
class NotificationObserver(Observer):

    def update(self, message):
        notification = Notification(message=message)

        db.session.add(notification)
        db.session.commit()


# Subject
class DeviceSubject:

    def __init__(self):
        self._observers = []

    def attach(self, observer):
        if observer not in self._observers:
            self._observers.append(observer)

    def detach(self, observer):
        if observer in self._observers:
            self._observers.remove(observer)

    def notify(self, message):
        for observer in self._observers:
            observer.update(message)
