"""Django views for Immigration CRM."""
import json
import uuid
import base64
from datetime import datetime, date, timedelta
from django.shortcuts import render, redirect
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt

from crm.forms import (
    ClientForm, ApplicationForm, DocumentForm,
    TaskForm, AppointmentForm, LoginForm, RegisterForm
)
from crm.services import (
    ClientService, ApplicationService, DocumentService,
    TaskService, AppointmentService, UserService
)
from crm.models import ApplicationType, DocumentType, TaskPriority

# Import PDF extraction service
try:
    from crm.services.pdf_extraction_service import PDFExtractionService, ExtractionStatus
    PDF_EXTRACTION_AVAILABLE = True
except ImportError:
    PDF_EXTRACTION_AVAILABLE = False


# User authentication with Firebase
def get_current_user(request):
    """Get current user from session."""
    user = request.session.get('user')
    if not user:
        return None
    return user


def login_required(view_func):
    """Decorator to require login."""
    def wrapper(request, *args, **kwargs):
        if not request.session.get('user'):
            messages.warning(request, 'Debes iniciar sesión para acceder')
            return redirect('login')
        return view_func(request, *args, **kwargs)
    wrapper.__name__ = view_func.__name__
    return wrapper


# Authentication Views
def login_view(request):
    """User login view with Firebase authentication."""
    # If already logged in, redirect to dashboard
    if request.session.get('user'):
        return redirect('dashboard')

    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            user_service = UserService()

            # Authenticate user
            user, error = user_service.authenticate(
                email=form.cleaned_data['email'],
                password=form.cleaned_data['password']
            )

            if user:
                # Store user in session
                request.session['user'] = user
                messages.success(request, f'¡Bienvenido, {user["first_name"]}!')

                # Redirect based on role
                role = user.get('role', 'agent')
                if role == 'uploader':
                    return redirect('uploader_dashboard')
                elif role == 'reviewer':
                    return redirect('reviewer_dashboard')
                elif role == 'scheduler':
                    return redirect('scheduler_dashboard')
                else:
                    return redirect('dashboard')
            else:
                messages.error(request, error or 'Error de autenticación')
    else:
        form = LoginForm()

        # Create default users on first load (for testing)
        try:
            user_service = UserService()
            created = user_service.create_default_users()
            if created:
                print(f"[Auth] Usuarios de prueba creados: {len(created)}")
        except Exception as e:
            print(f"[Auth] Error creando usuarios: {e}")

    return render(request, 'crm/login.html', {'form': form})


def logout_view(request):
    """User logout view."""
    user = request.session.get('user', {})
    name = user.get('first_name', 'Usuario')
    request.session.flush()
    messages.info(request, f'Hasta pronto, {name}')
    return redirect('login')


def register_view(request):
    """User registration view with Firebase."""
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user_service = UserService()

            user, error = user_service.create_user(
                email=form.cleaned_data['email'],
                password=form.cleaned_data['password'],
                first_name=form.cleaned_data['first_name'],
                last_name=form.cleaned_data['last_name'],
                role='agent'  # Default role for new registrations
            )

            if user:
                messages.success(request, 'Cuenta creada exitosamente. Inicia sesión.')
                return redirect('login')
            else:
                messages.error(request, error or 'Error al crear cuenta')
    else:
        form = RegisterForm()

    return render(request, 'crm/register.html', {'form': form})


# Dashboard
@login_required
def dashboard_view(request):
    """Main dashboard view."""
    user = get_current_user(request)

    # Get statistics
    app_service = ApplicationService()
    task_service = TaskService()
    doc_service = DocumentService()
    apt_service = AppointmentService()

    context = {
        'user': user,
        'app_stats': app_service.get_application_statistics(),
        'task_stats': task_service.get_task_statistics(user['id']),
        'doc_stats': doc_service.get_document_statistics(),
        'apt_stats': apt_service.get_appointment_statistics(),
        'overdue_tasks': task_service.get_overdue_tasks()[:5],
        'today_appointments': apt_service.get_today_appointments()[:5],
        'expiring_documents': doc_service.get_expiring_documents(days=7)[:5],
    }

    return render(request, 'crm/dashboard.html', context)


