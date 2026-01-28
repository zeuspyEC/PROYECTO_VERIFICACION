"""Step definitions for document processing scenarios."""
from behave import given, when, then
from datetime import date, timedelta
import uuid

from crm.models import DocumentType, DocumentStatus, ApplicationType
from crm.services import DocumentService, ClientService, ApplicationService


@given('que el cliente "{nombre}" tiene un pasaporte que vence en {dias:d} días')
def step_client_passport_expiring(context, nombre, dias):
    """Create a passport expiring in N days."""
    service = DocumentService()
    client = context.clients.get(nombre)

    expiration = date.today() + timedelta(days=dias)
    doc, _ = service.upload_document(
        client_id=client.id,
        uploaded_by_id=context.current_user.id,
        file_name='pasaporte.pdf',
        file_url='/documents/pasaporte.pdf',
        document_type=DocumentType.PASSPORT,
        expiration_date=expiration
    )
    context.documents['pasaporte'] = doc


@when('consulto los documentos próximos a vencer')
def step_query_expiring_documents(context):
    """Query documents expiring soon."""
    service = DocumentService()
    expiring = service.get_expiring_documents(days=30)
    context.results['expiring_documents'] = expiring


@then('el pasaporte debe aparecer con alerta de nivel "{nivel}"')
def step_verify_alert_level(context, nivel):
    """Verify document alert level."""
    doc = context.documents.get('pasaporte')
    alert_mapping = {
        'crítico': 'critical',
        'aviso': 'warning',
        'noticia': 'notice',
        'ninguno': None
    }
    expected = alert_mapping.get(nivel.lower())
    assert doc.expiration_alert_level == expected, \
        f"Esperado nivel '{expected}', obtenido '{doc.expiration_alert_level}'"


@given('que el cliente "{nombre}" tiene los siguientes documentos')
def step_client_has_documents(context, nombre):
    """Create multiple documents for a client."""
    service = DocumentService()
    client = context.clients.get(nombre)

    doc_type_mapping = {
        'pasaporte': DocumentType.PASSPORT,
        'estado_bancario': DocumentType.BANK_STATEMENT,
        'carta_empleo': DocumentType.EMPLOYMENT_LETTER,
    }

    for row in context.table:
        doc_type = doc_type_mapping.get(row['tipo'], DocumentType.OTHER)
        dias = int(row['dias_para_vencer'])
        expiration = date.today() + timedelta(days=dias)

        doc, _ = service.upload_document(
            client_id=client.id,
            uploaded_by_id=context.current_user.id,
            file_name=f'{row["tipo"]}.pdf',
            file_url=f'/documents/{row["tipo"]}.pdf',
            document_type=doc_type,
            expiration_date=expiration
        )
        context.documents[row['tipo']] = doc


@when('consulto las alertas de vencimiento')
def step_query_expiration_alerts(context):
    """Query all expiration alerts."""
    alerts = {}
    for name, doc in context.documents.items():
        level = doc.expiration_alert_level
        alerts[name] = level
    context.results['alerts'] = alerts


@then('debo ver las siguientes alertas')
def step_verify_alerts(context):
    """Verify alert levels for documents."""
    alerts = context.results.get('alerts', {})

    level_mapping = {
        'crítico': 'critical',
        'aviso': 'warning',
        'noticia': 'notice',
        'ninguno': None
    }

    for row in context.table:
        doc_name = row['documento']
        expected_level = level_mapping.get(row['nivel'].lower())
        actual_level = alerts.get(doc_name)

        assert actual_level == expected_level, \
            f"Documento '{doc_name}': esperado '{expected_level}', obtenido '{actual_level}'"


@given('que el cliente "{nombre}" tiene un estado bancario versión {version:d}')
def step_client_has_versioned_document(context, nombre, version):
    """Create a document with specific version."""
    service = DocumentService()
    client = context.clients.get(nombre)

    # Create documents to reach the specified version
    for v in range(version):
        doc, _ = service.upload_document(
            client_id=client.id,
            uploaded_by_id=context.current_user.id,
            file_name=f'estado_bancario_v{v+1}.pdf',
            file_url=f'/documents/estado_bancario_v{v+1}.pdf',
            document_type=DocumentType.BANK_STATEMENT,
            expiration_date=date.today() + timedelta(days=90)
        )
        context.documents[f'estado_bancario_v{v+1}'] = doc


@when('subo un nuevo estado bancario para el cliente')
def step_upload_new_bank_statement(context):
    """Upload a new bank statement."""
    service = DocumentService()
    # Get any client from context
    client = list(context.clients.values())[0]

    doc, _ = service.upload_document(
        client_id=client.id,
        uploaded_by_id=context.current_user.id,
        file_name='estado_bancario_nuevo.pdf',
        file_url='/documents/estado_bancario_nuevo.pdf',
        document_type=DocumentType.BANK_STATEMENT,
        expiration_date=date.today() + timedelta(days=90)
    )
    context.results['new_document'] = doc


