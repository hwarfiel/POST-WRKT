"""ORM models for POST-WRKT.

Importing this package registers every model on ``Base.metadata`` so that
``init_db`` / Alembic can see the full schema. Models are grouped by concern:

* :mod:`app.models.user` — accounts, roles, verification, moderation state
* :mod:`app.models.post` — daily posts and their moderation status
* :mod:`app.models.social` — follows, blocks, hidden posts, reactions, comments
* :mod:`app.models.safety` — reports, notifications, admin audit log, email tokens
"""

from app.models.post import ModerationStatus, Post, PostSource
from app.models.safety import AuditLog, EmailToken, Notification, Report
from app.models.social import Block, Comment, Follow, FollowStatus, HiddenPost, Reaction
from app.models.user import User, UserRole

__all__ = [
    "User",
    "UserRole",
    "Post",
    "PostSource",
    "ModerationStatus",
    "Follow",
    "FollowStatus",
    "Block",
    "HiddenPost",
    "Reaction",
    "Comment",
    "Report",
    "Notification",
    "AuditLog",
    "EmailToken",
]
