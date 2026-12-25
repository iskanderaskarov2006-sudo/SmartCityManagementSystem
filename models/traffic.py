from extensions import db


class TrafficLight(db.Model):
    __tablename__ = "traffic_lights"

    id = db.Column(db.Integer, primary_key=True)

    location = db.Column(
        db.String(150),
        nullable=False
    )

    current_state = db.Column(
        db.String(20),
        nullable=False,
        default="Red"
    )

    is_active = db.Column(
        db.Boolean,
        nullable=False,
        default=True
    )

    fixed_timing_enabled = db.Column(
        db.Boolean,
        nullable=False,
        default=False
    )

    next_switch_at = db.Column(
        db.DateTime,
        nullable=True
    )