# Client Views
@login_required
def client_list_view(request):
    """List all clients."""
    service = ClientService()
    user = get_current_user(request)

    query = request.GET.get('q', '')
    nationality = request.GET.get('nationality', '')

    clients = service.search_clients(query=query, nationality=nationality)

    return render(request, 'crm/clients/list.html', {
        'clients': clients,
        'query': query,
        'nationality': nationality,
        'user': user,
    })


@login_required
def client_create_view(request):
    """Create a new client."""
    user = get_current_user(request)
    service = ClientService()

    if request.method == 'POST':
        form = ClientForm(request.POST)
        if form.is_valid():
            client, error = service.create_client(
                created_by_id=user['id'],
                **form.cleaned_data
            )
            if client:
                messages.success(request, f'Cliente {client.full_name} creado exitosamente')
                return redirect('client_detail', client_id=client.id)
            else:
                messages.error(request, error)
    else:
        form = ClientForm()

    return render(request, 'crm/clients/form.html', {
        'form': form,
        'title': 'Nuevo Cliente',
        'user': user,
    })


@login_required
def client_detail_view(request, client_id):
    """View client details."""
    user = get_current_user(request)
    client_service = ClientService()
    app_service = ApplicationService()
    doc_service = DocumentService()
    apt_service = AppointmentService()

    client = client_service.get_client(client_id)
    if not client:
        messages.error(request, 'Cliente no encontrado')
        return redirect('client_list')

    applications = app_service.get_applications_for_client(client_id)
    documents = doc_service.get_documents_for_client(client_id)
    appointments = apt_service.get_appointments_for_attendee(client_id)

    return render(request, 'crm/clients/detail.html', {
        'client': client,
        'applications': applications,
        'documents': documents,
        'appointments': appointments,
        'user': user,
    })


# Application Views
@login_required
def application_list_view(request):
    """List all applications."""
    user = get_current_user(request)
    service = ApplicationService()

    # Get all applications (in production, filter by user's assignments)
    stats = service.get_application_statistics()
    overdue = service.get_overdue_applications()
    due_soon = service.get_applications_due_soon(days=7)

    return render(request, 'crm/applications/list.html', {
        'stats': stats,
        'overdue': overdue,
        'due_soon': due_soon,
        'user': user,
    })


@login_required
def application_create_view(request, client_id):
    """Create a new application for a client."""
    user = get_current_user(request)
    client_service = ClientService()
    app_service = ApplicationService()

    client = client_service.get_client(client_id)
    if not client:
        messages.error(request, 'Cliente no encontrado')
        return redirect('client_list')

    if request.method == 'POST':
        form = ApplicationForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            app, error = app_service.create_application(
                client_id=client_id,
                application_type=ApplicationType(data['application_type']),
                created_by_id=user['id'],
                country_of_destination=data['country_of_destination'],
                visa_category=data.get('visa_category', ''),
                due_date=data.get('due_date'),
                notes=data.get('notes', ''),
            )
            if app:
                messages.success(request, 'Solicitud creada exitosamente')
                return redirect('application_detail', app_id=app.id)
            else:
                messages.error(request, error)
    else:
        form = ApplicationForm()

    return render(request, 'crm/applications/form.html', {
        'form': form,
        'client': client,
        'title': 'Nueva Solicitud',
        'user': user,
    })


@login_required
def application_detail_view(request, app_id):
    """View application details."""
    user = get_current_user(request)
    app_service = ApplicationService()
    doc_service = DocumentService()
    task_service = TaskService()
    client_service = ClientService()

    application = app_service.get_application(app_id)
    if not application:
        messages.error(request, 'Solicitud no encontrada')
        return redirect('application_list')

    client = client_service.get_client(application.client_id)
    documents = doc_service.get_documents_for_application(app_id)
    tasks = task_service.get_tasks_for_application(app_id)
    missing_docs = doc_service.get_missing_documents_for_application(app_id)

    return render(request, 'crm/applications/detail.html', {
        'application': application,
        'client': client,
        'documents': documents,
        'tasks': tasks,
        'missing_docs': missing_docs,
        'user': user,
    })


