# Guía de uso y demo de Aylin

## Para qué sirve

Aylin ofrece cinco modos para tareas de texto:

- **General:** preguntas e ideas de trabajo.
- **Redactar:** primeros borradores, correos, propuestas y ajustes de tono.
- **Resumir:** puntos clave, decisiones y siguientes pasos.
- **Planificar:** convertir objetivos en tareas priorizadas.
- **Explicar:** presentar conceptos con palabras sencillas y ejemplos.

La IA puede equivocarse. Comprueba hechos y decisiones antes de utilizar una respuesta profesionalmente. No introduzcas contraseñas, claves, datos financieros ni documentación confidencial.

## Flujo de usuario

1. El operador crea la cuenta después de acordar el piloto y fija una contraseña inicial.
2. El operador confirma el pago externamente y activa la cuenta por el periodo acordado.
3. La persona abre Aylin, inicia sesión y revisa el saldo mensual que aparece arriba del chat.
4. Elige un modo, escribe su solicitud y pulsa enviar. Un envío completado consume un mensaje de la cuota.
5. Puede pedir revisiones en el mismo chat, exportar el texto al dispositivo o borrar el historial local.
6. Al terminar, cierra sesión. La cuenta y la cuota persisten; el contenido del chat no se guarda en el servidor.
7. Desde el botón **Cambiar contraseña** puede reemplazar su contraseña actual. El cambio valida la contraseña vigente y cierra todas las sesiones.

## Cómo pedir mejores resultados

Una instrucción útil incluye tarea, destinatario, contexto no sensible y forma deseada.

**Ejemplo:** “Redacta un correo breve y cordial para reprogramar una reunión al jueves. No inventes motivos.”

Pide cambios concretos: “hazlo más corto”, “usa tono formal”, “separa decisiones de tareas” o “marca lo que no se sabe”.

## Demo integrada

En “Guía y demo”, los botones de ejemplo muestran contenido estático preparado. **No se llama al modelo, no se envía texto al servidor y no consume cuota.** Es una muestra de interfaz, no evidencia de precisión ni de generación real.

## Uso desde Android

1. El operador debe publicar la app bajo HTTPS; Chrome no instala PWA desde una dirección pública HTTP.
2. Abre esa dirección en Chrome de Android e inicia sesión.
3. Si aparece “Instalar app”, púlsalo; si no, abre ⋮ y elige “Instalar aplicación” o “Añadir a pantalla de inicio”.
4. Confirma la instalación. El icono Aylin abre la experiencia a pantalla completa.

La PWA conserva en caché solo archivos estáticos de interfaz (incluidos iconos Android 192×192 y 512×512). No almacena ni sincroniza cuenta, sesión, cuota o conversaciones para uso offline. Chat y autenticación requieren conexión.

## Herramientas del operador

Desde una terminal en la carpeta de la aplicación:

```bash
python3 manage_accounts.py init
python3 manage_accounts.py create cliente@example.com
python3 manage_accounts.py activate cliente@example.com --days 30 --reference factura-123
python3 manage_accounts.py list
python3 manage_accounts.py billing --email cliente@example.com
python3 manage_accounts.py suspend cliente@example.com --reference solicitud
python3 manage_accounts.py reset-password cliente@example.com
python3 manage_accounts.py backup respaldos/aylin-2026-12-25.sqlite3
python3 manage_accounts.py delete cliente@example.com --confirm-email cliente@example.com
```

En Windows reemplaza `python3` por `python`. Los comandos de contraseña la solicitan sin imprimirla. No actives una cuenta sin verificar el pago y los términos por un medio externo.

## Administrar y proteger el servicio

- Mantén `REGISTRATION_ENABLED=false` salvo pruebas controladas.
- Configura correo de soporte, proveedor IA, HTTPS, origen exacto y el límite de mensajes en el entorno del servidor.
- Restringe acceso a la máquina, consola, base SQLite y respaldos.
- Activa cifrado de disco del sistema operativo y controla quién puede leer los respaldos: SQLite restringe permisos, pero no cifra los datos en reposo por sí sola.
- En Windows comprueba que la carpeta de la base y los respaldos tengan ACL de NTFS restringidas al operador y habilita BitLocker; los permisos POSIX del archivo no sustituyen esa configuración.
- No envíes credenciales ni datos de clientes durante demostraciones.
- Las pruebas automáticas usan bases temporales y no hacen llamadas ni pagos reales.
- Los filtros de información sensible son heurísticos; no son una garantía de privacidad.

La aplicación es un piloto de una instancia, con cuotas y activación manual. No incluye cobros, correo de verificación, recuperación autoservicio, organizaciones ni soporte/garantías comerciales.

Ninguna aplicación puede prometer que la información visible al usuario no se copie (por ejemplo, captura de pantalla), ni protegerla frente a un host comprometido, malware o un proveedor externo. Aylin reduce exposición, no da una garantía absoluta de que los datos no puedan ser robados o copiados.
