# Plan para vender el piloto Aylin

## Oferta inicial

Vende primero un **piloto asistido de 30 días** a profesionales independientes o microempresas hispanohablantes con una tarea concreta de redacción, resumen o planificación. Incluye configuración del proveedor, una cuenta, hasta 100 mensajes exitosos por mes, capacitación breve y un canal de soporte acordado. La facturación y el pago se gestionan manualmente fuera de Aylin.

Esta oferta es una hipótesis para validar, no un precio demostrado. Antes de proponer una tarifa, entrevista a 10 posibles clientes y calcula instalación, horas de soporte, impuestos, alojamiento y gasto de IA. Evita prometer ahorro, precisión o protección de datos sin medirlos.

## Flujo de cliente y cobro manual

1. Contacta directamente a un segmento pequeño y presenta una demo con datos inventados.
2. Explica límites, proveedor de IA, cuota, duración, precio total, impuestos, renovación y cancelación por escrito antes del pago.
3. Recibe y confirma el pago por un canal externo adecuado al país; nunca solicites datos de tarjeta por chat o correo.
4. Crea la cuenta en el servidor con `python3 manage_accounts.py create correo@cliente.com`.
5. Entrega la contraseña inicial por un canal separado. El usuario puede cambiarla desde la interfaz y el operador puede reemplazarla desde la terminal; no hay recuperación automática por correo.
6. Activa solo tras confirmar pago e identidad: `python3 manage_accounts.py activate correo@cliente.com --days 30 --reference factura-...`.
7. Revisa uso y satisfacción al final del piloto; suspende o extiende la cuenta según el acuerdo.

No habilites registro público en Internet de forma predeterminada. Si excepcionalmente lo habilitas, las cuentas se crean pendientes pero no hay verificación de correo: el operador debe comprobar el contacto y el pago antes de activarlas.

## Qué está implementado en la copia piloto

- Cuentas individuales aisladas mediante identificadores y referencias de clave foránea.
- Contraseñas derivadas con PBKDF2, sesiones revocables al cerrar, cookies `HttpOnly`/`SameSite` y protección CSRF.
- Suscripciones pendientes, activas, vencidas o suspendidas, operadas desde la consola del servidor.
- Cuota mensual de 100 mensajes por cuenta, ajustable por configuración; consumo transaccional y sin cargo por errores del proveedor.
- Historial de conversación solo en el navegador; contador de uso y estado de acceso persistidos en SQLite.
- Borrado de cuenta desde CLI y desactivación manual.

Cada cuenta es de una persona/cliente y tiene una cuota propia; no hay equipos con varios miembros, roles de cliente ni espacios de trabajo compartidos.

## Cómo encontrar primeros clientes

- Elige un caso estrecho (por ejemplo, primeros borradores de propuestas comerciales en español).
- Pide entrevistas a redes de profesionales, cámaras locales y microempresas; solicita consentimiento para cualquier testimonio.
- Muestra el flujo real, las advertencias y una comparación con la herramienta que usan hoy.
- Mide tareas completadas, recurrencia, satisfacción, costo del proveedor por tarea, soporte requerido y fallos.
- Continúa solo si clientes concretos usan la herramienta repetidamente y aceptan pagar por ese resultado.

## Límites que impiden venderlo como SaaS autónomo

- No hay cobro, recibos ni conciliación automáticos: el operador administra pagos y periodos manualmente.
- No hay confirmación de correo, recuperación automática de contraseña por correo, invitaciones automatizadas ni panel administrativo web.
- No hay multiusuario por organización, panel administrativo web ni self-service de suscripción.
- El rate limit por IP vive en memoria de un proceso; para varias instancias se necesita un almacén compartido y controles adicionales.
- SQLite es para un piloto de una instancia. Antes de escalar hay que diseñar copias, restauración, migraciones y operación.
- No hay auditoría independiente, revisión legal, pruebas de carga ni acuerdo de nivel de servicio.
- Los filtros de datos sensibles son heurísticos y no garantizan detección completa.

Por eso, empieza como servicio de instalación/piloto administrado, no como una suscripción autoservicio o una promesa de cumplimiento normativo. Completa la identidad legal, privacidad, términos, soporte, obligaciones fiscales y protección al consumidor para cada jurisdicción antes de cobrar.

## Después del piloto

Prioriza verificación de correo y restablecimiento seguro de contraseña; panel de soporte con permisos y auditoría; migración, backup/restore y métricas operativas; pagos recurrentes por un proveedor elegido para el país; webhooks idempotentes y conciliación; cuotas por plan con control de costo/tokens; y pruebas independientes de aislamiento, seguridad y carga. La integración de pagos debe ocurrir solo después de definir entidad vendedora, moneda, impuestos, cancelación, devoluciones y soporte.

No se incluyen precios de competidores ni comisiones de plataformas: cambian por país y fecha y deben comprobarse en las páginas oficiales vigentes antes de fijar precio.
