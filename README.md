# Tests del Sistema CRM de Visas

## Resumen Ejecutivo

Este directorio contiene los tests automatizados que validan el correcto funcionamiento
del sistema de gestion de visas. Los tests estan diseados para **aportar valor real al negocio**,
validando los flujos criticos que afectan directamente la operacion.

## Como Ejecutar los Tests

```bash
# Ejecutar todos los tests
pytest tests/ -v

# Ejecutar solo tests unitarios
pytest tests/unit/ -v

# Ejecutar solo tests de integracion
pytest tests/integration/ -v

# Ejecutar tests de un servicio especifico
pytest tests/unit/test_pdf_extraction_service.py -v

# Ejecutar con reporte de cobertura
pytest tests/ -v --cov=crm --cov-report=html
```

## Estructura de Tests

```
tests/
├── conftest.py                          # Configuracion y fixtures globales
├── unit/                                # Tests unitarios por servicio
│   ├── test_client_service.py          # Gestion de clientes
│   ├── test_document_service.py        # Gestion de documentos
│   ├── test_application_service.py     # Flujo de solicitudes
│   ├── test_appointment_service.py     # Agendamiento de citas
│   ├── test_task_service.py            # Gestion de tareas
│   └── test_pdf_extraction_service.py  # Extraccion automatica de PDF
└── integration/                         # Tests de flujos completos
    └── test_document_workflow.py       # Flujo subida -> extraccion -> cliente
```

---

## Tests de Valor de Negocio

### 1. Extraccion Automatica de PDF (`test_pdf_extraction_service.py`)

**Por que es importante:**
Este es el componente central que permite procesar documentos sin intervencion manual.
Detecta el tipo de documento y extrae campos relevantes automaticamente.

| Test | Valor de Negocio |
|------|------------------|
| `test_detect_visa_form_type` | Clasificar documentos correctamente para enrutarlos al proceso adecuado |
| `test_detect_passport_type` | Identificar pasaportes para extraer datos de identidad y vencimiento |
| `test_detect_bank_statement_type` | Detectar estados de cuenta para verificar solvencia economica |
| `test_extract_visa_form_fields` | Extraer nombre, visa y destino para crear cliente automaticamente |
| `test_extract_passport_identity_fields` | Obtener numero y vencimiento para validar documentos |
| `test_duplicate_detection_via_hash` | Evitar procesar el mismo documento multiples veces |
| `test_validate_passport_expiration` | Alertar sobre pasaportes vencidos que invalidan solicitudes |

### 2. Flujo de Documentos (`test_document_workflow.py`)

**Por que es importante:**
Valida el flujo completo desde que se sube un documento hasta que se crea el cliente
y se vincula el documento.

| Test | Valor de Negocio |
|------|------------------|
| `test_auto_client_creation_from_visa_form` | Crear clientes automaticamente desde formularios de visa |
| `test_prevent_duplicate_client_on_repeated_upload` | Evitar clientes duplicados cuando se re-sube un documento |
| `test_auto_generated_email_for_documents_without_email` | Manejar documentos sin email generando uno temporal |
| `test_document_links_to_client` | Mantener expedientes organizados por cliente |
| `test_passport_requires_future_expiration` | Rechazar documentos vencidos antes de procesarlos |
| `test_document_version_increments` | Mantener historial de versiones de documentos |
| `test_document_expiration_alerts` | Alertar sobre documentos proximos a vencer |

### 3. Gestion de Clientes (`test_client_service.py`)

| Test | Valor de Negocio |
|------|------------------|
| `test_create_client_success` | Registro correcto de nuevos clientes |
| `test_create_client_duplicate_email` | Prevenir emails duplicados para evitar confusiones |
| `test_create_client_potential_duplicate` | Detectar duplicados por nombre+fecha aunque email difiera |
| `test_client_age_calculation` | Calcular edad para verificar mayoria de edad |
| `test_client_is_adult` | Identificar menores que requieren representante legal |

### 4. Gestion de Documentos (`test_document_service.py`)

| Test | Valor de Negocio |
|------|------------------|
| `test_upload_document_success` | Subida correcta de documentos |
| `test_upload_passport_requires_expiration` | Pasaportes deben tener fecha de vencimiento |
| `test_reject_past_expiration_date` | No aceptar documentos ya vencidos |
| `test_document_versioning` | Control de versiones automatico |
| `test_document_expiration_alert_levels` | Sistema de alertas por vencimiento |
| `test_verify_document_success` | Flujo de verificacion de documentos |

