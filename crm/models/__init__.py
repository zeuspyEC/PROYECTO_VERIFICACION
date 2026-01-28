"""Data models for Immigration CRM."""
from .user import User, UserRole
from .client import Client
from .application import Application, ApplicationStatus, ApplicationType, REQUIRED_DOCUMENTS
from .document import Document, DocumentStatus, DocumentType
from .task import Task, TaskStatus, TaskPriority
from .appointment import Appointment, AppointmentStatus

__all__ = [
    'User', 'UserRole',
    'Client',
    'Application', 'ApplicationStatus', 'ApplicationType',
    'Document', 'DocumentStatus', 'DocumentType',
    'Task', 'TaskStatus', 'TaskPriority',
    'Appointment', 'AppointmentStatus',
]
