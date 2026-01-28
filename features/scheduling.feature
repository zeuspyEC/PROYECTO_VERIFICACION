# language: es

Característica: Gestión de Citas
  Como agente de inmigración
  Quiero gestionar citas con los clientes
  Para organizar el tiempo eficientemente y evitar conflictos

  Antecedentes:
    Dado que existe un usuario agente "sofia.torres@agencia.com" en el sistema
    Y que existe un cliente "Miguel Ángel Castro" en el sistema

  @citas @conflictos
  Escenario: Detectar conflicto de horario con el mismo organizador
    Dado que el agente tiene una cita programada:
      | titulo              | fecha      | hora_inicio | hora_fin |
      | Revisión documentos | 2025-02-15 | 10:00       | 11:00    |
    Cuando intento agendar otra cita para el mismo agente:
      | titulo          | fecha      | hora_inicio | hora_fin |
      | Nueva consulta  | 2025-02-15 | 10:30       | 11:30    |
    Entonces el sistema debe rechazar la cita
    Y debe mostrar información del conflicto

  @citas @conflictos
  Escenario: Detectar conflicto de horario con el mismo cliente
    Dado que el cliente "Miguel Ángel Castro" tiene una cita programada:
      | titulo              | fecha      | hora_inicio | hora_fin |
      | Entrega documentos  | 2025-02-15 | 14:00       | 15:00    |
    Cuando intento agendar otra cita para el mismo cliente:
      | titulo          | fecha      | hora_inicio | hora_fin |
      | Firma contrato  | 2025-02-15 | 14:30       | 15:30    |
    Entonces el sistema debe rechazar la cita
    Y debe mostrar información del conflicto

  @citas @validacion
  Escenario: No permitir agendar citas en el pasado
    Cuando intento agendar una cita para una fecha pasada
    Entonces el sistema debe rechazar la cita
    Y debe mostrar el mensaje "No se puede agendar una cita en el pasado"

  @citas @validacion
  Escenario: Validar duración mínima de cita
    Cuando intento agendar una cita de 10 minutos de duración
    Entonces el sistema debe rechazar la cita
    Y debe mostrar el mensaje "La duración mínima de una cita es 15 minutos"

  @citas @validacion
  Escenario: Validar duración máxima de cita
    Cuando intento agendar una cita de 5 horas de duración
    Entonces el sistema debe rechazar la cita
    Y debe mostrar el mensaje "La duración máxima de una cita es 4 horas"

  @citas @disponibilidad
  Escenario: Obtener horarios disponibles
    Dado que el agente tiene las siguientes citas para mañana:
      | hora_inicio | hora_fin |
      | 09:00       | 10:00    |
      | 11:00       | 12:00    |
      | 15:00       | 16:00    |
    Cuando consulto los horarios disponibles para mañana
    Entonces debo obtener los siguientes slots libres:
      | hora_inicio | hora_fin |
      | 10:00       | 11:00    |
      | 12:00       | 15:00    |
      | 16:00       | 18:00    |

  @citas @reprogramacion
  Escenario: Reprogramar cita sin conflictos
    Dado que existe una cita "Consulta inicial" para el "2025-02-15" a las "10:00"
    Y no hay conflictos en el nuevo horario
    Cuando reprogramo la cita para el "2025-02-16" a las "11:00"
    Entonces la cita debe actualizarse con el nuevo horario
    Y el estado debe mantenerse

  @citas @reprogramacion
  Escenario: No permitir reprogramar a horario con conflicto
    Dado que existe una cita "Consulta inicial" para el "2025-02-15" a las "10:00"
    Y el agente tiene otra cita el "2025-02-16" de "10:00" a "12:00"
    Cuando intento reprogramar la cita para el "2025-02-16" a las "11:00"
    Entonces el sistema debe rechazar la reprogramación
    Y debe indicar el conflicto existente

  @citas @estados
  Escenario: Marcar cliente como no presentado
    Dado que existe una cita pasada que no fue completada
    Cuando marco la cita como "no presentado"
    Entonces el estado de la cita debe cambiar a "no_presentado"

  @citas @estados
  Escenario: No permitir marcar como no presentado una cita futura
    Dado que existe una cita programada para mañana
    Cuando intento marcar la cita como "no presentado"
    Entonces el sistema debe rechazar la acción
    Y debe mostrar el mensaje "No se puede marcar como no presentado una cita futura"

  @citas @reportes
  Escenario: Calcular tasa de no presentados
    Dado que existen las siguientes citas completadas:
      | estado      | cantidad |
      | completado  | 8        |
      | no_presentado| 2        |
    Cuando solicito las estadísticas de citas
    Entonces la tasa de no presentados debe ser 20%
