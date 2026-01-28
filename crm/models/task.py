"""Task model for Immigration CRM."""
from dataclasses import dataclass, field
from datetime import datetime, date
from enum import Enum
from typing import Optional


class TaskStatus(Enum):
    """Task completion states."""
    PENDING = 'pending'
    IN_PROGRESS = 'in_progress'
    COMPLETED = 'completed'
    CANCELLED = 'cancelled'


class TaskPriority(Enum):
    """Task priority levels."""
    LOW = 'low'
    MEDIUM = 'medium'
    HIGH = 'high'
    URGENT = 'urgent'


@dataclass
class Task:
    """Task entity for workflow management."""
    id: str
    title: str
    due_date: date
    created_by_id: str
    status: TaskStatus = TaskStatus.PENDING
    priority: TaskPriority = TaskPriority.MEDIUM
    description: str = ''
    assignee_id: Optional[str] = None
    client_id: Optional[str] = None
    application_id: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None

    @property
    def is_overdue(self) -> bool:
        """Check if task is past due date."""
        if self.status == TaskStatus.COMPLETED:
            return False
        return date.today() > self.due_date

    @property
    def days_until_due(self) -> int:
        """Calculate days until due date."""
        return (self.due_date - date.today()).days

    @property
    def is_open(self) -> bool:
        """Check if task is still open."""
        return self.status in (TaskStatus.PENDING, TaskStatus.IN_PROGRESS)

    def mark_completed(self) -> None:
        """Mark task as completed."""
        self.status = TaskStatus.COMPLETED
        self.completed_at = datetime.now()

    def mark_in_progress(self) -> None:
        """Mark task as in progress."""
        self.status = TaskStatus.IN_PROGRESS

    def to_dict(self) -> dict:
        """Convert to dictionary for Firestore."""
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'dueDate': self.due_date.isoformat(),
            'status': self.status.value,
            'priority': self.priority.value,
            'createdById': self.created_by_id,
            'assigneeId': self.assignee_id,
            'clientId': self.client_id,
            'applicationId': self.application_id,
            'createdAt': self.created_at,
            'completedAt': self.completed_at,
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'Task':
        """Create Task from Firestore dictionary."""
        due = data.get('dueDate')
        if isinstance(due, str):
            due = date.fromisoformat(due)
        elif not isinstance(due, date):
            due = date.today()

        return cls(
            id=data.get('id', ''),
            title=data.get('title', ''),
            description=data.get('description', ''),
            due_date=due,
            status=TaskStatus(data.get('status', 'pending')),
            priority=TaskPriority(data.get('priority', 'medium')),
            created_by_id=data.get('createdById', ''),
            assignee_id=data.get('assigneeId'),
            client_id=data.get('clientId'),
            application_id=data.get('applicationId'),
            created_at=data.get('createdAt', datetime.now()),
            completed_at=data.get('completedAt'),
        )
