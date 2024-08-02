from datetime import datetime, timezone

from sqlalchemy import Column, ForeignKey, String, DateTime, Integer, func
from sqlalchemy.orm import relationship

from app.db.base import Base

class UserRole(Base):
    __tablename__ = "user_roles"
    __table_args__ = {'schema': 'portal'}

    user_id = Column(Integer,ForeignKey('portal.users.id', name='fk_uro_users_id'), primary_key=True, nullable=False)
    role_id = Column(Integer, ForeignKey('portal.roles.id', name='fk_uro_roles_id'), primary_key=True, nullable=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime,  nullable=True)
    deleted_at = Column(DateTime, nullable=True)

    # relationships with other models
    from app.models.users import User
    from app.models.roles import Role
    user = relationship("User", back_populates="role_users")
    role = relationship("Role", back_populates="role_users")
