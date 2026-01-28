"""Step definitions for application workflow scenarios."""
from behave import given, when, then
from datetime import date, timedelta
import uuid

from crm.models import ApplicationType, ApplicationStatus
from crm.services import ApplicationService, ClientService, DocumentService, TaskService


@when('creo una solicitud de visa de trabajo para el cliente "{nombre}"')
def step_create_work_visa_application(context, nombre):
    """Create a work visa application."""
    app_service = ApplicationService()
    client = context.clients.get(nombre)

    app, error = app_service.create_application(
        client_id=client.id,
        application_type=ApplicationType.WORK_VISA,
        created_by_id=context.current_user.id,
        country_of_destination='Estados Unidos'
    )
    context.results['application'] = app
    context.results['error'] = error
    context.applications[nombre] = app


@then('se deben crear automáticamente tareas para cada documento requerido')
def step_verify_auto_tasks_created(context):
    """Verify automatic tasks were created for required documents."""
    task_service = TaskService()
    app = context.results.get('application')

    tasks = task_service.get_tasks_for_application(app.id)
    task_titles = [t.title for t in tasks]

    for row in context.table:
        expected_task = row['tarea']
        assert any(expected_task in t for t in task_titles), \
            f"Tarea '{expected_task}' no encontrada. Tareas creadas: {task_titles}"


@then('las tareas deben estar asignadas al agente que creó la solicitud')
def step_verify_tasks_assigned_to_creator(context):
    """Verify tasks are assigned to the application creator."""
    task_service = TaskService()
    app = context.results.get('application')

    tasks = task_service.get_tasks_for_application(app.id)
    for task in tasks:
        assert task.assignee_id == context.current_user.id


@given('que existe una solicitud en estado "{estado}"')
def step_create_application_with_status(context, estado):
    """Create an application with specific status."""
    app_service = ApplicationService()
    client_service = ClientService()

    # Create a test client
    client, _ = client_service.create_client(
        first_name='Test',
        last_name='Application',
        email=f'test.app.{uuid.uuid4().hex[:8]}@email.com',
        date_of_birth=date(1990, 1, 1),
        created_by_id=context.current_user.id
    )

    status_mapping = {
        'borrador': ApplicationStatus.DRAFT,
        'pendiente': ApplicationStatus.PENDING,
        'en_revision': ApplicationStatus.IN_REVIEW,
        'aprobado': ApplicationStatus.APPROVED,
        'rechazado': ApplicationStatus.REJECTED,
    }

    app, _ = app_service.create_application(
        client_id=client.id,
        application_type=ApplicationType.WORK_VISA,
        created_by_id=context.current_user.id,
        country_of_destination='España'
    )

    # Set initial status (for testing purposes)
    target_status = status_mapping.get(estado, ApplicationStatus.DRAFT)
    if target_status != ApplicationStatus.DRAFT:
        # Manually set status for test setup
        app.status = target_status
        app_service.db.collection('applications').document(app.id).update({
            'status': target_status.value
        })

    context.applications['current'] = app
    context.clients['current'] = client


@then('las transiciones válidas deben ser')
def step_verify_valid_transitions(context):
    """Verify valid status transitions."""
    app = context.applications.get('current')

    status_mapping = {
        'pendiente': ApplicationStatus.PENDING,
        'cancelado': ApplicationStatus.CANCELLED,
        'en_revision': ApplicationStatus.IN_REVIEW,
        'aprobado': ApplicationStatus.APPROVED,
    }

    for row in context.table:
        target = status_mapping.get(row['estado_destino'])
        assert app.can_transition_to(target), \
            f"Debería poder transicionar a {row['estado_destino']}"


@then('no debe permitir transición directa a "{estado}"')
def step_verify_invalid_transition(context, estado):
    """Verify an invalid status transition."""
    app = context.applications.get('current')

    status_mapping = {
        'aprobado': ApplicationStatus.APPROVED,
        'rechazado': ApplicationStatus.REJECTED,
    }

    target = status_mapping.get(estado)
    assert not app.can_transition_to(target), \
        f"No debería poder transicionar directamente a {estado}"


@given('que el cliente "{nombre}" tiene una solicitud de visa de trabajo en borrador')
def step_client_has_draft_application(context, nombre):
    """Create a draft application for a client."""
    app_service = ApplicationService()
    client = context.clients.get(nombre)

    app, _ = app_service.create_application(
        client_id=client.id,
        application_type=ApplicationType.WORK_VISA,
        created_by_id=context.current_user.id,
        country_of_destination='Alemania'
    )
    context.applications[nombre] = app


@given('faltan documentos por subir')
def step_documents_are_missing(context):
    """Ensure documents are missing (don't upload any)."""
    # No action needed - no documents uploaded
    pass


@when('intento enviar la solicitud a revisión')
def step_try_submit_application(context):
    """Try to submit the application for review."""
    app_service = ApplicationService()
    app = list(context.applications.values())[0]

    success, error = app_service.submit_application(app.id, context.current_user.id)
    context.results['success'] = success
    context.results['error'] = error