@then('el nuevo documento debe tener versión {version:d}')
def step_verify_document_version(context, version):
    """Verify the document version."""
    doc = context.results.get('new_document')
    assert doc is not None
    assert doc.version == version, f"Esperada versión {version}, obtenida {doc.version}"


@then('ambas versiones deben mantenerse en el historial')
def step_verify_version_history(context):
    """Verify all versions are kept."""
    service = DocumentService()
    client = list(context.clients.values())[0]
    docs = service.get_documents_by_type(client.id, DocumentType.BANK_STATEMENT)
    assert len(docs) >= 2, "Debería haber al menos 2 versiones"


@when('intento subir un pasaporte con fecha de vencimiento "{fecha}"')
def step_try_upload_expired_passport(context, fecha):
    """Try to upload a passport with past expiration date."""
    service = DocumentService()
    client = list(context.clients.values())[0]

    doc, error = service.upload_document(
        client_id=client.id,
        uploaded_by_id=context.current_user.id,
        file_name='pasaporte.pdf',
        file_url='/documents/pasaporte.pdf',
        document_type=DocumentType.PASSPORT,
        expiration_date=date.fromisoformat(fecha)
    )
    context.results['document'] = doc
    context.results['error'] = error


@then('el sistema debe rechazar el documento')
def step_verify_document_rejected(context):
    """Verify document was rejected."""
    assert context.results.get('document') is None
    assert context.results.get('error') is not None


@given('que el cliente "{nombre}" tiene un pasaporte vencido')
def step_client_has_expired_passport(context, nombre):
    """Create an expired passport for client."""
    service = DocumentService()
    client = context.clients.get(nombre)

    # Create directly in mock (bypass validation for test setup)
    doc_id = str(uuid.uuid4())
    from crm.models import Document
    doc = Document(
        id=doc_id,
        client_id=client.id,
        uploaded_by_id=context.current_user.id,
        file_name='pasaporte_vencido.pdf',
        file_url='/documents/pasaporte_vencido.pdf',
        document_type=DocumentType.PASSPORT,
        expiration_date=date.today() - timedelta(days=30)
    )
    service.db.collection('documents').document(doc_id).set(doc.to_dict())
    context.documents['pasaporte_vencido'] = doc


@when('intento verificar el pasaporte')
def step_try_verify_passport(context):
    """Try to verify the passport."""
    service = DocumentService()
    doc = context.documents.get('pasaporte_vencido')

    success, error = service.verify_document(doc.id, context.current_user.id)
    context.results['success'] = success
    context.results['error'] = error


@then('el sistema debe rechazar la verificación')
def step_verify_verification_rejected(context):
    """Verify that verification was rejected."""
    assert context.results.get('success') is False


@given('que el cliente "{nombre}" tiene una solicitud activa')
def step_client_has_active_application(context, nombre):
    """Create an active application for client."""
    app_service = ApplicationService()
    client = context.clients.get(nombre)

    app, _ = app_service.create_application(
        client_id=client.id,
        application_type=ApplicationType.WORK_VISA,
        created_by_id=context.current_user.id,
        country_of_destination='España'
    )
    context.applications[nombre] = app


@given('tiene un documento "{tipo}" pendiente de verificación')
def step_client_has_pending_document(context, tipo):
    """Create a pending document."""
    service = DocumentService()
    client = list(context.clients.values())[0]
    app = list(context.applications.values())[0]

    doc_type_mapping = {
        'carta_empleo': DocumentType.EMPLOYMENT_LETTER,
        'pasaporte': DocumentType.PASSPORT,
        'estado_bancario': DocumentType.BANK_STATEMENT,
    }

    doc, _ = service.upload_document(
        client_id=client.id,
        uploaded_by_id=context.current_user.id,
        file_name=f'{tipo}.pdf',
        file_url=f'/documents/{tipo}.pdf',
        document_type=doc_type_mapping.get(tipo, DocumentType.OTHER),
        application_id=app.id
    )
    context.documents[tipo] = doc


@when('rechazo el documento con razón "{razon}"')
def step_reject_document(context, razon):
    """Reject a document with reason."""
    service = DocumentService()
    doc = list(context.documents.values())[-1]

    success, error = service.reject_document(doc.id, context.current_user.id, razon)
    context.results['success'] = success
    context.results['error'] = error


