from sqlalchemy import Column, Integer, String, Boolean, DateTime, JSON, ForeignKey, Table
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.hr import EmployeeProfile

# Add this to the User class
employee_profile = relationship("EmployeeProfile", back_populates="user", uselist=False)
# Many-to-many relationship between users and roles
user_roles = Table(
    'user_roles',
    Base.metadata,
    Column('user_id', Integer, ForeignKey('users.id', ondelete='CASCADE')),
    Column('role_id', Integer, ForeignKey('roles.id', ondelete='CASCADE'))
)

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    full_name = Column(String, nullable=False)
    hashed_password = Column(String, nullable=False)
    phone = Column(String, nullable=True)
    is_active = Column(Boolean, default=True)
    is_superuser = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    deleted_at = Column(DateTime(timezone=True), nullable=True)
    is_employee = Column(Boolean, default=False)
    employee_status = Column(String(20), default="non_employee")
    role = Column(String, nullable=True, default="user")

    
    # Relationships
    roles = relationship("Role", secondary=user_roles, back_populates="users")
    assigned_tasks = relationship("Task", back_populates="technician", foreign_keys="Task.technician_id") #foreign_keys="Task.technician_id"
    created_projects = relationship("Project", back_populates="created_by_user")
    leads_assigned = relationship("Lead", back_populates="assigned_user")
    employee_profile = relationship(
        "EmployeeProfile",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
        foreign_keys="EmployeeProfile.user_id"
    )

# association tables
# association tables
role_permissions = Table(
    'role_permissions',
    Base.metadata,
    Column('role_id', Integer, ForeignKey('roles.id', ondelete='CASCADE')),
    Column('permission_id', Integer, ForeignKey('permissions.id', ondelete='CASCADE')),
)

class Role(Base):
    __tablename__ = "roles"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, nullable=False, index=True)
    description = Column(String, nullable=True)
    permissions = Column(JSON, default=list)  # List of permission strings
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
     # ✅ Proper relationship with permissions
    permissions = relationship( "Permission", secondary=role_permissions, back_populates="roles")

    # Relationships
    users = relationship("User", secondary=user_roles, back_populates="roles")
    employee_profile = relationship("EmployeeProfile", back_populates="role", uselist=False)

    #employee_profile = relationship("EmployeeProfile", back_populates="user", uselist=False)


class Permission(Base):
    __tablename__ = 'permissions'
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True, nullable=False)
    description = Column(String, nullable=True)
    roles = relationship('Role', secondary=role_permissions, back_populates='permissions')