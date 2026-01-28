"""Unit tests for ApplicationService."""
import pytest
from datetime import date, timedelta
import uuid

from crm.models import ApplicationType, ApplicationStatus


class TestApplicationService:
    """Tests for application workflow functionality."""

    @pytest.fixture
    def test_client(self, client_service, user_id):
        """Create a test client for applications."""
        client, _ = client_service.create_client(
            first_name='Test',
            last_name='Client',
            email=f'test.{uuid.uuid4().hex[:8]}@email.com',
            date_of_birth=date(1990, 1, 1),
            created_by_id=user_id
        )
        return client

    def test_create_application_success(self, application_service, user_id, test_client):
        """Test successful application creation."""
        app, error = application_service.create_application(
            client_id=test_client.id,
            application_type=ApplicationType.WORK_VISA,
            created_by_id=user_id,
            country_of_destination='Estados Unidos'
        )

        assert app is not None
        assert error is None
        assert app.status == ApplicationStatus.DRAFT
        assert app.application_type == ApplicationType.WORK_VISA

    def test_create_application_auto_creates_tasks(self, application_service, task_service, user_id, test_client):
        """Test that creating an application auto-creates document tasks."""
        app, _ = application_service.create_application(
            client_id=test_client.id,
            application_type=ApplicationType.WORK_VISA,
            created_by_id=user_id,
            country_of_destination='Estados Unidos'
        )

        tasks = task_service.get_tasks_for_application(app.id)

        # Work visa requires: passport, employment_letter, bank_statement, photo, application_form, cv
        assert len(tasks) >= 5

    def test_application_required_documents(self, application_service, user_id, test_client):
        """Test required documents list for application type."""
        app, _ = application_service.create_application(
            client_id=test_client.id,
            application_type=ApplicationType.WORK_VISA,
            created_by_id=user_id,
            country_of_destination='Canadá'
        )

        required = app.required_documents
        assert 'passport' in required
        assert 'employment_letter' in required
        assert 'bank_statement' in required

    def test_valid_status_transitions_from_draft(self, application_service, user_id, test_client):
        """Test valid status transitions from draft status."""
        app, _ = application_service.create_application(
            client_id=test_client.id,
            application_type=ApplicationType.TOURIST_VISA,
            created_by_id=user_id,
            country_of_destination='Francia'
        )

        assert app.can_transition_to(ApplicationStatus.PENDING) is True
        assert app.can_transition_to(ApplicationStatus.CANCELLED) is True
        assert app.can_transition_to(ApplicationStatus.APPROVED) is False

    def test_invalid_direct_transition_to_approved(self, application_service, user_id, test_client):
        """Test that direct transition to approved from draft is invalid."""
        app, _ = application_service.create_application(
            client_id=test_client.id,
            application_type=ApplicationType.TOURIST_VISA,
            created_by_id=user_id,
            country_of_destination='Italia'
        )

        success, error = application_service.transition_status(
            app.id, ApplicationStatus.APPROVED, user_id
        )

        assert success is False
        assert error is not None

    def test_application_overdue_detection(self, application_service, user_id, test_client):
        """Test overdue application detection."""
        # Create application with past due date
        app, _ = application_service.create_application(
            client_id=test_client.id,
            application_type=ApplicationType.WORK_VISA,
            created_by_id=user_id,
            country_of_destination='Alemania',
            due_date=date.today() - timedelta(days=5)
        )

        assert app.is_overdue is True
        assert app.days_until_due < 0

    def test_application_days_until_due(self, application_service, user_id, test_client):
        """Test days until due calculation."""
        due_date = date.today() + timedelta(days=10)
        app, _ = application_service.create_application(
            client_id=test_client.id,
            application_type=ApplicationType.STUDENT_VISA,
            created_by_id=user_id,
            country_of_destination='Reino Unido',
            due_date=due_date
        )

        assert app.days_until_due == 10

    def test_status_history_tracking(self, application_service, user_id, test_client):
        """Test that status changes are tracked in history."""
        app, _ = application_service.create_application(
            client_id=test_client.id,
            application_type=ApplicationType.TOURIST_VISA,
            created_by_id=user_id,
            country_of_destination='España'
        )

        # Transition to pending
        application_service.transition_status(
            app.id, ApplicationStatus.PENDING, user_id, 'Documentos listos'
        )

        updated_app = application_service.get_application(app.id)
        assert len(updated_app.status_history) == 1
        assert updated_app.status_history[0]['to_status'] == 'pending'

    def test_get_applications_for_client(self, application_service, user_id, test_client):
        """Test retrieving all applications for a client."""
        # Create multiple applications
        application_service.create_application(
            client_id=test_client.id,
            application_type=ApplicationType.WORK_VISA,
            created_by_id=user_id,
            country_of_destination='Estados Unidos'
        )
        application_service.create_application(
            client_id=test_client.id,
            application_type=ApplicationType.TOURIST_VISA,
            created_by_id=user_id,
            country_of_destination='México'
        )

        apps = application_service.get_applications_for_client(test_client.id)
        assert len(apps) >= 2

    def test_application_statistics(self, application_service, user_id, test_client):
        """Test application statistics calculation."""
        application_service.create_application(
            client_id=test_client.id,
            application_type=ApplicationType.WORK_VISA,
            created_by_id=user_id,
            country_of_destination='Japón'
        )

        stats = application_service.get_application_statistics()

        assert 'total' in stats
        assert 'by_status' in stats
        assert 'by_type' in stats
        assert stats['total'] >= 1
