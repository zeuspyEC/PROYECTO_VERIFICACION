"""Django forms for Immigration CRM."""
from django import forms
from datetime import date

from crm.models import ApplicationType, DocumentType, TaskPriority


class ClientForm(forms.Form):
    """Form for creating/editing clients."""
    first_name = forms.CharField(
        max_length=100,
        label='Nombre',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nombre'})
    )
    middle_name = forms.CharField(
        max_length=100,
        required=False,
        label='Segundo Nombre',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Segundo nombre (opcional)'})
    )
    last_name = forms.CharField(
        max_length=100,
        label='Apellido',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Apellido'})
    )
    email = forms.EmailField(
        label='Email',
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'correo@ejemplo.com'})
    )
    date_of_birth = forms.DateField(
        label='Fecha de Nacimiento',
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
    )
    phone_number = forms.CharField(
        max_length=20,
        required=False,
        label='Teléfono',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+593 99 123 4567'})
    )
    address = forms.CharField(
        required=False,
        label='Dirección',
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Dirección completa'})
    )
    nationality = forms.CharField(
        max_length=50,
        required=False,
        label='Nacionalidad',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ecuador'})
    )

    def clean_date_of_birth(self):
        dob = self.cleaned_data.get('date_of_birth')
        if dob and dob > date.today():
            raise forms.ValidationError('La fecha de nacimiento no puede ser futura')
        return dob


class ApplicationForm(forms.Form):
    """Form for creating/editing applications."""
    APPLICATION_TYPE_CHOICES = [
        (t.value, t.value.replace('_', ' ').title()) for t in ApplicationType
    ]

    application_type = forms.ChoiceField(
        choices=APPLICATION_TYPE_CHOICES,
        label='Tipo de Solicitud',
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    country_of_destination = forms.CharField(
        max_length=100,
        label='País de Destino',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Estados Unidos'})
    )
    visa_category = forms.CharField(
        max_length=50,
        required=False,
        label='Categoría de Visa',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'H1-B, L1, etc.'})
    )
    due_date = forms.DateField(
        required=False,
        label='Fecha Límite',
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
    )
    notes = forms.CharField(
        required=False,
        label='Notas',
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Notas adicionales...'})
    )

    def clean_due_date(self):
        due = self.cleaned_data.get('due_date')
        if due and due < date.today():
            raise forms.ValidationError('La fecha límite no puede ser en el pasado')
        return due


class DocumentForm(forms.Form):
    """Form for uploading documents."""
    DOCUMENT_TYPE_CHOICES = [
        (t.value, t.value.replace('_', ' ').title()) for t in DocumentType
    ]

    document_type = forms.ChoiceField(
        choices=DOCUMENT_TYPE_CHOICES,
        label='Tipo de Documento',
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    file_name = forms.CharField(
        max_length=255,
        label='Nombre del Archivo',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'documento.pdf'})
    )
    file_url = forms.URLField(
        label='URL del Archivo',
        widget=forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://...'})
    )
    expiration_date = forms.DateField(
        required=False,
        label='Fecha de Vencimiento',
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
    )
    notes = forms.CharField(
        required=False,
        label='Notas',
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 2})
    )


class TaskForm(forms.Form):
    """Form for creating/editing tasks."""
    PRIORITY_CHOICES = [
        (p.value, p.value.title()) for p in TaskPriority
    ]

    title = forms.CharField(
        max_length=200,
        label='Título',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Título de la tarea'})
    )
    description = forms.CharField(
        required=False,
        label='Descripción',
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3})
    )
    due_date = forms.DateField(
        label='Fecha de Vencimiento',
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
    )
    priority = forms.ChoiceField(
        choices=PRIORITY_CHOICES,
        label='Prioridad',
        initial='medium',
        widget=forms.Select(attrs={'class': 'form-select'})
    )


class AppointmentForm(forms.Form):
    """Form for scheduling appointments."""
    title = forms.CharField(
        max_length=200,
        label='Título',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Consulta inicial'})
    )
    start_date = forms.DateField(
        label='Fecha',
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
    )
    start_time = forms.TimeField(
        label='Hora de Inicio',
        widget=forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'})
    )
    end_time = forms.TimeField(
        label='Hora de Fin',
        widget=forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'})
    )
    location = forms.CharField(
        max_length=200,
        required=False,
        label='Ubicación',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Oficina principal'})
    )
    description = forms.CharField(
        required=False,
        label='Descripción',
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 2})
    )

    def clean(self):
        cleaned = super().clean()
        start = cleaned.get('start_time')
        end = cleaned.get('end_time')

        if start and end and end <= start:
            raise forms.ValidationError('La hora de fin debe ser posterior a la de inicio')

        return cleaned


class LoginForm(forms.Form):
    """Form for user login."""
    email = forms.EmailField(
        label='Email',
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'correo@ejemplo.com',
            'autofocus': True
        })
    )
    password = forms.CharField(
        label='Contraseña',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': '••••••••'
        })
    )


class RegisterForm(forms.Form):
    """Form for user registration."""
    first_name = forms.CharField(
        max_length=100,
        label='Nombre',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nombre'})
    )
    last_name = forms.CharField(
        max_length=100,
        label='Apellido',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Apellido'})
    )
    email = forms.EmailField(
        label='Email',
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'correo@ejemplo.com'})
    )
    password = forms.CharField(
        min_length=8,
        label='Contraseña',
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': '••••••••'})
    )
    password_confirm = forms.CharField(
        min_length=8,
        label='Confirmar Contraseña',
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': '••••••••'})
    )

    def clean(self):
        cleaned = super().clean()
        password = cleaned.get('password')
        confirm = cleaned.get('password_confirm')

        if password and confirm and password != confirm:
            raise forms.ValidationError('Las contraseñas no coinciden')

        return cleaned
