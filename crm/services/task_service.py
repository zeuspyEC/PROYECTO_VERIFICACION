"""Task management service."""
import uuid
from datetime import datetime, date, timedelta
from typing import List, Optional, Tuple, Union

from config.firebase_config import get_firestore
from crm.models import Task, TaskStatus, TaskPriority


class TaskService:
    """Service for managing tasks and workflows."""

    COLLECTION = 'tasks'

    def __init__(self):
        self.db = get_firestore()

    def create_task(
        self,
        title: str,
        due_date: date,
        created_by_id: str,
        priority: Union[TaskPriority, str] = TaskPriority.MEDIUM,
        description: str = '',
        assignee_id: Optional[str] = None,
        client_id: Optional[str] = None,
        application_id: Optional[str] = None,
    ) -> Task:
        """Create a new task."""
        if isinstance(priority, str):
            priority = TaskPriority(priority)

        task_id = str(uuid.uuid4())
        task = Task(
            id=task_id,
            title=title,
            due_date=due_date,
            created_by_id=created_by_id,
            priority=priority,
            description=description,
            assignee_id=assignee_id or created_by_id,
            client_id=client_id,
            application_id=application_id,
        )

        self.db.collection(self.COLLECTION).document(task_id).set(task.to_dict())
        return task

    def get_task(self, task_id: str) -> Optional[Task]:
        """Get task by ID."""
        doc = self.db.collection(self.COLLECTION).document(task_id).get()
        if doc.exists:
            return Task.from_dict(doc.to_dict())
        return None

    def get_tasks_for_user(self, user_id: str, include_completed: bool = False) -> List[Task]:
        """Get all tasks assigned to a user."""
        results = self.db.collection(self.COLLECTION).where(
            'assigneeId', '==', user_id
        ).get()

        tasks = [Task.from_dict(doc.to_dict()) for doc in results]

        if not include_completed:
            tasks = [t for t in tasks if t.is_open]

        return sorted(tasks, key=lambda t: (t.priority.value != 'urgent', t.due_date))

    def get_tasks_for_application(self, application_id: str) -> List[Task]:
        """Get all tasks for an application."""
        results = self.db.collection(self.COLLECTION).where(
            'applicationId', '==', application_id
        ).get()

        return [Task.from_dict(doc.to_dict()) for doc in results]

    def get_tasks_for_client(self, client_id: str) -> List[Task]:
        """Get all tasks for a client."""
        results = self.db.collection(self.COLLECTION).where(
            'clientId', '==', client_id
        ).get()

        return [Task.from_dict(doc.to_dict()) for doc in results]

    def complete_task(self, task_id: str, user_id: str) -> Tuple[bool, Optional[str]]:
        """Mark task as completed."""
        task = self.get_task(task_id)
        if not task:
            return False, "Tarea no encontrada"

        if task.status == TaskStatus.COMPLETED:
            return False, "Tarea ya está completada"

        self.db.collection(self.COLLECTION).document(task_id).update({
            'status': TaskStatus.COMPLETED.value,
            'completedAt': datetime.now()
        })

        return True, None

    def reassign_task(
        self,
        task_id: str,
        new_assignee_id: str,
        user_id: str
    ) -> Tuple[bool, Optional[str]]:
        """Reassign task to different user."""
        task = self.get_task(task_id)
        if not task:
            return False, "Tarea no encontrada"

        if not task.is_open:
            return False, "No se puede reasignar una tarea cerrada"

        self.db.collection(self.COLLECTION).document(task_id).update({
            'assigneeId': new_assignee_id
        })

        return True, None

    def update_priority(
        self,
        task_id: str,
        new_priority: TaskPriority
    ) -> Tuple[bool, Optional[str]]:
        """Update task priority."""
        task = self.get_task(task_id)
        if not task:
            return False, "Tarea no encontrada"

        self.db.collection(self.COLLECTION).document(task_id).update({
            'priority': new_priority.value
        })

        return True, None

    def get_overdue_tasks(self) -> List[Task]:
        """
        Get all overdue tasks.

        Business Rule: Track overdue tasks for accountability.
        """
        results = self.db.collection(self.COLLECTION).get()
        tasks = [Task.from_dict(doc.to_dict()) for doc in results]

        return [task for task in tasks if task.is_overdue]

    def get_tasks_due_today(self) -> List[Task]:
        """Get tasks due today."""
        results = self.db.collection(self.COLLECTION).get()
        tasks = [Task.from_dict(doc.to_dict()) for doc in results]

        today = date.today()
        return [task for task in tasks if task.is_open and task.due_date == today]

    def get_tasks_due_this_week(self) -> List[Task]:
        """Get tasks due within the current week."""
        results = self.db.collection(self.COLLECTION).get()
        tasks = [Task.from_dict(doc.to_dict()) for doc in results]

        return [
            task for task in tasks
            if task.is_open and 0 <= task.days_until_due <= 7
        ]

    def get_high_priority_tasks(self) -> List[Task]:
        """Get all high priority and urgent tasks."""
        results = self.db.collection(self.COLLECTION).get()
        tasks = [Task.from_dict(doc.to_dict()) for doc in results]

        return [
            task for task in tasks
            if task.is_open and task.priority in (TaskPriority.HIGH, TaskPriority.URGENT)
        ]

    def cancel_task(self, task_id: str) -> Tuple[bool, Optional[str]]:
        """Cancel a task."""
        task = self.get_task(task_id)
        if not task:
            return False, "Tarea no encontrada"

        if not task.is_open:
            return False, "No se puede cancelar una tarea cerrada"

        self.db.collection(self.COLLECTION).document(task_id).update({
            'status': TaskStatus.CANCELLED.value
        })

        return True, None

    def get_task_statistics(self, user_id: Optional[str] = None) -> dict:
        """Get task statistics, optionally filtered by user."""
        if user_id:
            results = self.db.collection(self.COLLECTION).where(
                'assigneeId', '==', user_id
            ).get()
        else:
            results = self.db.collection(self.COLLECTION).get()

        tasks = [Task.from_dict(doc.to_dict()) for doc in results]

        stats = {
            'total': len(tasks),
            'by_status': {},
            'by_priority': {},
            'overdue': 0,
            'due_today': 0,
            'due_this_week': 0,
            'completed_this_week': 0,
        }

        today = date.today()
        week_ago = today - timedelta(days=7)

        for task in tasks:
            # Count by status
            status = task.status.value
            stats['by_status'][status] = stats['by_status'].get(status, 0) + 1

            # Count by priority
            priority = task.priority.value
            stats['by_priority'][priority] = stats['by_priority'].get(priority, 0) + 1

            # Count overdue
            if task.is_overdue:
                stats['overdue'] += 1

            # Count due today
            if task.is_open and task.due_date == today:
                stats['due_today'] += 1

            # Count due this week
            if task.is_open and 0 <= task.days_until_due <= 7:
                stats['due_this_week'] += 1

            # Count completed this week
            if task.completed_at and task.completed_at.date() >= week_ago:
                stats['completed_this_week'] += 1

        return stats
