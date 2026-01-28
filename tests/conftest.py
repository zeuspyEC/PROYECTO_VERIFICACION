"""Pytest configuration and fixtures."""
import os
import sys
import pytest
from datetime import date, datetime, timedelta
import uuid

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

import django
django.setup()


@pytest.fixture
def user_id():
    """Generate a test user ID."""
    return str(uuid.uuid4())


@pytest.fixture
def client_service():
    """Create a ClientService instance."""
    from crm.services import ClientService
    return ClientService()


@pytest.fixture
def application_service():
    """Create an ApplicationService instance."""
    from crm.services import ApplicationService
    return ApplicationService()


@pytest.fixture
def document_service():
    """Create a DocumentService instance."""
    from crm.services import DocumentService
    return DocumentService()


@pytest.fixture
def task_service():
    """Create a TaskService instance."""
    from crm.services import TaskService
    return TaskService()


@pytest.fixture
def appointment_service():
    """Create an AppointmentService instance."""
    from crm.services import AppointmentService
    return AppointmentService()


@pytest.fixture
def sample_client_data():
    """Generate sample client data."""
    return {
        'first_name': 'Juan',
        'last_name': 'Pérez',
        'email': f'juan.perez.{uuid.uuid4().hex[:8]}@email.com',
        'date_of_birth': date(1990, 5, 15),
        'phone_number': '+593 99 123 4567',
        'nationality': 'Ecuador',
        'address': 'Av. Principal 123',
    }


@pytest.fixture
def sample_application_data():
    """Generate sample application data."""
    from crm.models import ApplicationType
    return {
        'application_type': ApplicationType.WORK_VISA,
        'country_of_destination': 'Estados Unidos',
        'visa_category': 'H1-B',
        'due_date': date.today() + timedelta(days=30),
        'notes': 'Solicitud de prueba',
    }


@pytest.fixture
def sample_document_data():
    """Generate sample document data."""
    from crm.models import DocumentType
    return {
        'file_name': 'pasaporte.pdf',
        'file_url': '/documents/pasaporte.pdf',
        'document_type': DocumentType.PASSPORT,
        'expiration_date': date.today() + timedelta(days=365),
    }


@pytest.fixture
def sample_task_data():
    """Generate sample task data."""
    from crm.models import TaskPriority
    return {
        'title': 'Tarea de prueba',
        'description': 'Descripción de la tarea',
        'due_date': date.today() + timedelta(days=7),
        'priority': TaskPriority.MEDIUM,
    }


@pytest.fixture
def sample_appointment_data():
    """Generate sample appointment data."""
    tomorrow = datetime.now() + timedelta(days=1)
    return {
        'title': 'Consulta inicial',
        'start_time': tomorrow.replace(hour=10, minute=0, second=0, microsecond=0),
        'end_time': tomorrow.replace(hour=11, minute=0, second=0, microsecond=0),
        'location': 'Oficina principal',
        'description': 'Primera consulta con el cliente',
    }