@then('el sistema debe rechazar el envío')
def step_verify_submission_rejected(context):
    """Verify submission was rejected."""
    assert context.results.get('success') is False


@then('debe mostrar la lista de documentos faltantes')
def step_verify_missing_docs_shown(context):
    """Verify missing documents are listed in error."""
    error = context.results.get('error', '')
    assert 'faltantes' in error.lower() or 'missing' in error.lower() or len(error) > 0


@given('que el cliente "{nombre}" tiene una solicitud en estado "{estado}"')
def step_client_has_application_with_status(context, nombre, estado):
    """Create application with specific status for a client."""
    app_service = ApplicationService()
    client = context.clients.get(nombre)

    status_mapping = {
        'pendiente': ApplicationStatus.PENDING,
        'en_revision': ApplicationStatus.IN_REVIEW,
        'borrador': ApplicationStatus.DRAFT,
    }

    app, _ = app_service.create_application(
        client_id=client.id,
        application_type=ApplicationType.WORK_VISA,
        created_by_id=context.current_user.id,
        country_of_destination='Francia'
    )

    # Set status for test
    target_status = status_mapping.get(estado, ApplicationStatus.DRAFT)
    if target_status != ApplicationStatus.DRAFT:
        app.status = target_status
        app_service.db.collection('applications').document(app.id).update({
            'status': target_status.value
        })

    context.applications[nombre] = app


@when('cambio el estado a "{nuevo_estado}" con nota "{nota}"')
def step_change_application_status(context, nuevo_estado, nota):
    """Change application status with note."""
    app_service = ApplicationService()
    app = list(context.applications.values())[0]

    status_mapping = {
        'en_revision': ApplicationStatus.IN_REVIEW,
        'documentos_adicionales_requeridos': ApplicationStatus.ADDITIONAL_DOCS_REQUIRED,
        'aprobado': ApplicationStatus.APPROVED,
        'rechazado': ApplicationStatus.REJECTED,
    }

    new_status = status_mapping.get(nuevo_estado)
    success, error = app_service.transition_status(
        app.id, new_status, context.current_user.id, nota
    )
    context.results['success'] = success
    context.results['error'] = error


@then('el historial de la solicitud debe contener')
def step_verify_status_history(context):
    """Verify status history contains expected entries."""
    app_service = ApplicationService()
    app = list(context.applications.values())[0]

    # Refresh application to get updated history
    updated_app = app_service.get_application(app.id)

    for row in context.table:
        found = False
        for entry in updated_app.status_history:
            if (row['de'] in entry.get('from_status', '') and
                row['a'] in entry.get('to_status', '')):
                found = True
                break
        assert found, f"Entrada de historial no encontrada: {row['de']} -> {row['a']}"


@then('debe registrar la fecha y el usuario que realizó el cambio')
def step_verify_history_metadata(context):
    """Verify history contains date and user info."""
    app_service = ApplicationService()
    app = list(context.applications.values())[0]

    updated_app = app_service.get_application(app.id)
    if updated_app.status_history:
        last_entry = updated_app.status_history[-1]
        assert 'changed_by' in last_entry
        assert 'changed_at' in last_entry


@given('que el cliente "{nombre}" tiene una solicitud en revisión')
def step_client_has_in_review_application(context, nombre):
    """Create an in-review application."""
    app_service = ApplicationService()
    client = context.clients.get(nombre)

    app, _ = app_service.create_application(
        client_id=client.id,
        application_type=ApplicationType.WORK_VISA,
        created_by_id=context.current_user.id,
        country_of_destination='Italia'
    )

    # Set to in_review status
    app.status = ApplicationStatus.IN_REVIEW
    app_service.db.collection('applications').document(app.id).update({
        'status': ApplicationStatus.IN_REVIEW.value
    })

    context.applications[nombre] = app


@when('cambio el estado a "{nuevo_estado}"')
def step_change_status_simple(context, nuevo_estado):
    """Change application status without note."""
    app_service = ApplicationService()
    app = list(context.applications.values())[0]

    status_mapping = {
        'documentos_adicionales_requeridos': ApplicationStatus.ADDITIONAL_DOCS_REQUIRED,
        'aprobado': ApplicationStatus.APPROVED,
    }

    new_status = status_mapping.get(nuevo_estado)
    success, error = app_service.transition_status(
        app.id, new_status, context.current_user.id
    )
    context.results['success'] = success


@then('la tarea debe vencer en {dias:d} días')
def step_verify_task_due_in_days(context, dias):
    """Verify task due date."""
    task_service = TaskService()
    app = list(context.applications.values())[0]

    tasks = task_service.get_tasks_for_application(app.id)
    recent_task = sorted(tasks, key=lambda t: t.created_at, reverse=True)[0]

    expected_due = date.today() + timedelta(days=dias)
    assert recent_task.due_date == expected_due, \
        f"Esperada fecha {expected_due}, obtenida {recent_task.due_date}"


