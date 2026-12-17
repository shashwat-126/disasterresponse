from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import get_settings

settings = get_settings()

engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Register every model so SQLAlchemy can resolve relationships in standalone scripts.
from app.models.action_report import ActionReport  # noqa: E402,F401
from app.models.allocation import Allocation  # noqa: E402,F401
from app.models.assignment import IncidentAssignment  # noqa: E402,F401
from app.models.attachment import IncidentAttachment  # noqa: E402,F401
from app.models.audit import AuditLog  # noqa: E402,F401
from app.models.damage_update import DamageUpdate  # noqa: E402,F401
from app.models.department import Department  # noqa: E402,F401
from app.models.incident import Incident  # noqa: E402,F401
from app.models.notification import Notification  # noqa: E402,F401
from app.models.resource_request import ResourceRequest  # noqa: E402,F401
from app.models.user import User  # noqa: E402,F401
