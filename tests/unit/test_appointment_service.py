"""Unit tests for AppointmentService."""
import pytest
from datetime import datetime, date, timedelta
import uuid

from crm.models import AppointmentStatus


class TestAppointmentService:
    """Tests for appointment scheduling functionality."""

    @pytest.fixture
    def test_client(self, client_service, user_id):
        """Create a test client for appointments."""
        client, _ = client_service.create_client(
            first_name='Appointment',
            last_name='Client',
            email=f'apt.{uuid.uuid4().hex[:8]}@email.com',
            date_of_birth=date(1990, 1, 1),
            created_by_id=user_id
        )
        return client

    def test_schedule_appointment_success(self, appointment_service, user_id, test_client):
        """Test successful appointment scheduling."""
        tomorrow = datetime.now() + timedelta(days=1)
        start = tomorrow.replace(hour=10, minute=0, second=0, microsecond=0)
        end = tomorrow.replace(hour=11, minute=0, second=0, microsecond=0)

        apt, error = appointment_service.schedule_appointment(
            title='Consulta inicial',
            start_time=start,
            end_time=end,
            organizer_id=user_id,
            attendee_id=test_client.id,
            location='Oficina'
        )

        assert apt is not None
        assert error is None
        assert apt.status == AppointmentStatus.SCHEDULED
        assert apt.duration_minutes == 60

    def test_reject_past_appointment(self, appointment_service, user_id, test_client):
        """Test that appointments in the past are rejected."""
        yesterday = datetime.now() - timedelta(days=1)

        apt, error = appointment_service.schedule_appointment(
            title='Cita pasada',
            start_time=yesterday,
            end_time=yesterday + timedelta(hours=1),
            organizer_id=user_id,
            attendee_id=test_client.id
        )

        assert apt is None
        assert error is not None
        assert 'pasado' in error.lower()

    def test_reject_minimum_duration(self, appointment_service, user_id, test_client):
        """Test minimum appointment duration validation."""
        tomorrow = datetime.now() + timedelta(days=1)
        start = tomorrow.replace(hour=10, minute=0, second=0, microsecond=0)
        end = start + timedelta(minutes=10)  # Only 10 minutes

        apt, error = appointment_service.schedule_appointment(
            title='Cita corta',
            start_time=start,
            end_time=end,
            organizer_id=user_id,
            attendee_id=test_client.id
        )

        assert apt is None
        assert error is not None
        assert '15 minutos' in error

    def test_reject_maximum_duration(self, appointment_service, user_id, test_client):
        """Test maximum appointment duration validation."""
        tomorrow = datetime.now() + timedelta(days=1)
        start = tomorrow.replace(hour=10, minute=0, second=0, microsecond=0)
        end = start + timedelta(hours=5)  # 5 hours

        apt, error = appointment_service.schedule_appointment(
            title='Cita muy larga',
            start_time=start,
            end_time=end,
            organizer_id=user_id,
            attendee_id=test_client.id
        )

        assert apt is None
        assert error is not None
        assert '4 horas' in error

    def test_detect_organizer_conflict(self, appointment_service, user_id, test_client):
        """Test conflict detection for organizer."""
        tomorrow = datetime.now() + timedelta(days=1)
        start1 = tomorrow.replace(hour=10, minute=0, second=0, microsecond=0)
        end1 = tomorrow.replace(hour=11, minute=0, second=0, microsecond=0)

        # Schedule first appointment
        apt1, _ = appointment_service.schedule_appointment(
            title='Primera cita',
            start_time=start1,
            end_time=end1,
            organizer_id=user_id,
            attendee_id=test_client.id
        )
        assert apt1 is not None

        # Try to schedule overlapping appointment
        start2 = tomorrow.replace(hour=10, minute=30, second=0, microsecond=0)
        end2 = tomorrow.replace(hour=11, minute=30, second=0, microsecond=0)

        apt2, error = appointment_service.schedule_appointment(
            title='Segunda cita',
            start_time=start2,
            end_time=end2,
            organizer_id=user_id,
            attendee_id=test_client.id
        )

        assert apt2 is None
        assert error is not None
        assert 'conflicto' in error.lower()

    def test_confirm_appointment(self, appointment_service, user_id, test_client):
        """Test appointment confirmation."""
        tomorrow = datetime.now() + timedelta(days=1)
        apt, _ = appointment_service.schedule_appointment(
            title='Cita para confirmar',
            start_time=tomorrow,
            end_time=tomorrow + timedelta(hours=1),
            organizer_id=user_id,
            attendee_id=test_client.id
        )

        success, error = appointment_service.confirm_appointment(apt.id)

        assert success is True
        updated = appointment_service.get_appointment(apt.id)
        assert updated.status == AppointmentStatus.CONFIRMED

    def test_cancel_appointment(self, appointment_service, user_id, test_client):
        """Test appointment cancellation."""
        tomorrow = datetime.now() + timedelta(days=1)
        apt, _ = appointment_service.schedule_appointment(
            title='Cita para cancelar',
            start_time=tomorrow,
            end_time=tomorrow + timedelta(hours=1),
            organizer_id=user_id,
            attendee_id=test_client.id
        )

        success, error = appointment_service.cancel_appointment(apt.id, 'Cliente no disponible')

        assert success is True
        updated = appointment_service.get_appointment(apt.id)
        assert updated.status == AppointmentStatus.CANCELLED

    def test_reschedule_appointment(self, appointment_service, user_id, test_client):
        """Test appointment rescheduling."""
        tomorrow = datetime.now() + timedelta(days=1)
        apt, _ = appointment_service.schedule_appointment(
            title='Cita original',
            start_time=tomorrow,
            end_time=tomorrow + timedelta(hours=1),
            organizer_id=user_id,
            attendee_id=test_client.id
        )

        # Reschedule to day after tomorrow
        new_start = datetime.now() + timedelta(days=2)
        new_end = new_start + timedelta(hours=1)

        success, error = appointment_service.reschedule_appointment(
            apt.id, new_start, new_end
        )

        assert success is True

    def test_get_available_slots(self, appointment_service, user_id, test_client):
        """Test available time slots calculation."""
        tomorrow = datetime.now() + timedelta(days=1)
        tomorrow = tomorrow.replace(hour=0, minute=0, second=0, microsecond=0)

        slots = appointment_service.get_available_slots(
            organizer_id=user_id,
            target_date=tomorrow,
            duration_minutes=60
        )

        # Should have slots between 9 AM and 6 PM
        assert len(slots) >= 1

    def test_appointment_statistics(self, appointment_service, user_id, test_client):
        """Test appointment statistics calculation."""
        tomorrow = datetime.now() + timedelta(days=1)
        appointment_service.schedule_appointment(
            title='Cita estadísticas',
            start_time=tomorrow,
            end_time=tomorrow + timedelta(hours=1),
            organizer_id=user_id,
            attendee_id=test_client.id
        )

        stats = appointment_service.get_appointment_statistics()

        assert 'total' in stats
        assert 'by_status' in stats
        assert 'today' in stats
        assert 'this_week' in stats
        assert 'no_show_rate' in stats
