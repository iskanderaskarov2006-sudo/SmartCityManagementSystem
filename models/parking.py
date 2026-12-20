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


class ParkingReservation(db.Model):
    __tablename__ = "parking_reservations"

    id = db.Column(db.Integer, primary_key=True)

    parking_spot_id = db.Column(
        db.Integer,
        db.ForeignKey("parking_spots.id"),
        nullable=False
    )

    customer_name = db.Column(
        db.String(100),
        nullable=False
    )

    start_time = db.Column(
        db.DateTime,
        nullable=False
    )

    end_time = db.Column(
        db.DateTime,
        nullable=False
    )

    total_price = db.Column(
        db.Float,
        nullable=False
    )

    status = db.Column(
        db.String(20),
        nullable=False,
        default="Active"
    )

    parking_spot = db.relationship(
    "ParkingSpot",
    backref=db.backref(
        "reservations",
        lazy=True,
        cascade="all, delete-orphan"
    )
)