# Task Views
@login_required
def task_list_view(request):
    """List tasks for current user."""
    user = get_current_user(request)
    service = TaskService()

    tasks = service.get_tasks_for_user(user['id'])
    overdue = service.get_overdue_tasks()
    today = service.get_tasks_due_today()
    high_priority = service.get_high_priority_tasks()

    return render(request, 'crm/tasks/list.html', {
        'tasks': tasks,
        'overdue': overdue,
        'today': today,
        'high_priority': high_priority,
        'user': user,
    })


@login_required
@require_http_methods(['POST'])
def task_complete_view(request, task_id):
    """Mark task as complete."""
    user = get_current_user(request)
    service = TaskService()

    success, error = service.complete_task(task_id, user['id'])
    if success:
        messages.success(request, 'Tarea completada')
    else:
        messages.error(request, error)

    return redirect(request.META.get('HTTP_REFERER', 'task_list'))


# Appointment Views
@login_required
def appointment_list_view(request):
    """List appointments."""
    user = get_current_user(request)
    service = AppointmentService()

    today = service.get_today_appointments()
    upcoming = service.get_upcoming_appointments(days=7)
    stats = service.get_appointment_statistics()

    return render(request, 'crm/appointments/list.html', {
        'today': today,
        'upcoming': upcoming,
        'stats': stats,
        'user': user,
    })


@login_required
def appointment_create_view(request, client_id):
    """Create a new appointment."""
    user = get_current_user(request)
    client_service = ClientService()
    apt_service = AppointmentService()

    client = client_service.get_client(client_id)
    if not client:
        messages.error(request, 'Cliente no encontrado')
        return redirect('client_list')

    if request.method == 'POST':
        form = AppointmentForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            start_datetime = datetime.combine(data['start_date'], data['start_time'])
            end_datetime = datetime.combine(data['start_date'], data['end_time'])

            apt, error = apt_service.schedule_appointment(
                title=data['title'],
                start_time=start_datetime,
                end_time=end_datetime,
                organizer_id=user['id'],
                attendee_id=client_id,
                location=data.get('location', ''),
                description=data.get('description', ''),
            )
            if apt:
                messages.success(request, 'Cita agendada exitosamente')
                return redirect('client_detail', client_id=client_id)
            else:
                messages.error(request, error)
    else:
        form = AppointmentForm()

    return render(request, 'crm/appointments/form.html', {
        'form': form,
        'client': client,
        'title': 'Nueva Cita',
        'user': user,
    })


# Document Views
@login_required
def document_upload_view(request, client_id, app_id=None):
    """Upload a document."""
    user = get_current_user(request)
    client_service = ClientService()
    doc_service = DocumentService()

    client = client_service.get_client(client_id)
    if not client:
        messages.error(request, 'Cliente no encontrado')
        return redirect('client_list')

    if request.method == 'POST':
        form = DocumentForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            doc, error = doc_service.upload_document(
                client_id=client_id,
                uploaded_by_id=user['id'],
                file_name=data['file_name'],
                file_url=data['file_url'],
                document_type=DocumentType(data['document_type']),
                application_id=app_id,
                expiration_date=data.get('expiration_date'),
                notes=data.get('notes', ''),
            )
            if doc:
                messages.success(request, 'Documento subido exitosamente')
                if app_id:
                    return redirect('application_detail', app_id=app_id)
                return redirect('client_detail', client_id=client_id)
            else:
                messages.error(request, error)
    else:
        form = DocumentForm()

    return render(request, 'crm/documents/form.html', {
        'form': form,
        'client': client,
        'app_id': app_id,
        'title': 'Subir Documento',
        'user': user,
    })


