# Política de privacidad — piloto Aylin

Este texto describe el comportamiento técnico de la versión piloto. El operador debe completarlo con su identidad, datos de contacto, ubicación, proveedores, bases legales, plazos y derechos aplicables antes de admitir clientes. No sustituye una revisión legal.

## Datos de cuenta y acceso

Aylin guarda en una base SQLite local el correo de la cuenta, un derivado de contraseña con sal (no la contraseña), fecha de creación, estado de acceso, fecha de vencimiento, cuota mensual, sesiones con token almacenado como hash y eventos de activación/suspensión con una referencia manual opcional. La base está en `data/aylin.sqlite3` por defecto y se crea con permisos restringidos; protege también el servidor y las copias de seguridad.

SQLite no cifra automáticamente los datos en reposo. El operador debe habilitar cifrado de disco del sistema operativo, restringir el acceso al host y cifrar/proteger copias de seguridad.

No se guardan las conversaciones en SQLite. El historial permanece temporalmente en el navegador y se envía al proveedor configurado para generar la respuesta. Exportar crea un archivo local en el dispositivo del usuario.

## Proveedor de IA

El proveedor recibe el contenido de la solicitud, incluido el historial enviado para mantener contexto. Su tratamiento, retención y ubicación dependen de la configuración, contrato y política del proveedor. El operador debe identificarlo aquí antes de ofrecer el piloto. Los filtros de claves, correos y otros patrones son aproximados; no garantizan la detección de todos los datos personales, secretos o información confidencial.

## Pago y conservación

Aylin no procesa pagos ni guarda números de tarjeta. El operador confirma el pago externamente y conserva únicamente una referencia opcional y el periodo habilitado. Los comprobantes y libros contables se gestionan fuera de Aylin según las obligaciones aplicables.

La sesión expira a los siete días. Los registros de uso se mantienen por periodo mensual mientras exista la cuenta. El operador puede borrar cuenta y datos asociados con `python3 manage_accounts.py delete CORREO --confirm-email CORREO`; se debe revisar por separado cualquier copia de seguridad o registro externo que deba conservarse.

## Antes del lanzamiento

El responsable del servicio debe añadir nombre legal y contacto, proveedor(es) y subprocesadores, ubicación y retención, proceso para ejercer derechos, procedimiento para incidentes y textos acordes con los países atendidos. No admitas clientes hasta completar esta información y revisar los requisitos de privacidad y protección al consumidor.
