from extensions import db


class ParkingSpot(db.Model):
    __tablename__ = "parking_spots"

    id = db.Column(db.Integer, primary_key=True)

    location = db.Column(
        db.String(150),
        nullable=False
    )

    status = db.Column(
        db.String(20),
        nullable=False,
        default="Available"
    )

    price_per_hour = db.Column(
        db.Float,
        nullable=False,
        default=0.0
    )
