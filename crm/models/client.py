"""Client model for Immigration CRM."""
from dataclasses import dataclass, field
from datetime import datetime, date
from typing import Optional


@dataclass
class Client:
    """Client entity representing immigrants/emigrants."""
    id: str
    first_name: str
    last_name: str
    email: str
    date_of_birth: date
    created_by_id: str
    middle_name: str = ''
    phone_number: str = ''
    address: str = ''
    nationality: str = ''
    created_at: datetime = field(default_factory=datetime.now)

    @property
    def full_name(self) -> str:
        """Return client's full name."""
        parts = [self.first_name, self.middle_name, self.last_name]
        return ' '.join(p for p in parts if p)

    @property
    def age(self) -> int:
        """Calculate client's age."""
        today = date.today()
        return today.year - self.date_of_birth.year - (
            (today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day)
        )

    def is_adult(self) -> bool:
        """Check if client is 18 or older."""
        return self.age >= 18

    def to_dict(self) -> dict:
        """Convert to dictionary for Firestore."""
        return {
            'id': self.id,
            'firstName': self.first_name,
            'middleName': self.middle_name,
            'lastName': self.last_name,
            'email': self.email,
            'dateOfBirth': self.date_of_birth.isoformat(),
            'phoneNumber': self.phone_number,
            'address': self.address,
            'nationality': self.nationality,
            'createdById': self.created_by_id,
            'createdAt': self.created_at,
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'Client':
        """Create Client from Firestore dictionary."""
        dob = data.get('dateOfBirth')
        if isinstance(dob, str):
            dob = date.fromisoformat(dob)
        elif not isinstance(dob, date):
            dob = date.today()

        return cls(
            id=data.get('id', ''),
            first_name=data.get('firstName', ''),
            middle_name=data.get('middleName', ''),
            last_name=data.get('lastName', ''),
            email=data.get('email', ''),
            date_of_birth=dob,
            phone_number=data.get('phoneNumber', ''),
            address=data.get('address', ''),
            nationality=data.get('nationality', ''),
            created_by_id=data.get('createdById', ''),
            created_at=data.get('createdAt', datetime.now()),
        )