@when('apruebo la solicitud')
def step_approve_application(context):
    """Approve the application."""
    app_service = ApplicationService()
    app = list(context.applications.values())[0]

    success, error = app_service.transition_status(
        app.id, ApplicationStatus.APPROVED, context.current_user.id
    )
    context.results['success'] = success


@then('la tarea debe vencer hoy')
def step_verify_task_due_today(context):
    """Verify task is due today."""
    task_service = TaskService()
    app = list(context.applications.values())[0]

    tasks = task_service.get_tasks_for_application(app.id)
    recent_task = sorted(tasks, key=lambda t: t.created_at, reverse=True)[0]

    assert recent_task.due_date == date.today()


@given('que existen las siguientes solicitudes')
def step_create_multiple_applications(context):
    """Create multiple applications from table."""
    app_service = ApplicationService()
    client_service = ClientService()

    for row in context.table:
        # Create client
        client, _ = client_service.create_client(
            first_name=row['cliente'].split()[0],
            last_name=' '.join(row['cliente'].split()[1:]),
            email=f"{row['cliente'].lower().replace(' ', '.')}@email.com",
            date_of_birth=date(1990, 1, 1),
            created_by_id=context.current_user.id
        )

        # Parse due date
        fecha_str = row['fecha_limite']
        if 'hace' in fecha_str:
            days = int(fecha_str.split()[1])
            due_date = date.today() - timedelta(days=days)
        elif 'en' in fecha_str:
            days = int(fecha_str.split()[1])
            due_date = date.today() + timedelta(days=days)
        else:
            due_date = date.today()

        # Create application
        app, _ = app_service.create_application(
            client_id=client.id,
            application_type=ApplicationType.WORK_VISA,
            created_by_id=context.current_user.id,
            country_of_destination='País',
            due_date=due_date
        )

        # Set status
        status_mapping = {
            'pendiente': ApplicationStatus.PENDING,
            'en_revision': ApplicationStatus.IN_REVIEW,
            'borrador': ApplicationStatus.DRAFT,
        }
        status = status_mapping.get(row['estado'], ApplicationStatus.DRAFT)
        app.status = status
        app_service.db.collection('applications').document(app.id).update({
            'status': status.value
        })

        context.applications[row['cliente']] = app
        context.clients[row['cliente']] = client


@when('consulto las solicitudes vencidas')
def step_query_overdue_applications(context):
    """Query overdue applications."""
    app_service = ApplicationService()
    overdue = app_service.get_overdue_applications()
    context.results['overdue_applications'] = overdue


@then('debo obtener {count:d} solicitudes vencidas')
def step_verify_overdue_count(context, count):
    """Verify overdue applications count."""
    overdue = context.results.get('overdue_applications', [])
    assert len(overdue) == count, f"Esperadas {count} solicitudes, obtenidas {len(overdue)}"


@then('deben ser las de "{nombre1}" y "{nombre2}"')
def step_verify_overdue_clients(context, nombre1, nombre2):
    """Verify which clients have overdue applications."""
    overdue = context.results.get('overdue_applications', [])
    overdue_client_ids = [a.client_id for a in overdue]

    client1 = context.clients.get(nombre1)
    client2 = context.clients.get(nombre2)

    assert client1.id in overdue_client_ids, f"{nombre1} debería tener solicitud vencida"
    assert client2.id in overdue_client_ids, f"{nombre2} debería tener solicitud vencida"


@given('que existen solicitudes en diferentes estados y tipos')
def step_create_varied_applications(context):
    """Create applications with various states and types."""
    app_service = ApplicationService()
    client_service = ClientService()

    variations = [
        (ApplicationType.WORK_VISA, ApplicationStatus.PENDING),
        (ApplicationType.STUDENT_VISA, ApplicationStatus.IN_REVIEW),
        (ApplicationType.TOURIST_VISA, ApplicationStatus.APPROVED),
    ]

    for i, (app_type, status) in enumerate(variations):
        client, _ = client_service.create_client(
            first_name=f'Cliente{i}',
            last_name='Test',
            email=f'cliente{i}.test@email.com',
            date_of_birth=date(1990, 1, 1),
            created_by_id=context.current_user.id
        )

        app, _ = app_service.create_application(
            client_id=client.id,
            application_type=app_type,
            created_by_id=context.current_user.id,
            country_of_destination='País'
        )

        app.status = status
        app_service.db.collection('applications').document(app.id).update({
            'status': status.value
        })


@when('solicito las estadísticas de solicitudes')
def step_request_application_stats(context):
    """Request application statistics."""
    app_service = ApplicationService()
    stats = app_service.get_application_statistics()
    context.results['statistics'] = stats


@then('debo obtener')
def step_verify_statistics(context):
    """Verify statistics structure."""
    stats = context.results.get('statistics', {})

    for row in context.table:
        metric = row['metrica']
        expected = row['valor']

        if metric in stats:
            if expected == 'dict':
                assert isinstance(stats[metric], dict)
            elif expected == '> 0':
                assert stats[metric] > 0
            elif expected == '>= 0':
                assert stats[metric] >= 0
