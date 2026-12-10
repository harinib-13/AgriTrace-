from datetime import datetime, timezone
from sqlalchemy.orm import Session
from backend.models import TraceEvent, Notification, User

def add_trace_event(
    db: Session,
    crop_id: int,
    event_type: str,
    title: str,
    description: str,
    actor_name: str,
    actor_role: str,
    location: str,
    shop_id: int = None,
    timestamp: datetime = None
) -> TraceEvent:
    """Record an immutable event in the crop journey."""
    if timestamp is None:
        timestamp = datetime.now(timezone.utc)
        
    event = TraceEvent(
        crop_id=crop_id,
        shop_id=shop_id,
        event_type=event_type,
        title=title,
        description=description,
        actor_name=actor_name,
        actor_role=actor_role,
        location=location,
        timestamp=timestamp
    )
    db.add(event)
    return event

def send_notification(
    db: Session,
    user_id: int,
    title: str,
    message: str,
    type_: str = "SYSTEM"
) -> Notification:
    """Create in-app notification for a user."""
    notif = Notification(
        user_id=user_id,
        title=title,
        message=message,
        type=type_
    )
    db.add(notif)
    return notif

def broadcast_role_notification(
    db: Session,
    role: str,
    title: str,
    message: str,
    type_: str = "SYSTEM"
):
    """Notify all users belonging to a specific role (e.g. all riders or admins)."""
    users = db.query(User).filter(User.role == role).all()
    for user in users:
        send_notification(db, user.id, title, message, type_)