### 5. Flujo de Solicitudes (`test_application_service.py`)

| Test | Valor de Negocio |
|------|------------------|
| `test_create_application_success` | Crear solicitudes de visa correctamente |
| `test_create_application_auto_creates_tasks` | Auto-generar tareas de documentos requeridos |
| `test_application_required_documents` | Definir documentos necesarios por tipo de visa |
| `test_valid_status_transitions_from_draft` | Flujo de estados correcto |
| `test_invalid_direct_transition_to_approved` | Prevenir saltos de estado invalidos |
| `test_application_overdue_detection` | Detectar solicitudes vencidas |

### 6. Sistema de Citas (`test_appointment_service.py`)

| Test | Valor de Negocio |
|------|------------------|
| `test_schedule_appointment_success` | Agendar citas correctamente |
| `test_reject_past_appointment` | No permitir citas en el pasado |
| `test_reject_minimum_duration` | Citas deben durar minimo 15 minutos |
| `test_reject_maximum_duration` | Citas no pueden exceder 4 horas |
| `test_detect_organizer_conflict` | Detectar conflictos de agenda |
| `test_confirm_appointment` | Flujo de confirmacion |
| `test_cancel_appointment` | Flujo de cancelacion |
| `test_reschedule_appointment` | Reprogramar citas |
| `test_get_available_slots` | Calcular horarios disponibles |

---

## Fixtures Disponibles

Los fixtures estan definidos en `conftest.py` y proporcionan datos de prueba reutilizables:

| Fixture | Descripcion |
|---------|-------------|
| `user_id` | ID de usuario de prueba (UUID) |
| `client_service` | Instancia de ClientService |
| `document_service` | Instancia de DocumentService |
| `application_service` | Instancia de ApplicationService |
| `appointment_service` | Instancia de AppointmentService |
| `task_service` | Instancia de TaskService |
| `pdf_extraction_service` | Instancia de PDFExtractionService |
| `sample_client_data` | Datos de cliente con valores unicos |
| `sample_visa_form_text` | Texto de ejemplo de formulario de visa |
| `sample_passport_text` | Texto de ejemplo de pasaporte |
| `sample_bank_statement_text` | Texto de ejemplo de estado de cuenta |

---

## Convenios de Codigo

### Nombrado de Tests

```python
def test_<accion>_<resultado_esperado>(self):
    """Descripcion clara del valor de negocio."""
```

Ejemplo:
```python
def test_create_client_duplicate_email(self):
    """Test duplicate email detection - Regla de negocio: no duplicar emails."""
```

### Estructura de Tests

1. **Arrange**: Preparar datos de prueba (usar fixtures)
2. **Act**: Ejecutar la accion a probar
3. **Assert**: Verificar resultados con mensajes descriptivos

```python
def test_example(self, client_service, user_id):
    # Arrange
    client_data = generate_test_data()

    # Act
    client, error = client_service.create_client(**client_data)

    # Assert
    assert client is not None, "Cliente debe crearse correctamente"
    assert error is None, f"No debe haber error: {error}"
```

### Generacion de Datos Unicos

Para evitar conflictos con datos existentes en Firestore:

```python
import uuid
import random
from datetime import date, timedelta

def generate_unique_dob():
    """Genera fecha de nacimiento unica."""
    start = date(1960, 1, 1)
    days = random.randint(0, 14600)
    return start + timedelta(days=days)

unique_id = uuid.uuid4().hex[:8]
email = f'test.{unique_id}@email.com'
```

---

## Notas Importantes

1. **Tests usan Firestore real**: Los tests se conectan a la base de datos de Firebase.
   Asegurate de que las credenciales esten configuradas correctamente.

2. **Datos de prueba unicos**: Cada test genera datos unicos para evitar conflictos
   con ejecuciones anteriores.

3. **Fixtures con cleanup**: Considera implementar limpieza de datos de prueba
   si la base de datos crece demasiado.

4. **Variables de entorno**: Los tests requieren `DJANGO_SETTINGS_MODULE=config.settings`
   (configurado automaticamente en conftest.py).