# API Endpoints for AJAX
@login_required
def api_dashboard_stats(request):
    """API endpoint for dashboard statistics."""
    app_service = ApplicationService()
    task_service = TaskService()
    doc_service = DocumentService()
    apt_service = AppointmentService()

    user = get_current_user(request)

    return JsonResponse({
        'applications': app_service.get_application_statistics(),
        'tasks': task_service.get_task_statistics(user['id']),
        'documents': doc_service.get_document_statistics(),
        'appointments': apt_service.get_appointment_statistics(),
    })


@login_required
def api_expiring_documents(request):
    """API endpoint for expiring documents."""
    service = DocumentService()
    days = int(request.GET.get('days', 30))

    docs = service.get_expiring_documents(days=days)
    return JsonResponse({
        'documents': [d.to_dict() for d in docs]
    })


# New Document Upload with Drag & Drop and PDF Extraction
@login_required
def document_upload_new_view(request, client_id, app_id=None):
    """New document upload view with drag & drop interface."""
    user = get_current_user(request)
    client_service = ClientService()

    client = client_service.get_client(client_id)
    if not client:
        messages.error(request, 'Cliente no encontrado')
        return redirect('client_list')

    return render(request, 'crm/documents/upload.html', {
        'client': client,
        'app_id': app_id,
        'title': 'Cargar Documentos',
        'user': user,
    })


@login_required
@require_http_methods(['POST'])
def api_document_extract(request):
    """API endpoint to extract data from uploaded PDF."""
    if not PDF_EXTRACTION_AVAILABLE:
        return JsonResponse({
            'status': 'error',
            'errors': ['Servicio de extraccion no disponible. Instale PyMuPDF.']
        }, status=500)

    if 'file' not in request.FILES:
        return JsonResponse({
            'status': 'error',
            'errors': ['No se recibio ningun archivo']
        }, status=400)

    uploaded_file = request.FILES['file']

    # Validate file type
    if not uploaded_file.name.lower().endswith('.pdf'):
        return JsonResponse({
            'status': 'error',
            'errors': ['Solo se permiten archivos PDF']
        }, status=400)

    # Validate file size (5MB max)
    if uploaded_file.size > 5 * 1024 * 1024:
        return JsonResponse({
            'status': 'error',
            'errors': ['El archivo excede el limite de 5MB']
        }, status=400)

    try:
        # Read file content
        pdf_data = uploaded_file.read()

        # Extract data from PDF
        extraction_service = PDFExtractionService()
        result = extraction_service.extract_from_bytes(pdf_data)

        # Prepare response
        response_data = {
            'status': result.status.value,
            'document_type': result.document_type,
            'extracted_data': result.extracted_data,
            'confidence_score': result.confidence_score,
            'page_count': result.page_count,
            'file_hash': result.file_hash,
            'warnings': result.warnings,
            'errors': result.errors,
        }

        # Check for duplicate
        doc_service = DocumentService()
        client_id = request.POST.get('client_id')
        if client_id:
            existing_docs = doc_service.get_documents_for_client(client_id)
            existing_hashes = [getattr(d, 'file_hash', '') for d in existing_docs if hasattr(d, 'file_hash')]
            if extraction_service.check_duplicate(result.file_hash, existing_hashes):
                response_data['warnings'].append('Este documento parece ser un duplicado.')

        return JsonResponse(response_data)

    except Exception as e:
        return JsonResponse({
            'status': 'error',
            'errors': [f'Error al procesar el archivo: {str(e)}']
        }, status=500)


