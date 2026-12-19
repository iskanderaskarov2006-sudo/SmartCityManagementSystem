from datetime import datetime, timezone
from extensions import db


class CitizenRequest(db.Model):
    __tablename__ = "citizen_requests"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=True
    )

    user = db.relationship(
        "User",
        backref=db.backref("citizen_requests", lazy=True)
    )

    citizen_name = db.Column(db.String(100), nullable=False)

    category = db.Column(db.String(50), nullable=False)

    description = db.Column(db.Text, nullable=False)

    status = db.Column(
        db.String(20),
        nullable=False,
        default="Pending"
    )

    assigned_department = db.Column(
        db.String(100),
        nullable=False,
        default="General City Services"
    )

    admin_comment = db.Column(
        db.Text,
        nullable=True
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )
