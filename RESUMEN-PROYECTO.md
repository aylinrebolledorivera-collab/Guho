# Resumen del piloto Aylin

## Alcance

Esta carpeta es una copia independiente de la versión simple de Aylin. Añade cuentas de usuario, sesiones, estados de suscripción con activación manual, eventos operativos y cuota mensual por cuenta. Cada cliente es una cuenta individual; no hay equipos multiusuario ni facturación automática.

La interfaz también es una PWA instalable en Chrome Android sobre HTTPS, con iconos de 192 y 512 píxeles, guía y demos ficticias locales. El service worker limita su caché a recursos estáticos, nunca a rutas API.

El límite inicial es 100 mensajes exitosos por usuario/mes calendario. Se configura mediante `MONTHLY_MESSAGE_LIMIT`. La cuota se reserva en SQLite transaccionalmente y se libera cuando falla el proveedor. Las conversaciones no se guardan en la base.

## Aislamiento y datos

- Cada cuenta tiene un identificador aleatorio y filas de cuota, sesiones y suscripción vinculadas por claves foráneas.
- La API resuelve el usuario únicamente desde una sesión aleatoria del servidor; no acepta un `account_id` del navegador.
- Contraseñas con PBKDF2-HMAC-SHA256, sal individual y comparación de hash en tiempo constante.
- Token de sesión guardado en la base como SHA-256, cookie `HttpOnly`, `SameSite=Strict`, expira en siete días y es `Secure` en producción.
- Token anti-CSRF asociado a la sesión en cambios de estado; solicitudes de escritura validan el origen.
- SQLite en `data/aylin.sqlite3` con permisos de archivo restringidos. Protege también host, terminal, directorio configurado y respaldos.
- El contenido de conversación vive solo en la memoria del navegador y se entrega al proveedor IA configurado. No se guarda en SQLite ni en logs HTTP del servidor.
- `manage_accounts.py delete` borra en cascada cuenta, sesiones, suscripción, cuotas y eventos asociados. Conserva aparte lo que exijan las obligaciones de contabilidad.

## Cobro y acceso

Aylin no toma pagos ni guarda datos de tarjetas. El operador verifica pago e identidad por un medio externo y usa `manage_accounts.py activate` para habilitar un periodo; `billing` lista eventos y referencias de operaciones. `suspend`, `reset-password` y `delete` también son operaciones locales al host.

El registro abierto está desactivado por defecto. El operador crea cada cuenta con `manage_accounts.py create`. Si se habilita el registro, la cuenta queda pendiente; no existe verificación de correo, así que el operador debe comprobar el correo/pago antes de activar.

## Límites importantes

- No hay recuperación automática de contraseña por correo, invitaciones por correo ni panel administrativo web. Sí existen cambio de contraseña por el usuario y reseteo administrativo desde la terminal.
- Un límite de solicitudes por IP vive en memoria de un proceso; reiniciar o escalar horizontalmente requiere controles compartidos.
- SQLite está pensado para un piloto de una instancia, no para cargas altas/replicadas.
- Los filtros de mensajes sensibles son heurísticos y no garantizan detección completa.
- No se ha hecho revisión independiente de seguridad, carga, privacidad, ventas, impuestos o normativa del país.
- La IA no puede probarse con calidad real sin configurar y validar un proveedor. Modo demo solo confirma el texto.

## Verificación automatizada

La suite se ejecuta en una base temporal, sin pagos ni credenciales reales:

```bash
python3 -m unittest discover -s tests -v
```

Los tests cubren registro/autenticación, cambio y restablecimiento de contraseña, CSRF, estado pendiente, activación manual, bloqueo de solicitudes sin cuota, aislamiento entre cuentas, límite concurrente atómico, respaldo de base, borrado en cascada y proveedor simulado. No sustituyen una medición real de calidad de modelo ni una prueba de carga.

## Venta recomendada

Ofrecer como piloto pequeño administrado con pago externo, alcance y cuota escritos, proveedor de IA identificado, soporte directo y datos de prueba/no sensibles. Completa privacidad y términos con identidad/contacto del operador, países, proveedores, precios/impuestos y procesos de borrado antes de vender. Revisa `PLAN-COMERCIAL.md`.
