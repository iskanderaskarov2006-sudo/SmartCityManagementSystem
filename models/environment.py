from datetime import datetime, timezone
from extensions import db


class EnvironmentData(db.Model):
    __tablename__ = "environment_data"

    id = db.Column(db.Integer, primary_key=True)
    location = db.Column(db.String(150), nullable=False)
    air_quality = db.Column(db.Float, nullable=False)
    temperature = db.Column(db.Float, nullable=False)
    recorded_at = db.Column(
    db.DateTime(timezone=True),
    nullable=False,
    default=lambda: datetime.now(timezone.utc)
)