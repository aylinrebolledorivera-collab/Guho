import argparse
import getpass
import json

import accounts
import app


def main():
    parser = argparse.ArgumentParser(
        description="Gestiona manualmente las cuentas y periodos de acceso de Aylin."
    )
    commands = parser.add_subparsers(dest="command", required=True)

    commands.add_parser("init", help="Crea la base de datos protegida.")
    commands.add_parser("list", help="Muestra cuentas y periodos de acceso.")
    billing = commands.add_parser("billing", help="Muestra las activaciones y suspensiones manuales.")
    billing.add_argument("--email", default=None)

    create = commands.add_parser("create", help="Crea una cuenta pendiente de activación.")
    create.add_argument("email")

    activate = commands.add_parser("activate", help="Activa o amplía el acceso tras confirmar el pago.")
    activate.add_argument("email")
    activate.add_argument("--days", type=int, default=30)
    activate.add_argument("--reference", default="", help="Referencia interna del pago confirmado.")

    suspend = commands.add_parser("suspend", help="Suspende una cuenta.")
    suspend.add_argument("email")
    suspend.add_argument("--reference", default="", help="Motivo o referencia interna.")

    delete = commands.add_parser("delete", help="Elimina una cuenta y sus datos asociados.")
    delete.add_argument("email")
    delete.add_argument("--confirm-email", required=True, help="Repite el correo exactamente para confirmar.")

    reset = commands.add_parser("reset-password", help="Cambia la contraseña e invalida todas las sesiones.")
    reset.add_argument("email")
    backup = commands.add_parser("backup", help="Crea una copia SQLite consistente y protegida.")
    backup.add_argument("destination")

    args = parser.parse_args()
    accounts.initialize_database(app.DATABASE_PATH)

    if args.command == "init":
        print(f"Base de datos inicializada: {app.DATABASE_PATH}")
    elif args.command == "list":
        print(json.dumps(accounts.list_accounts(app.DATABASE_PATH), ensure_ascii=False, indent=2))
    elif args.command == "billing":
        print(
            json.dumps(
                accounts.list_billing_events(app.DATABASE_PATH, args.email),
                ensure_ascii=False,
                indent=2,
            )
        )
    elif args.command == "create":
        password = getpass.getpass("Contraseña inicial (12–128 caracteres): ")
        confirmation = getpass.getpass("Repite la contraseña: ")
        if password != confirmation:
            parser.error("Las contraseñas no coinciden.")
        accounts.create_account(app.DATABASE_PATH, args.email, password)
        print("Cuenta creada en estado pendiente.")
    elif args.command == "activate":
        paid_until = accounts.set_subscription(
            app.DATABASE_PATH, args.email, args.days, args.reference
        )
        print(f"Acceso activo hasta {paid_until}.")
    elif args.command == "suspend":
        accounts.suspend_account(app.DATABASE_PATH, args.email, args.reference)
        print("Cuenta suspendida.")
    elif args.command == "delete":
        if args.email.strip().lower() != args.confirm_email.strip().lower():
            parser.error("El correo de confirmación no coincide.")
        accounts.delete_account(app.DATABASE_PATH, args.email)
        print("Cuenta y datos asociados eliminados.")
    elif args.command == "reset-password":
        password = getpass.getpass("Nueva contraseña (12–128 caracteres): ")
        confirmation = getpass.getpass("Repite la contraseña: ")
        if password != confirmation:
            parser.error("Las contraseñas no coinciden.")
        accounts.reset_password(app.DATABASE_PATH, args.email, password)
        print("Contraseña actualizada; se cerraron todas las sesiones.")
    elif args.command == "backup":
        destination = accounts.backup_database(app.DATABASE_PATH, args.destination)
        print(f"Respaldo creado y verificado: {destination}")


if __name__ == "__main__":
    main()
