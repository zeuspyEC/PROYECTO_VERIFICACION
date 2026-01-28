# language: es

Característica: Flujo de Solicitudes
  Como agente de inmigración
  Quiero gestionar el flujo de trabajo de las solicitudes
  Para asegurar que cada solicitud siga el proceso correcto

  Antecedentes:
    Dado que existe un usuario agente "pedro.gomez@agencia.com" en el sistema
    Y que existe un cliente "Carmen Ruiz" en el sistema

  @solicitudes @creacion
  Escenario: Crear solicitud con tareas automáticas de documentos
    Cuando creo una solicitud de visa de trabajo para el cliente "Carmen Ruiz"
    Entonces se deben crear automáticamente tareas para cada documento requerido:
      | tarea                             |
      | Recopilar: Pasaporte              |
      | Recopilar: Carta Empleo           |
      | Recopilar: Estado Bancario        |
      | Recopilar: Foto                   |
      | Recopilar: Formulario Solicitud   |
      | Recopilar: Cv                     |
    Y las tareas deben estar asignadas al agente que creó la solicitud

  @solicitudes @transiciones
  Escenario: Validar transiciones de estado permitidas
    Dado que existe una solicitud en estado "borrador"
    Entonces las transiciones válidas deben ser:
      | estado_destino |
      | pendiente      |
      | cancelado      |
    Y no debe permitir transición directa a "aprobado"

  @solicitudes @transiciones
  Escenario: No permitir enviar solicitud sin documentos completos
    Dado que el cliente "Carmen Ruiz" tiene una solicitud de visa de trabajo en borrador
    Y faltan documentos por subir
    Cuando intento enviar la solicitud a revisión
    Entonces el sistema debe rechazar el envío
    Y debe mostrar la lista de documentos faltantes

  @solicitudes @transiciones
  Escenario: Registrar historial de cambios de estado
    Dado que el cliente "Carmen Ruiz" tiene una solicitud en estado "pendiente"
    Cuando cambio el estado a "en_revision" con nota "Documentos completos, iniciando revisión"
    Entonces el historial de la solicitud debe contener:
      | de        | a          | nota                                    |
      | pendiente | en_revision| Documentos completos, iniciando revisión |
    Y debe registrar la fecha y el usuario que realizó el cambio

  @solicitudes @tareas
  Escenario: Crear tarea de seguimiento al solicitar documentos adicionales
    Dado que el cliente "Carmen Ruiz" tiene una solicitud en revisión
    Cuando cambio el estado a "documentos_adicionales_requeridos"
    Entonces se debe crear una tarea "Solicitar documentos adicionales al cliente"
    Y la tarea debe tener prioridad alta
    Y debe vencer en 3 días

  @solicitudes @tareas
  Escenario: Crear tarea de notificación al aprobar solicitud
    Dado que el cliente "Carmen Ruiz" tiene una solicitud en revisión
    Cuando apruebo la solicitud
    Entonces se debe crear una tarea "Notificar aprobación al cliente"
    Y la tarea debe vencer hoy
    Y debe tener prioridad alta

  @solicitudes @vencimiento
  Escenario: Identificar solicitudes vencidas
    Dado que existen las siguientes solicitudes:
      | cliente       | fecha_limite | estado     |
      | Carmen Ruiz   | hace 5 días  | pendiente  |
      | Juan López    | en 10 días   | en_revision|
      | Ana García    | hace 2 días  | borrador   |
    Cuando consulto las solicitudes vencidas
    Entonces debo obtener 2 solicitudes vencidas
    Y deben ser las de "Carmen Ruiz" y "Ana García"

  @solicitudes @reportes
  Escenario: Obtener estadísticas de solicitudes
    Dado que existen solicitudes en diferentes estados y tipos
    Cuando solicito las estadísticas de solicitudes
    Entonces debo obtener:
      | metrica              | valor |
      | total                | > 0   |
      | por_estado           | dict  |
      | por_tipo             | dict  |
      | vencidas             | >= 0  |
      | vencen_esta_semana   | >= 0  |
