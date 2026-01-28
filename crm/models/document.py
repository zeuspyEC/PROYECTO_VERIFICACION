"""Document model for Immigration CRM."""
from dataclasses import dataclass, field
from datetime import datetime, date
from enum import Enum
from typing import Optional


class DocumentStatus(Enum):
    """Document processing states."""
    PENDING = 'pending'
    VERIFIED = 'verified'
    REJECTED = 'rejected'
    EXPIRED = 'expired'


class DocumentType(Enum):
    """Types of immigration documents."""
    PASSPORT = 'passport'
    BIRTH_CERTIFICATE = 'birth_certificate'
    MARRIAGE_CERTIFICATE = 'marriage_certificate'
    BANK_STATEMENT = 'bank_statement'
    EMPLOYMENT_LETTER = 'employment_letter'
    EMPLOYMENT_CONTRACT = 'employment_contract'
    ACCEPTANCE_LETTER = 'acceptance_letter'
    ACADEMIC_RECORDS = 'academic_records'
    PHOTO = 'photo'
    APPLICATION_FORM = 'application_form'
    CV = 'cv'
    TRAVEL_ITINERARY = 'travel_itinerary'
    PROOF_OF_ADDRESS = 'proof_of_address'
    HEALTH_INSURANCE = 'health_insurance'
    RESIDENCE_HISTORY = 'residence_history'
    LANGUAGE_CERTIFICATE = 'language_certificate'
    SPONSOR_DOCUMENTS = 'sponsor_documents'
    PERSONAL_STATEMENT = 'personal_statement'
    EVIDENCE_DOCUMENTS = 'evidence_documents'
    EMPLOYER_LETTER = 'employer_letter'
    OTHER = 'other'


# Documents that typically have expiration dates
EXPIRABLE_DOCUMENTS = [
    DocumentType.PASSPORT,
    DocumentType.BANK_STATEMENT,
    DocumentType.EMPLOYMENT_LETTER,
    DocumentType.HEALTH_INSURANCE,
    DocumentType.LANGUAGE_CERTIFICATE,
]


@dataclass
class Document:
    """Document entity for application files."""
    id: str
    client_id: str
    uploaded_by_id: str
    file_name: str
    file_url: str
    document_type: DocumentType
    status: DocumentStatus = DocumentStatus.PENDING
    application_id: Optional[str] = None
    expiration_date: Optional[date] = None
    version: int = 1
    uploaded_at: datetime = field(default_factory=datetime.now)
    notes: str = ''

    @property
    def is_expired(self) -> bool:
        """Check if document has expired."""
        if not self.expiration_date:
            return False
        return date.today() > self.expiration_date

    @property
    def days_until_expiration(self) -> Optional[int]:
        """Calculate days until expiration."""
        if not self.expiration_date:
            return None
        return (self.expiration_date - date.today()).days

    @property
    def expiration_alert_level(self) -> Optional[str]:
        """Get alert level based on expiration proximity."""
        days = self.days_until_expiration
        if days is None:
            return None
        if days < 0:
            return 'expired'
        if days <= 7:
            return 'critical'
        if days <= 15:
            return 'warning'
        if days <= 30:
            return 'notice'
        return None

    @property
    def requires_expiration_date(self) -> bool:
        """Check if this document type typically expires."""
        return self.document_type in EXPIRABLE_DOCUMENTS

    def to_dict(self) -> dict:
        """Convert to dictionary for Firestore."""
        return {
            'id': self.id,
            'clientId': self.client_id,
            'applicationId': self.application_id,
            'uploadedById': self.uploaded_by_id,
            'fileName': self.file_name,
            'fileUrl': self.file_url,
            'documentType': self.document_type.value,
            'status': self.status.value,
            'expirationDate': self.expiration_date.isoformat() if self.expiration_date else None,
            'version': self.version,
            'uploadedAt': self.uploaded_at,
            'notes': self.notes,
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'Document':
        """Create Document from Firestore dictionary."""
        exp_date = data.get('expirationDate')
        if isinstance(exp_date, str):
            exp_date = date.fromisoformat(exp_date)

        return cls(
            id=data.get('id', ''),
            client_id=data.get('clientId', ''),
            application_id=data.get('applicationId'),
            uploaded_by_id=data.get('uploadedById', ''),
            file_name=data.get('fileName', ''),
            file_url=data.get('fileUrl', ''),
            document_type=DocumentType(data.get('documentType', 'other')),
            status=DocumentStatus(data.get('status', 'pending')),
            expiration_date=exp_date,
            version=data.get('version', 1),
            uploaded_at=data.get('uploadedAt', datetime.now()),
            notes=data.get('notes', ''),
        )