@login_required
@require_http_methods(['POST'])
def api_document_save(request):
    """API endpoint to save extracted documents with auto client creation."""
    user = get_current_user(request)
    doc_service = DocumentService()
    client_service = ClientService()

    saved_docs = []
    errors = []

    # Process each file
    for key in request.POST:
        if key.startswith('data['):
            index = key.replace('data[', '').replace(']', '')
            file_key = f'files[{index}]'

            try:
                data = json.loads(request.POST[key])
                uploaded_file = request.FILES.get(file_key)

                if not uploaded_file:
                    continue

                extracted = data.get('extracted_data', {})

                # ---- AUTO-CREATE CLIENT from extracted data ----
                full_name = extracted.get('full_name', '').strip()
                if not full_name:
                    full_name = extracted.get('applicant_name', '').strip()

                if not full_name:
                    errors.append(f"{uploaded_file.name}: No se pudo extraer nombre del solicitante")
                    continue

                # Parse name into first/last
                name_parts = full_name.split()
                if len(name_parts) >= 4:
                    first_name = ' '.join(name_parts[:2])
                    last_name = ' '.join(name_parts[2:])
                elif len(name_parts) >= 2:
                    first_name = name_parts[0]
                    last_name = ' '.join(name_parts[1:])
                else:
                    first_name = full_name
                    last_name = ''

                # Parse date of birth
                dob = None
                dob_str = extracted.get('date_of_birth', '')
                if dob_str:
                    try:
                        dob = datetime.strptime(dob_str, '%Y-%m-%d').date()
                    except ValueError:
                        pass

                # Check if client exists by email
                email = extracted.get('email', '').strip().lower()
                client = None
                if email:
                    client = client_service.find_by_email(email)

                if not client:
                    # Create new client - use default DOB if not extracted
                    client_dob = dob or date(2000, 1, 1)
                    client_email = email or f"auto_{uuid.uuid4().hex[:8]}@pendiente.com"

                    client, client_error = client_service.create_client(
                        first_name=first_name.title(),
                        last_name=last_name.title(),
                        email=client_email,
                        date_of_birth=client_dob,
                        phone_number=extracted.get('phone', ''),
                        nationality=extracted.get('nationality', '').title(),
                        address=extracted.get('address', ''),
                        created_by_id=user['id'],
                    )
                    if not client:
                        # If duplicate detected, try to find existing client
                        existing = client_service.find_by_email(client_email)
                        if existing:
                            client = existing
                            print(f"[AutoCreate] Usando cliente existente: {client_email}")
                        else:
                            errors.append(f"{uploaded_file.name}: Error creando cliente - {client_error}")
                            continue
                    else:
                        print(f"[AutoCreate] Cliente creado: {client.full_name} ({client.id})")

                client_id = client.id if hasattr(client, 'id') else client.get('id', '')

                # ---- SAVE DOCUMENT to Firestore ----
                doc_type_str = data.get('document_type', 'other')
                try:
                    doc_type = DocumentType(doc_type_str)
                except ValueError:
                    doc_type = DocumentType.OTHER

                # Parse expiration from passport data
                expiration_date = None
                exp_str = extracted.get('passport_expiration_date', '') or extracted.get('expiration_date', '')
                if exp_str:
                    try:
                        expiration_date = datetime.strptime(exp_str, '%Y-%m-%d').date()
                    except ValueError:
                        pass

                # Upload PDF to Firebase Storage
                pdf_data = uploaded_file.read()
                file_url = ''
                try:
                    file_url = doc_service.upload_file_to_storage(
                        file_data=pdf_data,
                        file_name=uploaded_file.name,
                        client_id=client_id,
                        content_type='application/pdf'
                    )
                except Exception as storage_error:
                    # If Storage fails, save with placeholder URL
                    print(f"[Storage] Error: {storage_error}. Guardando sin archivo.")
                    file_url = f"pending://{uploaded_file.name}"

                # Create document record (skip expiration validation for visa forms)
                doc_id = str(uuid.uuid4())
                doc_data = {
                    'id': doc_id,
                    'clientId': client_id,
                    'uploadedById': user['id'],
                    'fileName': uploaded_file.name,
                    'fileUrl': file_url,
                    'documentType': doc_type.value,
                    'status': 'pending',
                    'version': 1,
                    'uploadedAt': datetime.now().isoformat(),
                    'notes': json.dumps(extracted, ensure_ascii=False),
                    'extractedData': extracted,
                }
                if expiration_date:
                    doc_data['expirationDate'] = expiration_date.isoformat()

                doc_service.db.collection('documents').document(doc_id).set(doc_data)

                saved_docs.append({
                    'doc_id': doc_id,
                    'client_id': client_id,
                    'client_name': full_name.title(),
                    'file_name': uploaded_file.name,
                    'document_type': doc_type.value,
                })

                print(f"[Save] Documento guardado: {uploaded_file.name} -> Cliente: {full_name}")

            except Exception as e:
                import traceback
                traceback.print_exc()
                errors.append(f"Error procesando: {str(e)}")

    if saved_docs:
        return JsonResponse({
            'success': True,
            'saved_count': len(saved_docs),
            'saved_docs': saved_docs,
            'errors': errors,
            'redirect': '/dashboard/uploader/'
        })
    else:
        return JsonResponse({
            'success': False,
            'error': 'No se pudo guardar ningun documento',
            'errors': errors
        }, status=400)


