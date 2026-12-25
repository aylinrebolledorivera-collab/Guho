# Aylin — piloto con cuentas

Aylin es una aplicación web en español para pilotos pequeños de asistencia con IA. Esta copia añade cuentas individuales, sesiones protegidas, acceso activado manualmente y cuotas mensuales separadas. La facturación se registra externamente; la app **no cobra tarjetas ni procesa pagos**.

Esta versión es adecuada para un piloto atendido por el operador, no para anunciarla como SaaS autónomo, de alta disponibilidad o certificado legalmente. No incluye verificación de correo, recuperación automática de contraseña, equipos/espacios compartidos, pagos automáticos ni auditoría de seguridad independiente.

## Requisitos

- Python 3.10 o posterior; no requiere paquetes adicionales.
- Un proveedor compatible con la API de chat de OpenAI (opcional para la demo). Ollama también se puede configurar localmente.
- Para un piloto público: dominio, HTTPS válido, proveedor de IA, responsable de soporte y términos/privacidad adecuados al país.
- Android: Chrome actual y HTTPS para instalar como PWA.

## Ejecutar localmente

En Windows, abre una terminal en la carpeta y ejecuta:

```powershell
python manage_accounts.py init
python manage_accounts.py create piloto@example.com
python manage_accounts.py activate piloto@example.com --days 30 --reference pago-prueba
iniciar-piloto.bat
```

En macOS/Linux cambia `python` por `python3` y ejecuta `./iniciar-piloto.sh`. `create` pide la contraseña dos veces sin mostrarla. Abre <http://127.0.0.1:8000>, inicia sesión con esa cuenta y usa Aylin. La configuración inicial no admite registro público: el operador crea cada cuenta y la activa tras confirmar el pago por un canal externo.

Para comprobar la interfaz sin IA, deja el proveedor sin clave: Aylin indicará modo demostración y responderá con una confirmación simulada, no con respuestas inteligentes. No uses el modo demo para mostrar una capacidad de IA que no tiene.

## Configuración

Copia `.env.example` a `.env` y ajusta los valores del servidor. Las variables importantes:

| Variable | Uso |
|---|---|
| `AI_PROVIDER`, `AI_API_URL`, `AI_MODEL`, `AI_API_KEY` | Proveedor/modelo. La clave solo está en el servidor. |
| `AYLIN_DATABASE` | SQLite; por defecto `data/aylin.sqlite3`, excluida del ZIP y de Git. |
| `MONTHLY_MESSAGE_LIMIT` | Mensajes exitosos por cuenta y mes calendario; valor inicial: 100. |
| `REGISTRATION_ENABLED` | Déjalo `false` para acceso por invitación. Si se activa, las cuentas nuevas quedan pendientes de activación; no hay verificación de correo. |
| `PRODUCTION`, `APP_ORIGIN` | Exigir modo productivo y fijar el origen HTTPS exacto. |
| `AYLIN_TLS_CERT_FILE`, `AYLIN_TLS_KEY_FILE` | Certificado/clave HTTPS para el servidor integrado. |

Variables de entorno del proceso tienen prioridad sobre `.env`. No incluyas `.env`, claves ni la carpeta `data/` en la distribución.

Para IA remota, configura el proveedor en el entorno del servidor. Para Ollama, define `AI_PROVIDER=ollama`, `AI_API_URL=http://127.0.0.1:11434/v1/chat/completions` y `AI_MODEL=qwen2.5:3b`; inicia Ollama antes que Aylin.

## Operación manual del piloto

El propietario del servidor gestiona cuentas desde una terminal local:

```bash
python3 manage_accounts.py list
python3 manage_accounts.py billing --email cliente@example.com
python3 manage_accounts.py activate cliente@example.com --days 30 --reference factura-104
python3 manage_accounts.py suspend cliente@example.com --reference solicitud-soporte
python3 manage_accounts.py reset-password cliente@example.com
python3 manage_accounts.py backup respaldos/aylin-$(date +%F).sqlite3
python3 manage_accounts.py delete cliente@example.com --confirm-email cliente@example.com
```