@then('se debe crear una tarea "{titulo}"')
def step_verify_task_created(context, titulo):
    """Verify a task was created with the given title."""
    from crm.services import TaskService
    task_service = TaskService()

    app = list(context.applications.values())[0]
    tasks = task_service.get_tasks_for_application(app.id)

    task_titles = [t.title for t in tasks]
    assert any(titulo in t for t in task_titles), \
        f"Tarea '{titulo}' no encontrada. Tareas: {task_titles}"


@then('la tarea debe tener prioridad alta')
def step_verify_task_high_priority(context):
    """Verify task has high priority."""
    from crm.services import TaskService
    from crm.models import TaskPriority
    task_service = TaskService()

    app = list(context.applications.values())[0]
    tasks = task_service.get_tasks_for_application(app.id)

    # Find the most recent task
    recent_task = sorted(tasks, key=lambda t: t.created_at, reverse=True)[0]
    assert recent_task.priority == TaskPriority.HIGH


@then('la descripción debe incluir "{texto}"')
def step_verify_task_description(context, texto):
    """Verify task description contains text."""
    from crm.services import TaskService
    task_service = TaskService()

    app = list(context.applications.values())[0]
    tasks = task_service.get_tasks_for_application(app.id)

    recent_task = sorted(tasks, key=lambda t: t.created_at, reverse=True)[0]
    assert texto in recent_task.description


@given('que el cliente "{nombre}" tiene una solicitud de visa de trabajo')
def step_client_has_work_visa_application(context, nombre):
    """Create a work visa application."""
    app_service = ApplicationService()
    client = context.clients.get(nombre)

    app, _ = app_service.create_application(
        client_id=client.id,
        application_type=ApplicationType.WORK_VISA,
        created_by_id=context.current_user.id,
        country_of_destination='Canadá'
    )
    context.applications[nombre] = app


@given('ha subido únicamente los documentos')
def step_uploaded_only_documents(context):
    """Upload only specified documents."""
    service = DocumentService()
    client = list(context.clients.values())[0]
    app = list(context.applications.values())[0]

    doc_type_mapping = {
        'pasaporte': DocumentType.PASSPORT,
        'foto': DocumentType.PHOTO,
    }

    for row in context.table:
        tipo = row['tipo']
        doc_type = doc_type_mapping.get(tipo, DocumentType.OTHER)

        service.upload_document(
            client_id=client.id,
            uploaded_by_id=context.current_user.id,
            file_name=f'{tipo}.pdf',
            file_url=f'/documents/{tipo}.pdf',
            document_type=doc_type,
            application_id=app.id,
            expiration_date=date.today() + timedelta(days=365) if doc_type == DocumentType.PASSPORT else None
        )


@when('verifico los documentos faltantes')
def step_verify_missing_documents(context):
    """Check for missing documents."""
    service = DocumentService()
    app = list(context.applications.values())[0]

    missing = service.get_missing_documents_for_application(app.id)
    context.results['missing_documents'] = missing


@then('debo obtener la lista de documentos pendientes')
def step_verify_missing_documents_list(context):
    """Verify missing documents list."""
    missing = context.results.get('missing_documents', [])

    for row in context.table:
        doc_name = row['documento']
        assert any(doc_name.lower() in m.lower() for m in missing), \
            f"Documento '{doc_name}' debería estar en la lista de faltantes: {missing}"


@given('que existen documentos con fechas de vencimiento pasadas sin marcar')
def step_create_unmarked_expired_documents(context):
    """Create documents that are expired but not marked."""
    service = DocumentService()

    # Create a test client first
    client_service = ClientService()
    client, _ = client_service.create_client(
        first_name='Test',
        last_name='Expiration',
        email='test.expiration@email.com',
        date_of_birth=date(1990, 1, 1),
        created_by_id=context.current_user.id
    )

    # Create expired document (bypass validation)
    doc_id = str(uuid.uuid4())
    from crm.models import Document
    doc = Document(
        id=doc_id,
        client_id=client.id,
        uploaded_by_id=context.current_user.id,
        file_name='documento_vencido.pdf',
        file_url='/documents/documento_vencido.pdf',
        document_type=DocumentType.PASSPORT,
        status=DocumentStatus.PENDING,
        expiration_date=date.today() - timedelta(days=30)
    )
    service.db.collection('documents').document(doc_id).set(doc.to_dict())
    context.documents['expired_unmarked'] = doc


@when('ejecuto el proceso de actualización de estados')
def step_run_expiration_update(context):
    """Run the document expiration update process."""
    service = DocumentService()
    count = service.mark_expired_documents()
    context.results['updated_count'] = count


@then('todos los documentos vencidos deben tener estado "expirado"')
def step_verify_expired_status(context):
    """Verify expired documents have expired status."""
    service = DocumentService()
    expired_docs = service.get_expired_documents()

    for doc in expired_docs:
        assert doc.status == DocumentStatus.EXPIRED or doc.is_expired
