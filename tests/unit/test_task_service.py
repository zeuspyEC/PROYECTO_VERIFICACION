"""Unit tests for TaskService."""
import pytest
from datetime import date, timedelta
import uuid

from crm.models import TaskStatus, TaskPriority


class TestTaskService:
    """Tests for task management functionality."""

    def test_create_task_success(self, task_service, user_id):
        """Test successful task creation."""
        task = task_service.create_task(
            title='Recopilar documentos',
            due_date=date.today() + timedelta(days=7),
            created_by_id=user_id,
            priority=TaskPriority.MEDIUM
        )

        assert task is not None
        assert task.status == TaskStatus.PENDING
        assert task.priority == TaskPriority.MEDIUM

    def test_task_with_string_priority(self, task_service, user_id):
        """Test task creation with string priority."""
        task = task_service.create_task(
            title='Tarea con prioridad string',
            due_date=date.today() + timedelta(days=5),
            created_by_id=user_id,
            priority='high'
        )

        assert task.priority == TaskPriority.HIGH

    def test_complete_task(self, task_service, user_id):
        """Test task completion."""
        task = task_service.create_task(
            title='Tarea a completar',
            due_date=date.today() + timedelta(days=3),
            created_by_id=user_id
        )

        success, error = task_service.complete_task(task.id, user_id)

        assert success is True
        completed_task = task_service.get_task(task.id)
        assert completed_task.status == TaskStatus.COMPLETED
        assert completed_task.completed_at is not None

    def test_complete_already_completed_task(self, task_service, user_id):
        """Test completing an already completed task."""
        task = task_service.create_task(
            title='Tarea ya completada',
            due_date=date.today(),
            created_by_id=user_id
        )

        # Complete once
        task_service.complete_task(task.id, user_id)

        # Try to complete again
        success, error = task_service.complete_task(task.id, user_id)

        assert success is False
        assert error is not None

    def test_task_overdue_detection(self, task_service, user_id):
        """Test overdue task detection."""
        task = task_service.create_task(
            title='Tarea vencida',
            due_date=date.today() - timedelta(days=3),
            created_by_id=user_id
        )

        assert task.is_overdue is True
        assert task.days_until_due < 0

    def test_get_overdue_tasks(self, task_service, user_id):
        """Test retrieving overdue tasks."""
        # Create overdue task
        task_service.create_task(
            title='Tarea vencida para lista',
            due_date=date.today() - timedelta(days=2),
            created_by_id=user_id
        )

        overdue = task_service.get_overdue_tasks()
        assert len(overdue) >= 1

    def test_get_tasks_due_today(self, task_service, user_id):
        """Test retrieving tasks due today."""
        task_service.create_task(
            title='Tarea para hoy',
            due_date=date.today(),
            created_by_id=user_id
        )

        today_tasks = task_service.get_tasks_due_today()
        assert len(today_tasks) >= 1

    def test_get_high_priority_tasks(self, task_service, user_id):
        """Test retrieving high priority tasks."""
        task_service.create_task(
            title='Tarea urgente',
            due_date=date.today() + timedelta(days=1),
            created_by_id=user_id,
            priority=TaskPriority.URGENT
        )

        high_priority = task_service.get_high_priority_tasks()
        assert len(high_priority) >= 1

    def test_reassign_task(self, task_service, user_id):
        """Test task reassignment."""
        task = task_service.create_task(
            title='Tarea a reasignar',
            due_date=date.today() + timedelta(days=5),
            created_by_id=user_id,
            assignee_id=user_id
        )

        new_assignee = str(uuid.uuid4())
        success, error = task_service.reassign_task(task.id, new_assignee, user_id)

        assert success is True

    def test_cancel_task(self, task_service, user_id):
        """Test task cancellation."""
        task = task_service.create_task(
            title='Tarea a cancelar',
            due_date=date.today() + timedelta(days=5),
            created_by_id=user_id
        )

        success, error = task_service.cancel_task(task.id)

        assert success is True
        cancelled = task_service.get_task(task.id)
        assert cancelled.status == TaskStatus.CANCELLED

    def test_get_tasks_for_user(self, task_service, user_id):
        """Test retrieving tasks for a specific user."""
        task_service.create_task(
            title='Mi tarea 1',
            due_date=date.today() + timedelta(days=3),
            created_by_id=user_id,
            assignee_id=user_id
        )
        task_service.create_task(
            title='Mi tarea 2',
            due_date=date.today() + timedelta(days=5),
            created_by_id=user_id,
            assignee_id=user_id
        )

        tasks = task_service.get_tasks_for_user(user_id)
        assert len(tasks) >= 2

    def test_update_priority(self, task_service, user_id):
        """Test updating task priority."""
        task = task_service.create_task(
            title='Tarea cambio prioridad',
            due_date=date.today() + timedelta(days=5),
            created_by_id=user_id,
            priority=TaskPriority.LOW
        )

        success, error = task_service.update_priority(task.id, TaskPriority.URGENT)

        assert success is True

    def test_task_statistics(self, task_service, user_id):
        """Test task statistics calculation."""
        task_service.create_task(
            title='Tarea para estadísticas',
            due_date=date.today() + timedelta(days=3),
            created_by_id=user_id,
            assignee_id=user_id
        )

        stats = task_service.get_task_statistics(user_id)

        assert 'total' in stats
        assert 'by_status' in stats
        assert 'by_priority' in stats
        assert 'overdue' in stats
        assert stats['total'] >= 1
