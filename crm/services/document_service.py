"""Document management service with Firebase Storage integration."""
import uuid
import hashlib
from datetime import datetime, date, timedelta
from typing import List, Optional, Tuple

from config.firebase_config import get_firestore, get_firebase_storage
from crm.models import Document, DocumentStatus, DocumentType


class DocumentService:
    """Service for managing client documents with Firebase Storage."""

    COLLECTION = 'documents'
    STORAGE_FOLDER = 'documents'

    def __init__(self):
        self.db = get_firestore()
        self._storage = None

    @property
    def storage(self):
        """Lazy load Firebase Storage bucket."""
        if self._storage is None:
            self._storage = get_firebase_storage()
        return self._storage

    def upload_file_to_storage(
        self,
        file_data: bytes,
        file_name: str,
        client_id: str,
        content_type: str = 'application/pdf'
    ) -> str:
        """
        Upload file to Firebase Storage and return public URL.

        Args:
            file_data: File bytes
            file_name: Original filename
            client_id: Client ID for organization
            content_type: MIME type

        Returns:
            Public URL of the uploaded file
        """
        # Generate unique path
        file_hash = hashlib.sha256(file_data).hexdigest()[:12]
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        safe_name = file_name.replace(' ', '_').replace('/', '_')
        storage_path = f"{self.STORAGE_FOLDER}/{client_id}/{timestamp}_{file_hash}_{safe_name}"

        # Upload to Storage
        blob = self.storage.blob(storage_path)
        blob.upload_from_string(file_data, content_type=content_type)

        # Make publicly accessible
        blob.make_public()

        return blob.public_url

    def calculate_file_hash(self, file_data: bytes) -> str:
        """Calculate SHA-256 hash of file for duplicate detection."""
        return hashlib.sha256(file_data).hexdigest()

    def upload_document(
        self,
        client_id: str,
        uploaded_by_id: str,
        file_name: str,
        file_url: str,
        document_type: DocumentType,
        application_id: Optional[str] = None,
        expiration_date: Optional[date] = None,
        **kwargs
    ) -> Tuple[Optional[Document], Optional[str]]:
        """
        Upload a new document.

        Business Rule: Automatically increments version if same type exists.
        Business Rule: Validates expiration date for expirable documents.
        """
        # Get existing documents of same type for versioning
        existing_docs = self.get_documents_by_type(client_id, document_type)
        version = len(existing_docs) + 1

        # Business Rule: Expirable documents should have expiration date
        if document_type in [DocumentType.PASSPORT, DocumentType.BANK_STATEMENT]:
            if not expiration_date:
                return None, f"Documento {document_type.value} requiere fecha de vencimiento"

        # Business Rule: Expiration date cannot be in the past
        if expiration_date and expiration_date < date.today():
            return None, "La fecha de vencimiento no puede ser en el pasado"

        doc_id = str(uuid.uuid4())
        document = Document(
            id=doc_id,
            client_id=client_id,
            uploaded_by_id=uploaded_by_id,
            file_name=file_name,
            file_url=file_url,
            document_type=document_type,
            application_id=application_id,
            expiration_date=expiration_date,
            version=version,
            notes=kwargs.get('notes', ''),
        )

        self.db.collection(self.COLLECTION).document(doc_id).set(document.to_dict())

        # Business Rule: Complete related task if exists
        if application_id:
            self._complete_document_task(application_id, document_type, uploaded_by_id)

        return document, None

    def _complete_document_task(
        self,
        application_id: str,
        document_type: DocumentType,
        user_id: str
    ) -> None:
        """Complete the task associated with uploading this document."""
        from crm.services.task_service import TaskService

        task_service = TaskService()
        tasks = task_service.get_tasks_for_application(application_id)

        doc_name = document_type.value.replace('_', ' ').title()
        for task in tasks:
            if doc_name.lower() in task.title.lower() and task.is_open:
                task_service.complete_task(task.id, user_id)
                break

    def get_document(self, doc_id: str) -> Optional[Document]:
        """Get document by ID."""
        doc = self.db.collection(self.COLLECTION).document(doc_id).get()
        if doc.exists:
            return Document.from_dict(doc.to_dict())
        return None

    def get_documents_for_client(self, client_id: str) -> List[Document]:
        """Get all documents for a client."""
        results = self.db.collection(self.COLLECTION).where(
            'clientId', '==', client_id
        ).get()

        return [Document.from_dict(doc.to_dict()) for doc in results]

    def get_documents_for_application(self, application_id: str) -> List[Document]:
        """Get all documents for an application."""
        results = self.db.collection(self.COLLECTION).where(
            'applicationId', '==', application_id
        ).get()

        return [Document.from_dict(doc.to_dict()) for doc in results]

    def get_documents_by_type(
        self,
        client_id: str,
        document_type: DocumentType
    ) -> List[Document]:
        """Get documents of a specific type for a client."""
        results = self.db.collection(self.COLLECTION).where(
            'clientId', '==', client_id
        ).where(
            'documentType', '==', document_type.value
        ).get()

        return [Document.from_dict(doc.to_dict()) for doc in results]

    def verify_document(
        self,
        doc_id: str,
        user_id: str
    ) -> Tuple[bool, Optional[str]]:
        """
        Mark document as verified.

        Business Rule: Only verified documents count toward application requirements.
        """
        document = self.get_document(doc_id)
        if not document:
            return False, "Documento no encontrado"

        if document.status == DocumentStatus.VERIFIED:
            return False, "Documento ya está verificado"

        # Business Rule: Cannot verify expired documents
        if document.is_expired:
            return False, "No se puede verificar un documento vencido"

        self.db.collection(self.COLLECTION).document(doc_id).update({
            'status': DocumentStatus.VERIFIED.value
        })

        return True, None

    def reject_document(
        self,
        doc_id: str,
        user_id: str,
        reason: str
    ) -> Tuple[bool, Optional[str]]:
        """Reject a document with reason."""
        document = self.get_document(doc_id)
        if not document:
            return False, "Documento no encontrado"

        self.db.collection(self.COLLECTION).document(doc_id).update({
            'status': DocumentStatus.REJECTED.value,
            'notes': reason
        })

        # Business Rule: Create task to request new document
        if document.application_id:
            from crm.services.task_service import TaskService
            task_service = TaskService()

            doc_name = document.document_type.value.replace('_', ' ').title()
            task_service.create_task(
                title=f"Solicitar nuevo: {doc_name}",
                due_date=date.today() + timedelta(days=3),
                created_by_id=user_id,
                priority='high',
                description=f"Documento rechazado. Razón: {reason}",
                client_id=document.client_id,
                application_id=document.application_id,
            )

        return True, None

    def get_expiring_documents(self, days: int = 30) -> List[Document]:
        """
        Get documents expiring within specified days.

        Business Rule: Alert for documents expiring soon to prevent issues.
        """
        results = self.db.collection(self.COLLECTION).get()
        documents = [Document.from_dict(doc.to_dict()) for doc in results]

        expiring = []
        for doc in documents:
            if doc.expiration_date and doc.status != DocumentStatus.EXPIRED:
                days_until = doc.days_until_expiration
                if days_until is not None and 0 <= days_until <= days:
                    expiring.append(doc)

        return sorted(expiring, key=lambda d: d.expiration_date)

    def get_expired_documents(self) -> List[Document]:
        """Get all expired documents."""
        results = self.db.collection(self.COLLECTION).get()
        documents = [Document.from_dict(doc.to_dict()) for doc in results]

        return [doc for doc in documents if doc.is_expired]

    def mark_expired_documents(self) -> int:
        """
        Mark all expired documents with expired status.

        Business Rule: Automatically update status of expired documents.
        Returns count of documents marked.
        """
        expired_docs = self.get_expired_documents()
        count = 0

        for doc in expired_docs:
            if doc.status != DocumentStatus.EXPIRED:
                self.db.collection(self.COLLECTION).document(doc.id).update({
                    'status': DocumentStatus.EXPIRED.value
                })
                count += 1

        return count

    def get_missing_documents_for_application(self, application_id: str) -> List[str]:
        """
        Get list of required but missing documents for an application.

        Business Rule: Track document completeness for applications.
        """
        from crm.services.application_service import ApplicationService

        app_service = ApplicationService()
        application = app_service.get_application(application_id)

        if not application:
            return []

        required = set(application.required_documents)
        uploaded_docs = self.get_documents_for_application(application_id)
        uploaded = {doc.document_type.value for doc in uploaded_docs}

        missing = required - uploaded
        return [m.replace('_', ' ').title() for m in missing]

    def get_document_statistics(self) -> dict:
        """Get document statistics for reporting."""
        results = self.db.collection(self.COLLECTION).get()
        docs = [Document.from_dict(doc.to_dict()) for doc in results]

        stats = {
            'total': len(docs),
            'by_status': {},
            'by_type': {},
            'expiring_7_days': 0,
            'expiring_30_days': 0,
            'expired': 0,
        }

        for doc in docs:
            # Count by status
            status = doc.status.value
            stats['by_status'][status] = stats['by_status'].get(status, 0) + 1

            # Count by type
            doc_type = doc.document_type.value
            stats['by_type'][doc_type] = stats['by_type'].get(doc_type, 0) + 1

            # Count expiring
            days = doc.days_until_expiration
            if days is not None:
                if days < 0:
                    stats['expired'] += 1
                elif days <= 7:
                    stats['expiring_7_days'] += 1
                elif days <= 30:
                    stats['expiring_30_days'] += 1

        return stats
