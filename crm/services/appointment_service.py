"""Appointment management service."""
import uuid
from datetime import datetime, timedelta
from typing import List, Optional, Tuple

from config.firebase_config import get_firestore
from crm.models import Appointment, AppointmentStatus


class AppointmentService:
    """Service for managing appointments and scheduling."""

    COLLECTION = 'appointments'

    def __init__(self):
        self.db = get_firestore()

    def schedule_appointment(
        self,
        title: str,
        start_time: datetime,
        end_time: datetime,
        organizer_id: str,
        attendee_id: str,
        location: str = '',
        description: str = '',
    ) -> Tuple[Optional[Appointment], Optional[str]]:
        """
        Schedule a new appointment with conflict detection.

        Business Rule: Detect and prevent double-booking.
        Business Rule: Minimum appointment duration is 15 minutes.
        Business Rule: Cannot schedule in the past.
        """
        # Business Rule: Cannot schedule in the past
        if start_time < datetime.now():
            return None, "No se puede agendar una cita en el pasado"

        # Business Rule: End time must be after start time
        if end_time <= start_time:
            return None, "La hora de fin debe ser posterior a la hora de inicio"

        # Business Rule: Minimum duration 15 minutes
        duration = (end_time - start_time).total_seconds() / 60
        if duration < 15:
            return None, "La duración mínima de una cita es 15 minutos"

        # Business Rule: Maximum duration 4 hours
        if duration > 240:
            return None, "La duración máxima de una cita es 4 horas"

        # Business Rule: Check for conflicts
        conflicts = self.find_conflicts(organizer_id, attendee_id, start_time, end_time)
        if conflicts:
            conflict_times = [
                f"{c.title} ({c.start_time.strftime('%H:%M')} - {c.end_time.strftime('%H:%M')})"
                for c in conflicts
            ]
            return None, f"Conflicto con citas existentes: {', '.join(conflict_times)}"

        appointment_id = str(uuid.uuid4())
        appointment = Appointment(
            id=appointment_id,
            title=title,
            start_time=start_time,
            end_time=end_time,
            organizer_id=organizer_id,
            attendee_id=attendee_id,
            location=location,
            description=description,
        )

        self.db.collection(self.COLLECTION).document(appointment_id).set(appointment.to_dict())
        return appointment, None

    def find_conflicts(
        self,
        organizer_id: str,
        attendee_id: str,
        start_time: datetime,
        end_time: datetime,
        exclude_id: Optional[str] = None
    ) -> List[Appointment]:
        """Find appointments that conflict with the given time slot."""
        # Get all appointments for the organizer
        organizer_results = self.db.collection(self.COLLECTION).where(
            'organizerId', '==', organizer_id
        ).get()

        # Get all appointments for the attendee
        attendee_results = self.db.collection(self.COLLECTION).where(
            'attendeeId', '==', attendee_id
        ).get()

        # Combine and deduplicate
        all_docs = {doc.id: doc for doc in list(organizer_results) + list(attendee_results)}
        appointments = [Appointment.from_dict(doc.to_dict()) for doc in all_docs.values()]

        conflicts = []
        for apt in appointments:
            if exclude_id and apt.id == exclude_id:
                continue
            if apt.status == AppointmentStatus.CANCELLED:
                continue

            # Check time overlap
            if start_time < apt.end_time and end_time > apt.start_time:
                conflicts.append(apt)

        return conflicts

    def get_appointment(self, appointment_id: str) -> Optional[Appointment]:
        """Get appointment by ID."""
        doc = self.db.collection(self.COLLECTION).document(appointment_id).get()
        if doc.exists:
            return Appointment.from_dict(doc.to_dict())
        return None

    def get_appointments_for_organizer(
        self,
        organizer_id: str,
        include_past: bool = False
    ) -> List[Appointment]:
        """Get all appointments for an organizer."""
        results = self.db.collection(self.COLLECTION).where(
            'organizerId', '==', organizer_id
        ).get()

        appointments = [Appointment.from_dict(doc.to_dict()) for doc in results]

        if not include_past:
            appointments = [a for a in appointments if not a.is_past]

        return sorted(appointments, key=lambda a: a.start_time)

    def get_appointments_for_attendee(self, attendee_id: str) -> List[Appointment]:
        """Get all appointments for an attendee (client)."""
        results = self.db.collection(self.COLLECTION).where(
            'attendeeId', '==', attendee_id
        ).get()

        appointments = [Appointment.from_dict(doc.to_dict()) for doc in results]
        return sorted(appointments, key=lambda a: a.start_time)

    def get_appointments_for_date(self, target_date: datetime) -> List[Appointment]:
        """Get all appointments for a specific date."""
        results = self.db.collection(self.COLLECTION).get()
        appointments = [Appointment.from_dict(doc.to_dict()) for doc in results]

        return [
            apt for apt in appointments
            if apt.start_time.date() == target_date.date()
            and apt.status != AppointmentStatus.CANCELLED
        ]

    def get_today_appointments(self) -> List[Appointment]:
        """Get all appointments for today."""
        return self.get_appointments_for_date(datetime.now())

    def get_upcoming_appointments(self, days: int = 7) -> List[Appointment]:
        """Get appointments in the next N days."""
        results = self.db.collection(self.COLLECTION).get()
        appointments = [Appointment.from_dict(doc.to_dict()) for doc in results]

        now = datetime.now()
        end_date = now + timedelta(days=days)

        upcoming = [
            apt for apt in appointments
            if now <= apt.start_time <= end_date
            and apt.status != AppointmentStatus.CANCELLED
        ]

        return sorted(upcoming, key=lambda a: a.start_time)

    def confirm_appointment(self, appointment_id: str) -> Tuple[bool, Optional[str]]:
        """Confirm a scheduled appointment."""
        appointment = self.get_appointment(appointment_id)
        if not appointment:
            return False, "Cita no encontrada"

        if appointment.status != AppointmentStatus.SCHEDULED:
            return False, f"No se puede confirmar una cita en estado {appointment.status.value}"

        self.db.collection(self.COLLECTION).document(appointment_id).update({
            'status': AppointmentStatus.CONFIRMED.value
        })

        return True, None

    def cancel_appointment(
        self,
        appointment_id: str,
        reason: str = ''
    ) -> Tuple[bool, Optional[str]]:
        """Cancel an appointment."""
        appointment = self.get_appointment(appointment_id)
        if not appointment:
            return False, "Cita no encontrada"

        if appointment.status in (AppointmentStatus.COMPLETED, AppointmentStatus.CANCELLED):
            return False, f"No se puede cancelar una cita en estado {appointment.status.value}"

        self.db.collection(self.COLLECTION).document(appointment_id).update({
            'status': AppointmentStatus.CANCELLED.value,
            'description': f"{appointment.description}\n\nCancelado: {reason}".strip()
        })

        return True, None

    def complete_appointment(self, appointment_id: str) -> Tuple[bool, Optional[str]]:
        """Mark appointment as completed."""
        appointment = self.get_appointment(appointment_id)
        if not appointment:
            return False, "Cita no encontrada"

        if appointment.status == AppointmentStatus.CANCELLED:
            return False, "No se puede completar una cita cancelada"

        self.db.collection(self.COLLECTION).document(appointment_id).update({
            'status': AppointmentStatus.COMPLETED.value
        })

        return True, None

    def mark_no_show(self, appointment_id: str) -> Tuple[bool, Optional[str]]:
        """Mark appointment as no-show."""
        appointment = self.get_appointment(appointment_id)
        if not appointment:
            return False, "Cita no encontrada"

        if not appointment.is_past:
            return False, "No se puede marcar como no presentado una cita futura"

        self.db.collection(self.COLLECTION).document(appointment_id).update({
            'status': AppointmentStatus.NO_SHOW.value
        })

        return True, None

    def reschedule_appointment(
        self,
        appointment_id: str,
        new_start: datetime,
        new_end: datetime
    ) -> Tuple[bool, Optional[str]]:
        """
        Reschedule an appointment to a new time.

        Business Rule: Validates new time slot doesn't conflict.
        """
        appointment = self.get_appointment(appointment_id)
        if not appointment:
            return False, "Cita no encontrada"

        if appointment.status in (AppointmentStatus.COMPLETED, AppointmentStatus.CANCELLED):
            return False, "No se puede reprogramar esta cita"

        # Check for conflicts (excluding current appointment)
        conflicts = self.find_conflicts(
            appointment.organizer_id,
            appointment.attendee_id,
            new_start,
            new_end,
            exclude_id=appointment_id
        )

        if conflicts:
            return False, "El nuevo horario tiene conflictos con otras citas"

        self.db.collection(self.COLLECTION).document(appointment_id).update({
            'startTime': new_start,
            'endTime': new_end
        })

        return True, None

    def get_available_slots(
        self,
        organizer_id: str,
        target_date: datetime,
        duration_minutes: int = 60
    ) -> List[Tuple[datetime, datetime]]:
        """
        Get available time slots for a given date.

        Business Rule: Return available slots between 9 AM and 6 PM.
        """
        # Get existing appointments for the organizer on target date
        appointments = self.get_appointments_for_date(target_date)
        organizer_appointments = [
            a for a in appointments
            if a.organizer_id == organizer_id and a.status != AppointmentStatus.CANCELLED
        ]

        # Business hours: 9 AM to 6 PM
        work_start = target_date.replace(hour=9, minute=0, second=0, microsecond=0)
        work_end = target_date.replace(hour=18, minute=0, second=0, microsecond=0)

        # Find free slots
        available = []
        current = work_start

        sorted_appointments = sorted(organizer_appointments, key=lambda a: a.start_time)

        for apt in sorted_appointments:
            if current + timedelta(minutes=duration_minutes) <= apt.start_time:
                available.append((current, apt.start_time))
            current = max(current, apt.end_time)

        # Check remaining time until end of day
        if current + timedelta(minutes=duration_minutes) <= work_end:
            available.append((current, work_end))

        return available

    def get_appointment_statistics(self) -> dict:
        """Get appointment statistics for reporting."""
        results = self.db.collection(self.COLLECTION).get()
        appointments = [Appointment.from_dict(doc.to_dict()) for doc in results]

        stats = {
            'total': len(appointments),
            'by_status': {},
            'today': 0,
            'this_week': 0,
            'no_show_rate': 0,
        }

        now = datetime.now()
        week_from_now = now + timedelta(days=7)
        completed_count = 0
        no_show_count = 0

        for apt in appointments:
            # Count by status
            status = apt.status.value
            stats['by_status'][status] = stats['by_status'].get(status, 0) + 1

            # Count today
            if apt.start_time.date() == now.date():
                stats['today'] += 1

            # Count this week
            if now <= apt.start_time <= week_from_now:
                stats['this_week'] += 1

            # Track no-show rate
            if apt.status == AppointmentStatus.COMPLETED:
                completed_count += 1
            elif apt.status == AppointmentStatus.NO_SHOW:
                no_show_count += 1

        total_finished = completed_count + no_show_count
        if total_finished > 0:
            stats['no_show_rate'] = round(no_show_count / total_finished * 100, 1)

        return stats
