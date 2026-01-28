# language: es

Característica: Procesamiento de Documentos
  Como agente de inmigración
  Quiero gestionar documentos de los clientes
  Para asegurar que toda la documentación esté completa y vigente

  Antecedentes:
    Dado que existe un usuario agente "ana.martinez@agencia.com" en el sistema
    Y que existe un cliente "Luis Fernández" en el sistema

  @documentos @vencimiento
  Escenario: Alertar sobre documentos próximos a vencer
    Dado que el cliente "Luis Fernández" tiene un pasaporte que vence en 10 días
    Cuando consulto los documentos próximos a vencer
    Entonces el pasaporte debe aparecer con alerta de nivel "crítico"

  @documentos @vencimiento
  Escenario: Clasificar alertas de vencimiento por niveles
    Dado que el cliente "Luis Fernández" tiene los siguientes documentos:
      | tipo              | dias_para_vencer |
      | pasaporte         | 5                |
      | estado_bancario   | 20               |
      | carta_empleo      | 45               |
    Cuando consulto las alertas de vencimiento
    Entonces debo ver las siguientes alertas:
      | documento       | nivel    |
      | pasaporte       | crítico  |
      | estado_bancario | aviso    |
      | carta_empleo    | ninguno  |

  @documentos @versionamiento
  Escenario: Incrementar versión al subir documento del mismo tipo
    Dado que el cliente "Luis Fernández" tiene un estado bancario versión 1
    Cuando subo un nuevo estado bancario para el cliente
    Entonces el nuevo documento debe tener versión 2
    Y ambas versiones deben mantenerse en el historial

  @documentos @validacion
  Escenario: Rechazar documento con fecha de vencimiento pasada
    Cuando intento subir un pasaporte con fecha de vencimiento "2023-01-15"
    Entonces el sistema debe rechazar el documento
    Y debe mostrar el mensaje "La fecha de vencimiento no puede ser en el pasado"

  @documentos @verificacion
  Escenario: No permitir verificar documento vencido
    Dado que el cliente "Luis Fernández" tiene un pasaporte vencido
    Cuando intento verificar el pasaporte
    Entonces el sistema debe rechazar la verificación
    Y debe mostrar el mensaje "No se puede verificar un documento vencido"

  @documentos @tareas
  Escenario: Crear tarea automática al rechazar documento
    Dado que el cliente "Luis Fernández" tiene una solicitud activa
    Y tiene un documento "carta_empleo" pendiente de verificación
    Cuando rechazo el documento con razón "Formato incorrecto, se requiere firma"
    Entonces se debe crear una tarea "Solicitar nuevo: Carta Empleo"
    Y la tarea debe tener prioridad alta
    Y la descripción debe incluir "Formato incorrecto, se requiere firma"

  @documentos @solicitud
  Escenario: Identificar documentos faltantes para una solicitud
    Dado que el cliente "Luis Fernández" tiene una solicitud de visa de trabajo
    Y ha subido únicamente los documentos:
      | tipo       |
      | pasaporte  |
      | foto       |
    Cuando verifico los documentos faltantes
    Entonces debo obtener la lista de documentos pendientes:
      | documento          |
      | Carta Empleo       |
      | Estado Bancario    |
      | Formulario Solicitud |
      | Cv                 |

  @documentos @expiracion
  Escenario: Marcar automáticamente documentos expirados
    Dado que existen documentos con fechas de vencimiento pasadas sin marcar
    Cuando ejecuto el proceso de actualización de estados
    Entonces todos los documentos vencidos deben tener estado "expirado"
