"""Application model for Immigration CRM."""
from dataclasses import dataclass, field
from datetime import datetime, date
from enum import Enum
from typing import Optional, List


class ApplicationStatus(Enum):
    """Application workflow states."""
    DRAFT = 'draft'
    PENDING = 'pending'
    IN_REVIEW = 'in_review'
    ADDITIONAL_DOCS_REQUIRED = 'additional_docs_required'
    APPROVED = 'approved'
    REJECTED = 'rejected'
    CANCELLED = 'cancelled'


class ApplicationType(Enum):
    """Types of immigration applications."""
    WORK_VISA = 'work_visa'
    STUDENT_VISA = 'student_visa'
    TOURIST_VISA = 'tourist_visa'
    RESIDENCE_PERMIT = 'residence_permit'
    CITIZENSHIP = 'citizenship'
    FAMILY_REUNIFICATION = 'family_reunification'
    ASYLUM = 'asylum'
    WORK_PERMIT = 'work_permit'


# Required documents per application type
REQUIRED_DOCUMENTS = {
    ApplicationType.WORK_VISA: [
        'passport', 'employment_letter', 'bank_statement',
        'photo', 'application_form', 'cv'
    ],
    ApplicationType.STUDENT_VISA: [
        'passport', 'acceptance_letter', 'bank_statement',
        'photo', 'application_form', 'academic_records'
    ],
    ApplicationType.TOURIST_VISA: [
        'passport', 'bank_statement', 'photo',
        'application_form', 'travel_itinerary'
    ],
    ApplicationType.RESIDENCE_PERMIT: [
        'passport', 'proof_of_address', 'bank_statement',
        'photo', 'application_form', 'health_insurance'
    ],
    ApplicationType.CITIZENSHIP: [
        'passport', 'birth_certificate', 'residence_history',
        'photo', 'application_form', 'language_certificate'
    ],
    ApplicationType.FAMILY_REUNIFICATION: [
        'passport', 'marriage_certificate', 'birth_certificate',
        'photo', 'application_form', 'sponsor_documents'
    ],
    ApplicationType.ASYLUM: [
        'passport', 'personal_statement', 'photo',
        'application_form', 'evidence_documents'
    ],
    ApplicationType.WORK_PERMIT: [
        'passport', 'employment_contract', 'employer_letter',
        'photo', 'application_form'
    ],
}


@dataclass
class Application:
    """Application entity for visa/permit requests."""
    id: str
    client_id: str
    application_type: ApplicationType
    status: ApplicationStatus
    created_by_id: str
    submitted_date: Optional[date] = None
    due_date: Optional[date] = None
    country_of_destination: str = ''
    visa_category: str = ''
    notes: str = ''
    created_at: datetime = field(default_factory=datetime.now)
    status_history: List[dict] = field(default_factory=list)

    @property
    def is_open(self) -> bool:
        """Check if application is still open for processing."""
        return self.status not in (
            ApplicationStatus.APPROVED,
            ApplicationStatus.REJECTED,
            ApplicationStatus.CANCELLED
        )

    @property
    def required_documents(self) -> List[str]:
        """Get list of required documents for this application type."""
        return REQUIRED_DOCUMENTS.get(self.application_type, [])

    @property
    def days_until_due(self) -> Optional[int]:
        """Calculate days until due date."""
        if not self.due_date:
            return None
        return (self.due_date - date.today()).days

    @property
    def is_overdue(self) -> bool:
        """Check if application is past due date."""
        if not self.due_date:
            return False
        return date.today() > self.due_date

    def can_transition_to(self, new_status: ApplicationStatus) -> bool:
        """Check if status transition is valid."""
        valid_transitions = {
            ApplicationStatus.DRAFT: [ApplicationStatus.PENDING, ApplicationStatus.CANCELLED],
            ApplicationStatus.PENDING: [ApplicationStatus.IN_REVIEW, ApplicationStatus.CANCELLED],
            ApplicationStatus.IN_REVIEW: [
                ApplicationStatus.APPROVED,
                ApplicationStatus.REJECTED,
                ApplicationStatus.ADDITIONAL_DOCS_REQUIRED
            ],
            ApplicationStatus.ADDITIONAL_DOCS_REQUIRED: [
                ApplicationStatus.IN_REVIEW,
                ApplicationStatus.CANCELLED
            ],
            ApplicationStatus.APPROVED: [],
            ApplicationStatus.REJECTED: [],
            ApplicationStatus.CANCELLED: [],
        }
        return new_status in valid_transitions.get(self.status, [])

    def transition_to(self, new_status: ApplicationStatus, user_id: str, notes: str = '') -> bool:
        """Transition application to new status."""
        if not self.can_transition_to(new_status):
            return False

        self.status_history.append({
            'from_status': self.status.value,
            'to_status': new_status.value,
            'changed_by': user_id,
            'changed_at': datetime.now(),
            'notes': notes
        })
        self.status = new_status
        return True

    def to_dict(self) -> dict:
        """Convert to dictionary for Firestore."""
        return {
            'id': self.id,
            'clientId': self.client_id,
            'applicationType': self.application_type.value,
            'status': self.status.value,
            'createdById': self.created_by_id,
            'submittedDate': self.submitted_date.isoformat() if self.submitted_date else None,
            'dueDate': self.due_date.isoformat() if self.due_date else None,
            'countryOfDestination': self.country_of_destination,
            'visaCategory': self.visa_category,
            'notes': self.notes,
            'createdAt': self.created_at,
            'statusHistory': self.status_history,
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'Application':
        """Create Application from Firestore dictionary."""
        submitted = data.get('submittedDate')
        if isinstance(submitted, str):
            submitted = date.fromisoformat(submitted)

        due = data.get('dueDate')
        if isinstance(due, str):
            due = date.fromisoformat(due)

        return cls(
            id=data.get('id', ''),
            client_id=data.get('clientId', ''),
            application_type=ApplicationType(data.get('applicationType', 'work_visa')),
            status=ApplicationStatus(data.get('status', 'draft')),
            created_by_id=data.get('createdById', ''),
            submitted_date=submitted,
            due_date=due,
            country_of_destination=data.get('countryOfDestination', ''),
            visa_category=data.get('visaCategory', ''),
            notes=data.get('notes', ''),
            created_at=data.get('createdAt', datetime.now()),
            status_history=data.get('statusHistory', []),
        )
