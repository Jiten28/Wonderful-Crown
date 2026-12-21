from app import db
from datetime import datetime, timezone


def _utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class PredictionHistory(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False,
        index=True
    )

    disease = db.Column(db.String(100))
    confidence = db.Column(db.Float)
    symptoms = db.Column(db.Text)

    created_at = db.Column(
        db.DateTime,
        default=_utcnow,
        index=True
    )