Confirma el pago y la identidad del cliente fuera de Aylin antes de `activate`. `list` muestra correos y fechas; `billing` lista los eventos de activación/suspensión y sus referencias. El comando `reset-password` cambia la contraseña e invalida todas las sesiones. `delete` elimina la cuenta, sesiones, cuota e historial de eventos asociado; los registros contables externos que deban conservarse son responsabilidad del operador. Protege el acceso al equipo/terminal y las copias de seguridad.

Las cuentas activas también pueden cambiar su contraseña desde la interfaz. El cambio valida la contraseña actual y cierra todas las sesiones.

La cuota se aplica en SQLite con transacción, por cuenta y periodo `AAAA-MM`. Solo consume cuota una respuesta completada; los fallos del proveedor liberan la reserva. Se limita una solicitud de chat a una unidad aunque el historial contenga varios mensajes. Cambiar el límite no cambia los datos de uso almacenados.

## Seguridad y privacidad del piloto

- Contraseñas derivadas con PBKDF2-HMAC-SHA256 y sal aleatoria; nunca se guardan en texto.
- Cookies aleatorias `HttpOnly`, `SameSite=Strict`, sesiones con vencimiento y tokens anti-CSRF. En `PRODUCTION=true` la cookie incluye `Secure`.
- Enlaces de datos SQLite entre cuenta, suscripción, sesión y cuota; operaciones con parámetros y borrado en cascada. El contenido de conversaciones no se guarda en SQLite.
- Registro público cerrado por defecto, contraseñas mínimas de 12 caracteres y limitación de solicitudes por IP.
- Activación/suspensión de suscripciones y anotación de referencia de pago manual mediante herramientas del operador.
- En producción se requiere HTTPS y se validan orígenes para operaciones de escritura. Configura `APP_ORIGIN` al dominio HTTPS exacto.
- La conversación se envía al proveedor configurado y su tratamiento depende de sus políticas. Los filtros de datos sensibles son heurísticos y no garantizan detectar todo.
- La base SQLite no está cifrada a nivel de aplicación: protege el host y los respaldos y habilita cifrado de disco administrado por el sistema.
- En Windows, restringe ACL de NTFS de la carpeta de datos y habilita BitLocker; en Linux usa permisos privados y cifrado de disco.

No habilites el registro abierto en Internet sin incorporar verificación de correo y protecciones adicionales contra abuso. No compartas mensajes con datos personales o confidenciales. El piloto aún requiere una revisión profesional de seguridad, privacidad y obligaciones fiscales/consumidor aplicables antes de ampliar su uso.

Estas medidas reducen exposición, pero no pueden impedir que un usuario copie lo que tiene permiso de ver ni garantizan seguridad ante un host, navegador o proveedor comprometido.

## Pruebas

```bash
python3 -m unittest discover -s tests -v
```

Las pruebas usan una base temporal, contraseñas y respuestas de proveedor simuladas; no usan pagos ni claves reales. La evaluación local no mide calidad real de IA, disponibilidad, carga ni cumplimiento legal.

## Guía, demo y Android

Abre el botón **Guía y demo** en cualquier pantalla para ver los modos, ejemplos de prompts, una muestra estática que no consume cuota y los pasos de instalación Android. La app es una PWA instalable en Android: abre el dominio HTTPS en Chrome y usa **Instalar app** o el menú ⋮ → **Instalar aplicación**. Incluye iconos de 192×192 y 512×512. El service worker almacena solo recursos estáticos; rutas `/api/` se consultan siempre por red y nunca se guardan en caché. Autenticación, chat y cuota no funcionan offline. Consulta [`GUIA-USO.md`](GUIA-USO.md).

## Alcance comercial

La propuesta inicial recomendada es instalación/configuración y un piloto pequeño facturado manualmente, con cuota clara y soporte directo. No se debe presentar como cobro automático ni acceso multiusuario por empresa: cada cuenta es un cliente/usuario separado, no un espacio de trabajo compartido. Revisa [`PLAN-COMERCIAL.md`](PLAN-COMERCIAL.md) antes de ofrecer el piloto.
