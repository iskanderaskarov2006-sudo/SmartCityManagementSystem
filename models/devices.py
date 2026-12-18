from datetime import datetime, timezone
from extensions import db


class IoTDevice(db.Model):
    __tablename__ = "iot_devices"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    device_type = db.Column(db.String(50), nullable=False)
    location = db.Column(db.String(150), nullable=False)
    status = db.Column(
    db.String(20),
    nullable=False,
    default="Online"
)
created_at = db.Column(
    db.DateTime(timezone=True),
    nullable=False,
    default=lambda: datetime.now(timezone.utc)
)