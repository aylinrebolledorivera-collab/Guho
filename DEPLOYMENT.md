# Despliegue del piloto

## Requisitos

- Servidor Linux con acceso restringido.
- Python 3.10 o posterior.
- Dominio propio y certificado HTTPS.
- Proveedor de IA compatible o Ollama local protegido.
- Identidad, soporte, términos y privacidad preparados para la jurisdicción atendida.

## Preparación

1. Copia el proyecto sin `.env`, `data/` ni claves.
2. Crea un usuario sin privilegios y fija permisos privados sobre la carpeta.
3. Copia `.env.example` a `.env`.
4. Define el origen exacto, el correo de soporte, el proveedor y el límite mensual.
5. Ejecuta `python3 manage_accounts.py init`.
6. Crea las cuentas iniciales con `manage_accounts.py create`.

Ejemplo:

```bash
export PRODUCTION=true
export HOST=127.0.0.1
export PORT=8000
export APP_ORIGIN=https://aylin.tu-dominio.example
export ALLOWED_ORIGINS=https://aylin.tu-dominio.example
export SUPPORT_EMAIL=soporte@tu-dominio.example
export AI_PROVIDER=openai
export AI_API_KEY=...
export AI_MODEL=gpt-4o-mini
python3 app.py
```

## HTTPS

Termina TLS en un proxy inverso como Caddy o Nginx y mantiene Aylin escuchando solo en `127.0.0.1`. Configura redirección HTTP→HTTPS y renovación automática.

No actives `TRUST_PROXY=true` a menos que el proxy controle completamente el acceso y reescriba `X-Forwarded-For`.

## Respaldo y recuperación

```bash
python3 manage_accounts.py backup /ruta-protegida/respaldo-aylin.sqlite3
```

Programa respaldos diarios, cifra el destino y prueba restauración en un entorno separado. SQLite no cifra datos en reposo por sí solo: usa cifrado de disco y restringe el acceso al host y las copias.

## Operación

- Confirma identidad y pago fuera de Aylin antes de activar.
- Revisa `billing` antes de ampliar o suspender periodos.
- Resetea contraseñas solo ante una solicitud verificada.
- Vigila errores del proveedor, uso y capacidad.
- Conserva comprobantes contables fuera de Aylin según la jurisdicción.
- Completa privacidad y términos antes de aceptar pagos.
