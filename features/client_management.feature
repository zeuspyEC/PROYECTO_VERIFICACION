# language: es

Característica: Gestión de Clientes
  Como agente de inmigración
  Quiero gestionar la información de los clientes
  Para mantener un registro preciso y evitar duplicados

  Antecedentes:
    Dado que existe un usuario agente "carlos.mendez@agencia.com" en el sistema

  @clientes @duplicados
  Escenario: Detectar cliente duplicado por email
    Dado que existe un cliente "María García" con email "maria.garcia@email.com"
    Cuando intento registrar un nuevo cliente con email "maria.garcia@email.com"
    Entonces el sistema debe rechazar el registro
    Y debe mostrar el mensaje "Cliente con email maria.garcia@email.com ya existe en el sistema"

  @clientes @duplicados
  Escenario: Detectar posible duplicado por nombre y fecha de nacimiento
    Dado que existe un cliente "Juan Pérez" nacido el "1985-03-15" con email "juan.perez@email.com"
    Cuando intento registrar un cliente "Juan Pérez" nacido el "1985-03-15" con email "juanp85@gmail.com"
    Entonces el sistema debe alertar sobre posible duplicado
    Y debe mostrar información del cliente existente

  @clientes @registro
  Escenario: Registro exitoso de cliente con datos completos
    Cuando registro un nuevo cliente con los siguientes datos:
      | nombre      | Juan Carlos            |
      | apellido    | Rodríguez Mendoza      |
      | email       | jc.rodriguez@email.com |
      | nacimiento  | 1990-05-20             |
      | telefono    | +593 99 123 4567       |
      | nacionalidad| Ecuador                |
    Entonces el cliente debe ser creado exitosamente
    Y el cliente debe tener un identificador único

  @clientes @validacion
  Escenario: Validar edad mínima del cliente
    Cuando intento registrar un cliente menor de edad nacido el "2015-06-10"
    Entonces el sistema debe registrar que el cliente es menor de edad
    Y debe calcular correctamente la edad del cliente

  @clientes @busqueda
  Escenario: Buscar clientes por nacionalidad
    Dado que existen los siguientes clientes:
      | nombre        | nacionalidad |
      | Ana López     | Ecuador      |
      | Pedro Sánchez | Colombia     |
      | María Torres  | Ecuador      |
    Cuando busco clientes de nacionalidad "Ecuador"
    Entonces debo obtener 2 resultados
    Y los resultados deben incluir "Ana López" y "María Torres"

  @clientes @eliminacion
  Escenario: No permitir eliminar cliente con solicitudes activas
    Dado que existe un cliente "Roberto Díaz" con una solicitud de visa activa
    Cuando intento eliminar al cliente "Roberto Díaz"
    Entonces el sistema debe rechazar la eliminación
    Y debe mostrar el mensaje "No se puede eliminar cliente con solicitudes activas"
