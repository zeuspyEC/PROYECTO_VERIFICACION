"""Appointment model for Immigration CRM."""
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class AppointmentStatus(Enum):
    """Appointment states."""
    SCHEDULED = 'scheduled'
    CONFIRMED = 'confirmed'
    COMPLETED = 'completed'
    CANCELLED = 'cancelled'
    NO_SHOW = 'no_show'


@dataclass
class Appointment:
    """Appointment entity for scheduling meetings."""
    id: str
    title: str
    start_time: datetime
    end_time: datetime
    organizer_id: str
    attendee_id: str
    location: str = ''
    description: str = ''
    status: AppointmentStatus = AppointmentStatus.SCHEDULED
    created_at: datetime = field(default_factory=datetime.now)

    @property
    def duration_minutes(self) -> int:
        """Calculate appointment duration in minutes."""
        delta = self.end_time - self.start_time
        return int(delta.total_seconds() / 60)

    @property
    def is_past(self) -> bool:
        """Check if appointment is in the past."""
        return datetime.now() > self.end_time

    @property
    def is_upcoming(self) -> bool:
        """Check if appointment is in the future."""
        return datetime.now() < self.start_time

    @property
    def is_ongoing(self) -> bool:
        """Check if appointment is currently happening."""
        now = datetime.now()
        return self.start_time <= now <= self.end_time

    def conflicts_with(self, other: 'Appointment') -> bool:
        """Check if this appointment conflicts with another."""
        if self.id == other.id:
            return False
        if self.status == AppointmentStatus.CANCELLED:
            return False
        if other.status == AppointmentStatus.CANCELLED:
            return False

        # Check time overlap
        return (
            (self.start_time < other.end_time and self.end_time > other.start_time) and
            (self.organizer_id == other.organizer_id or self.attendee_id == other.attendee_id)
        )

    def to_dict(self) -> dict:
        """Convert to dictionary for Firestore."""
        return {
            'id': self.id,
            'title': self.title,
            'startTime': self.start_time,
            'endTime': self.end_time,
            'organizerId': self.organizer_id,
            'attendeeId': self.attendee_id,
            'location': self.location,
            'description': self.description,
            'status': self.status.value,
            'createdAt': self.created_at,
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'Appointment':
        """Create Appointment from Firestore dictionary."""
        return cls(
            id=data.get('id', ''),
            title=data.get('title', ''),
            start_time=data.get('startTime', datetime.now()),
            end_time=data.get('endTime', datetime.now()),
            organizer_id=data.get('organizerId', ''),
            attendee_id=data.get('attendeeId', ''),
            location=data.get('location', ''),
            description=data.get('description', ''),
            status=AppointmentStatus(data.get('status', 'scheduled')),
            created_at=data.get('createdAt', datetime.now()),
        )
