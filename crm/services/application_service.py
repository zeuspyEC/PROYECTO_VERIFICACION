"""Application management service."""
import uuid
from datetime import datetime, date, timedelta
from typing import List, Optional, Tuple

from config.firebase_config import get_firestore
from crm.models import (
    Application, ApplicationStatus, ApplicationType,
    Task, TaskPriority, TaskStatus,
    REQUIRED_DOCUMENTS
)


class ApplicationService:
    """Service for managing visa/permit applications."""

    COLLECTION = 'applications'

    def __init__(self):
        self.db = get_firestore()

    def create_application(
        self,
        client_id: str,
        application_type: ApplicationType,
        created_by_id: str,
        country_of_destination: str,
        **kwargs
    ) -> Tuple[Optional[Application], Optional[str]]:
        """
        Create a new application and auto-generate document tasks.

        Business Rule: Automatically creates tasks for required documents.
        """
        app_id = str(uuid.uuid4())

        # Calculate default due date (30 days from now)
        due_date = kwargs.get('due_date') or (date.today() + timedelta(days=30))

        application = Application(
            id=app_id,
            client_id=client_id,
            application_type=application_type,
            status=ApplicationStatus.DRAFT,
            created_by_id=created_by_id,
            country_of_destination=country_of_destination,
            due_date=due_date,
            visa_category=kwargs.get('visa_category', ''),
            notes=kwargs.get('notes', ''),
        )

        self.db.collection(self.COLLECTION).document(app_id).set(application.to_dict())

        # Business Rule: Auto-create tasks for required documents
        self._create_document_tasks(application, created_by_id)

        return application, None

    def _create_document_tasks(self, application: Application, assignee_id: str) -> None:
        """Create tasks for each required document."""
        from crm.services.task_service import TaskService

        task_service = TaskService()
        required_docs = REQUIRED_DOCUMENTS.get(application.application_type, [])

        for doc_type in required_docs:
            doc_name = doc_type.replace('_', ' ').title()
            task_service.create_task(
                title=f"Recopilar: {doc_name}",
                due_date=application.due_date - timedelta(days=7) if application.due_date else date.today() + timedelta(days=23),
                created_by_id=assignee_id,
                priority=TaskPriority.MEDIUM,
                description=f"Obtener y verificar documento: {doc_name} para la solicitud",
                assignee_id=assignee_id,
                client_id=application.client_id,
                application_id=application.id,
            )

    def get_application(self, app_id: str) -> Optional[Application]:
        """Get application by ID."""
        doc = self.db.collection(self.COLLECTION).document(app_id).get()
        if doc.exists:
            return Application.from_dict(doc.to_dict())
        return None

    def get_applications_for_client(self, client_id: str) -> List[Application]:
        """Get all applications for a client."""
        results = self.db.collection(self.COLLECTION).where(
            'clientId', '==', client_id
        ).get()

        return [Application.from_dict(doc.to_dict()) for doc in results]

    def get_active_applications_for_client(self, client_id: str) -> List[Application]:
        """Get only active (non-closed) applications for a client."""
        apps = self.get_applications_for_client(client_id)
        return [app for app in apps if app.is_open]

    def transition_status(
        self,
        app_id: str,
        new_status: ApplicationStatus,
        user_id: str,
        notes: str = ''
    ) -> Tuple[bool, Optional[str]]:
        """
        Transition application to new status with validation.

        Business Rule: Status transitions must follow valid workflow.
        Business Rule: Status changes are logged in history.
        """
        application = self.get_application(app_id)
        if not application:
            return False, "Solicitud no encontrada"

        if not application.can_transition_to(new_status):
            return False, (
                f"Transición no válida: {application.status.value} → {new_status.value}"
            )

        # Additional validation for specific transitions
        if new_status == ApplicationStatus.IN_REVIEW:
            validation_error = self._validate_for_review(application)
            if validation_error:
                return False, validation_error

        application.transition_to(new_status, user_id, notes)
        self.db.collection(self.COLLECTION).document(app_id).update(application.to_dict())

        # Business Rule: Create follow-up tasks on status change
        self._handle_status_change(application, new_status, user_id)

        return True, None

    def _validate_for_review(self, application: Application) -> Optional[str]:
        """Validate application has minimum requirements for review."""
        from crm.services.document_service import DocumentService

        doc_service = DocumentService()
        docs = doc_service.get_documents_for_application(application.id)

        required = set(application.required_documents)
        uploaded = {d.document_type.value for d in docs}

        missing = required - uploaded
        if missing:
            missing_names = [m.replace('_', ' ').title() for m in missing]
            return f"Documentos faltantes: {', '.join(missing_names)}"

        return None

    def _handle_status_change(
        self,
        application: Application,
        new_status: ApplicationStatus,
        user_id: str
    ) -> None:
        """Create appropriate tasks/notifications on status change."""
        from crm.services.task_service import TaskService

        task_service = TaskService()

        if new_status == ApplicationStatus.ADDITIONAL_DOCS_REQUIRED:
            task_service.create_task(
                title="Solicitar documentos adicionales al cliente",
                due_date=date.today() + timedelta(days=3),
                created_by_id=user_id,
                priority=TaskPriority.HIGH,
                description="Contactar al cliente para solicitar documentación adicional",
                assignee_id=user_id,
                client_id=application.client_id,
                application_id=application.id,
            )
        elif new_status == ApplicationStatus.APPROVED:
            task_service.create_task(
                title="Notificar aprobación al cliente",
                due_date=date.today(),
                created_by_id=user_id,
                priority=TaskPriority.HIGH,
                description="Contactar al cliente para informar la aprobación de su solicitud",
                assignee_id=user_id,
                client_id=application.client_id,
                application_id=application.id,
            )

    def submit_application(self, app_id: str, user_id: str) -> Tuple[bool, Optional[str]]:
        """
        Submit application for review.

        Business Rule: Can only submit if all required documents are uploaded.
        """
        application = self.get_application(app_id)
        if not application:
            return False, "Solicitud no encontrada"

        if application.status != ApplicationStatus.DRAFT:
            return False, "Solo se pueden enviar solicitudes en borrador"

        # Validate required documents
        validation_error = self._validate_for_review(application)
        if validation_error:
            return False, validation_error

        application.submitted_date = date.today()
        success, error = self.transition_status(
            app_id, ApplicationStatus.PENDING, user_id, "Solicitud enviada"
        )

        if success:
            self.db.collection(self.COLLECTION).document(app_id).update({
                'submittedDate': application.submitted_date.isoformat()
            })

        return success, error

    def get_overdue_applications(self) -> List[Application]:
        """Get all applications past their due date."""
        results = self.db.collection(self.COLLECTION).get()
        apps = [Application.from_dict(doc.to_dict()) for doc in results]
        return [app for app in apps if app.is_overdue and app.is_open]

    def get_applications_due_soon(self, days: int = 7) -> List[Application]:
        """Get applications due within specified days."""
        results = self.db.collection(self.COLLECTION).get()
        apps = [Application.from_dict(doc.to_dict()) for doc in results]

        return [
            app for app in apps
            if app.is_open and app.days_until_due is not None and 0 <= app.days_until_due <= days
        ]

    def get_application_statistics(self) -> dict:
        """Get application statistics for reporting."""
        results = self.db.collection(self.COLLECTION).get()
        apps = [Application.from_dict(doc.to_dict()) for doc in results]

        stats = {
            'total': len(apps),
            'by_status': {},
            'by_type': {},
            'overdue': 0,
            'due_this_week': 0,
        }

        for app in apps:
            # Count by status
            status = app.status.value
            stats['by_status'][status] = stats['by_status'].get(status, 0) + 1

            # Count by type
            app_type = app.application_type.value
            stats['by_type'][app_type] = stats['by_type'].get(app_type, 0) + 1

            # Count overdue
            if app.is_overdue and app.is_open:
                stats['overdue'] += 1

            # Count due this week
            if app.is_open and app.days_until_due is not None and 0 <= app.days_until_due <= 7:
                stats['due_this_week'] += 1

        return stats
