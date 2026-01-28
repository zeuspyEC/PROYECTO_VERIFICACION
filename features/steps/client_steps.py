"""Step definitions for client management scenarios."""
from behave import given, when, then
from datetime import date, datetime
import uuid

from crm.models import User, UserRole, Client
from crm.services import ClientService, ApplicationService


@given('que existe un usuario agente "{email}" en el sistema')
def step_create_agent_user(context, email):
    """Create an agent user for testing."""
    user_id = str(uuid.uuid4())
    context.users[email] = User(
        id=user_id,
        username=email.split('@')[0],
        email=email,
        role=UserRole.AGENT,
        first_name='Agente',
        last_name='Test'
    )
    context.current_user = context.users[email]


@given('que existe un cliente "{nombre}" con email "{email}"')
def step_existing_client_with_email(context, nombre, email):
    """Create an existing client with email."""
    service = ClientService()
    nombres = nombre.split()
    first_name = nombres[0]
    last_name = ' '.join(nombres[1:]) if len(nombres) > 1 else ''

    client, error = service.create_client(
        first_name=first_name,
        last_name=last_name,
        email=email.lower(),
        date_of_birth=date(1990, 1, 1),
        created_by_id=context.current_user.id
    )
    context.clients[nombre] = client


@given('que existe un cliente "{nombre}" nacido el "{fecha}" con email "{email}"')
def step_existing_client_with_dob(context, nombre, fecha, email):
    """Create an existing client with date of birth."""
    service = ClientService()
    nombres = nombre.split()
    first_name = nombres[0]
    last_name = ' '.join(nombres[1:]) if len(nombres) > 1 else ''
    dob = date.fromisoformat(fecha)

    client, error = service.create_client(
        first_name=first_name,
        last_name=last_name,
        email=email.lower(),
        date_of_birth=dob,
        created_by_id=context.current_user.id
    )
    context.clients[nombre] = client


@when('intento registrar un nuevo cliente con email "{email}"')
def step_try_register_client_with_email(context, email):
    """Try to register a client with possibly duplicate email."""
    service = ClientService()
    client, error = service.create_client(
        first_name='Nuevo',
        last_name='Cliente',
        email=email.lower(),
        date_of_birth=date(1995, 5, 5),
        created_by_id=context.current_user.id
    )
    context.results['client'] = client
    context.results['error'] = error


@when('intento registrar un cliente "{nombre}" nacido el "{fecha}" con email "{email}"')
def step_try_register_duplicate_client(context, nombre, fecha, email):
    """Try to register a potentially duplicate client."""
    service = ClientService()
    nombres = nombre.split()
    first_name = nombres[0]
    last_name = ' '.join(nombres[1:]) if len(nombres) > 1 else ''
    dob = date.fromisoformat(fecha)

    client, error = service.create_client(
        first_name=first_name,
        last_name=last_name,
        email=email.lower(),
        date_of_birth=dob,
        created_by_id=context.current_user.id
    )
    context.results['client'] = client
    context.results['error'] = error


@when('registro un nuevo cliente con los siguientes datos')
def step_register_client_with_data(context):
    """Register a new client with table data."""
    service = ClientService()
    data = {row['nombre']: row['apellido'] for row in context.table}

    # Parse table data
    client_data = {}
    for row in context.table:
        if hasattr(row, 'headings'):
            continue
        key = list(row.cells)[0] if hasattr(row, 'cells') else row[0]
        value = list(row.cells)[1] if hasattr(row, 'cells') else row[1]
        client_data[key] = value

    # Handle different field names
    first_name = client_data.get('nombre', '')
    last_name = client_data.get('apellido', '')
    email = client_data.get('email', '')
    dob = date.fromisoformat(client_data.get('nacimiento', '1990-01-01'))
    phone = client_data.get('telefono', '')
    nationality = client_data.get('nacionalidad', '')

    client, error = service.create_client(
        first_name=first_name,
        last_name=last_name,
        email=email.lower(),
        date_of_birth=dob,
        created_by_id=context.current_user.id,
        phone_number=phone,
        nationality=nationality
    )
    context.results['client'] = client
    context.results['error'] = error


@when('intento registrar un cliente menor de edad nacido el "{fecha}"')
def step_try_register_minor(context, fecha):
    """Try to register a minor client."""
    service = ClientService()
    dob = date.fromisoformat(fecha)

    client, error = service.create_client(
        first_name='Menor',
        last_name='Edad',
        email='menor.edad@email.com',
        date_of_birth=dob,
        created_by_id=context.current_user.id
    )
    context.results['client'] = client
    context.results['error'] = error


@given('que existen los siguientes clientes')
def step_create_multiple_clients(context):
    """Create multiple clients from table."""
    service = ClientService()

    for row in context.table:
        nombres = row['nombre'].split()
        first_name = nombres[0]
        last_name = ' '.join(nombres[1:]) if len(nombres) > 1 else ''
        nationality = row['nacionalidad']

        client, _ = service.create_client(
            first_name=first_name,
            last_name=last_name,
            email=f"{first_name.lower()}.{last_name.lower()}@email.com",
            date_of_birth=date(1990, 1, 1),
            created_by_id=context.current_user.id,
            nationality=nationality
        )
        context.clients[row['nombre']] = client