# Role-based Dashboard Views
@login_required
def uploader_dashboard_view(request):
    """Dashboard for document uploaders (Role 1)."""
    user = get_current_user(request)
    doc_service = DocumentService()

    # Get today's upload stats
    stats = doc_service.get_document_statistics()

    return render(request, 'crm/dashboards/uploader.html', {
        'user': user,
        'stats': stats,
        'title': 'Panel de Carga',
    })


@login_required
def reviewer_dashboard_view(request):
    """Dashboard for document reviewers (Role 2)."""
    user = get_current_user(request)
    doc_service = DocumentService()

    # Get documents pending review
    all_docs = doc_service.db.collection('documents').where(
        'status', '==', 'pending'
    ).get()

    pending_docs = []
    for doc in all_docs:
        from crm.models import Document
        pending_docs.append(Document.from_dict(doc.to_dict()))

    # Sort by date, newest first
    pending_docs.sort(key=lambda d: d.uploaded_at, reverse=True)

    return render(request, 'crm/dashboards/reviewer.html', {
        'user': user,
        'pending_docs': pending_docs[:20],
        'pending_count': len(pending_docs),
        'title': 'Panel de Revision',
    })


@login_required
def scheduler_dashboard_view(request):
    """Dashboard for appointment schedulers (Role 3)."""
    user = get_current_user(request)
    apt_service = AppointmentService()
    client_service = ClientService()

    # Get today's and upcoming appointments
    today = apt_service.get_today_appointments()
    upcoming = apt_service.get_upcoming_appointments(days=7)
    stats = apt_service.get_appointment_statistics()

    # Get clients ready for appointment (all docs approved)
    # For now, get all clients - in production filter by doc status
    all_clients = client_service.search_clients()

    return render(request, 'crm/dashboards/scheduler.html', {
        'user': user,
        'today_appointments': today,
        'upcoming_appointments': upcoming,
        'stats': stats,
        'ready_clients': all_clients[:10],
        'title': 'Panel de Agenda',
    })


@login_required
@require_http_methods(['POST'])
def api_document_approve(request, doc_id):
    """API endpoint to approve a document."""
    user = get_current_user(request)
    doc_service = DocumentService()

    success, error = doc_service.verify_document(doc_id, user['id'])

    if success:
        return JsonResponse({'success': True})
    else:
        return JsonResponse({'success': False, 'error': error}, status=400)


@login_required
@require_http_methods(['POST'])
def api_document_reject(request, doc_id):
    """API endpoint to reject a document."""
    user = get_current_user(request)
    doc_service = DocumentService()

    data = json.loads(request.body) if request.body else {}
    reason = data.get('reason', 'Sin especificar')

    success, error = doc_service.reject_document(doc_id, user['id'], reason)

    if success:
        return JsonResponse({'success': True})
    else:
        return JsonResponse({'success': False, 'error': error}, status=400)
