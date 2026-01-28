"""User model for Immigration CRM."""
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class UserRole(Enum):
    """User roles with different permission levels."""
    ADMIN = 'admin'
    AGENT = 'agent'
    VIEWER = 'viewer'


@dataclass
class User:
    """User entity representing system users."""
    id: str
    username: str
    email: str
    role: UserRole
    first_name: str = ''
    last_name: str = ''
    created_at: datetime = field(default_factory=datetime.now)
    last_login_at: Optional[datetime] = None
    two_factor_enabled: bool = False

    @property
    def full_name(self) -> str:
        """Return user's full name."""
        return f"{self.first_name} {self.last_name}".strip() or self.username

    @property
    def is_admin(self) -> bool:
        """Check if user has admin role."""
        return self.role == UserRole.ADMIN

    @property
    def can_edit(self) -> bool:
        """Check if user can edit records."""
        return self.role in (UserRole.ADMIN, UserRole.AGENT)

    def to_dict(self) -> dict:
        """Convert to dictionary for Firestore."""
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'role': self.role.value,
            'firstName': self.first_name,
            'lastName': self.last_name,
            'createdAt': self.created_at,
            'lastLoginAt': self.last_login_at,
            'twoFactorEnabled': self.two_factor_enabled,
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'User':
        """Create User from Firestore dictionary."""
        return cls(
            id=data.get('id', ''),
            username=data.get('username', ''),
            email=data.get('email', ''),
            role=UserRole(data.get('role', 'viewer')),
            first_name=data.get('firstName', ''),
            last_name=data.get('lastName', ''),
            created_at=data.get('createdAt', datetime.now()),
            last_login_at=data.get('lastLoginAt'),
            two_factor_enabled=data.get('twoFactorEnabled', False),
        )