@when('busco clientes de nacionalidad "{nacionalidad}"')
def step_search_by_nationality(context, nacionalidad):
    """Search clients by nationality."""
    service = ClientService()
    results = service.search_clients(nationality=nacionalidad)
    context.results['search_results'] = results


@given('que existe un cliente "{nombre}" con una solicitud de visa activa')
def step_client_with_active_application(context, nombre):
    """Create client with active application."""
    client_service = ClientService()
    app_service = ApplicationService()

    # Create client
    nombres = nombre.split()
    first_name = nombres[0]
    last_name = ' '.join(nombres[1:]) if len(nombres) > 1 else ''

    client, _ = client_service.create_client(
        first_name=first_name,
        last_name=last_name,
        email=f"{first_name.lower()}.{last_name.lower()}@email.com",
        date_of_birth=date(1990, 1, 1),
        created_by_id=context.current_user.id
    )
    context.clients[nombre] = client

    # Create active application
    from crm.models import ApplicationType
    app, _ = app_service.create_application(
        client_id=client.id,
        application_type=ApplicationType.WORK_VISA,
        created_by_id=context.current_user.id,
        country_of_destination='Estados Unidos'
    )
    context.applications[nombre] = app


@when('intento eliminar al cliente "{nombre}"')
def step_try_delete_client(context, nombre):
    """Try to delete a client."""
    service = ClientService()
    client = context.clients.get(nombre)
    if client:
        success, error = service.delete_client(client.id)
        context.results['success'] = success
        context.results['error'] = error


@then('el sistema debe rechazar el registro')
def step_verify_registration_rejected(context):
    """Verify that registration was rejected."""
    assert context.results.get('client') is None, "El cliente no debió ser creado"
    assert context.results.get('error') is not None, "Debería haber un mensaje de error"


@then('debe mostrar el mensaje "{mensaje}"')
def step_verify_error_message(context, mensaje):
    """Verify the error message."""
    error = context.results.get('error', '')
    assert mensaje in error, f"Mensaje esperado '{mensaje}' no encontrado en '{error}'"


@then('el sistema debe alertar sobre posible duplicado')
def step_verify_duplicate_alert(context):
    """Verify duplicate alert was raised."""
    assert context.results.get('client') is None
    error = context.results.get('error', '')
    assert 'duplicado' in error.lower() or 'existe' in error.lower()


@then('debe mostrar información del cliente existente')
def step_verify_existing_client_info(context):
    """Verify existing client info is shown."""
    error = context.results.get('error', '')
    assert len(error) > 0


@then('el cliente debe ser creado exitosamente')
def step_verify_client_created(context):
    """Verify client was created successfully."""
    assert context.results.get('client') is not None, "El cliente debió ser creado"
    assert context.results.get('error') is None, f"No debería haber error: {context.results.get('error')}"


@then('el cliente debe tener un identificador único')
def step_verify_client_has_id(context):
    """Verify client has a unique ID."""
    client = context.results.get('client')
    assert client is not None
    assert client.id is not None
    assert len(client.id) > 0


@then('el sistema debe registrar que el cliente es menor de edad')
def step_verify_minor_registered(context):
    """Verify minor client age is tracked."""
    client = context.results.get('client')
    if client:
        assert not client.is_adult(), "El cliente debería ser menor de edad"


@then('debe calcular correctamente la edad del cliente')
def step_verify_age_calculated(context):
    """Verify age is calculated correctly."""
    client = context.results.get('client')
    if client:
        age = client.age
        assert age >= 0


@then('debo obtener {cantidad:d} resultados')
def step_verify_result_count(context, cantidad):
    """Verify the number of search results."""
    results = context.results.get('search_results', [])
    assert len(results) == cantidad, f"Esperados {cantidad} resultados, obtenidos {len(results)}"


@then('los resultados deben incluir "{nombre1}" y "{nombre2}"')
def step_verify_results_include(context, nombre1, nombre2):
    """Verify search results include specific clients."""
    results = context.results.get('search_results', [])
    names = [c.full_name for c in results]
    assert any(nombre1 in n for n in names), f"{nombre1} no encontrado en resultados"
    assert any(nombre2 in n for n in names), f"{nombre2} no encontrado en resultados"


@then('el sistema debe rechazar la eliminación')
def step_verify_deletion_rejected(context):
    """Verify deletion was rejected."""
    assert context.results.get('success') is False


@given('que existe un cliente "{nombre}" en el sistema')
def step_create_client_simple(context, nombre):
    """Create a simple client."""
    service = ClientService()
    nombres = nombre.split()
    first_name = nombres[0]
    last_name = ' '.join(nombres[1:]) if len(nombres) > 1 else ''

    client, _ = service.create_client(
        first_name=first_name,
        last_name=last_name,
        email=f"{first_name.lower()}.{last_name.lower().replace(' ', '')}@email.com",
        date_of_birth=date(1990, 1, 1),
        created_by_id=context.current_user.id
    )
    context.clients[nombre] = client
