import tempfile
import stat
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import accounts


class AccountsTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database = Path(self.temp_dir.name) / "pilot.sqlite3"
        self.initial_password = f"Initial-Pass-{uuid.uuid4().hex}!"
        accounts.initialize_database(self.database)
        accounts.create_account(self.database, "person@example.test", self.initial_password)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_password_reset_revokes_existing_sessions(self):
        token, csrf_token = accounts.create_session(
            self.database, "person@example.test", self.initial_password
        )
        session = accounts.get_session(self.database, token)
        self.assertTrue(accounts.verify_csrf(session, csrf_token))
        self.assertEqual(
            accounts.csrf_token_for_session(self.database, token), csrf_token
        )

        updated_password = f"Updated-Pass-{uuid.uuid4().hex}!"
        accounts.reset_password(self.database, "person@example.test", updated_password)

        self.assertIsNone(accounts.get_session(self.database, token))
        with self.assertRaises(accounts.AuthenticationError):
            accounts.create_session(self.database, "person@example.test", self.initial_password)
        new_token, _ = accounts.create_session(
            self.database, "person@example.test", updated_password
        )
        self.assertIsNotNone(accounts.get_session(self.database, new_token))

    def test_authenticated_password_change_revokes_existing_sessions(self):
        token, csrf = accounts.create_session(
            self.database, "person@example.test", self.initial_password
        )
        session = accounts.get_session(self.database, token)
        updated_password = f"Changed-Pass-{uuid.uuid4().hex}!"

        accounts.change_password(
            self.database,
            session["id"],
            self.initial_password,
            updated_password,
        )

        self.assertIsNone(accounts.get_session(self.database, token))
        with self.assertRaises(accounts.AuthenticationError):
            accounts.create_session(
                self.database, "person@example.test", self.initial_password
            )
        new_token, _ = accounts.create_session(
            self.database, "person@example.test", updated_password
        )
        self.assertIsNotNone(accounts.get_session(self.database, new_token))

    def test_authenticated_password_change_rejects_wrong_current_password(self):
        token, _ = accounts.create_session(
            self.database, "person@example.test", self.initial_password
        )
        session = accounts.get_session(self.database, token)

        with self.assertRaises(accounts.AuthenticationError):
            accounts.change_password(
                self.database,
                session["id"],
                "Wrong-Current-Password!",
                f"Changed-Pass-{uuid.uuid4().hex}!",
            )

        self.assertIsNotNone(accounts.get_session(self.database, token))

    def test_quota_reservation_is_atomic_across_threads(self):
        account_id = accounts.get_session(
            self.database,
            accounts.create_session(self.database, "person@example.test", self.initial_password)[0],
        )["id"]

        def reserve():
            try:
                accounts.reserve_message(self.database, account_id, 5)
                return True
            except accounts.QuotaExceeded:
                return False

        with ThreadPoolExecutor(max_workers=20) as executor:
            results = list(executor.map(lambda _: reserve(), range(20)))

        self.assertEqual(results.count(True), 5)
        self.assertEqual(results.count(False), 15)
        self.assertEqual(accounts.usage(self.database, account_id, 5)["used"], 5)

    def test_account_deletion_cascades_related_data(self):
        token, _ = accounts.create_session(
            self.database, "person@example.test", self.initial_password
        )
        account_id = accounts.get_session(self.database, token)["id"]
        accounts.set_subscription(self.database, "person@example.test", 30, "test-ref")
        period = accounts.reserve_message(self.database, account_id, 5)
        self.assertTrue(period)

        accounts.delete_account(self.database, "person@example.test")

        self.assertIsNone(accounts.get_session(self.database, token))
        self.assertEqual(accounts.list_accounts(self.database), [])
        with accounts._connect(self.database) as connection:
            for table in ("subscriptions", "monthly_usage", "billing_events"):
                self.assertEqual(connection.execute(f"SELECT count(*) FROM {table}").fetchone()[0], 0)

    def test_password_and_session_tokens_are_not_stored_in_plaintext(self):
        token, _ = accounts.create_session(
            self.database, "person@example.test", self.initial_password
        )
        with accounts._connect(self.database) as connection:
            password_hash = connection.execute(
                "SELECT password_hash FROM accounts WHERE email = ?",
                ("person@example.test",),
            ).fetchone()["password_hash"]
            token_hash = connection.execute(
                "SELECT token_hash FROM sessions"
            ).fetchone()["token_hash"]
        self.assertNotEqual(password_hash, self.initial_password.encode("utf-8"))
        self.assertNotEqual(token_hash, token)
        self.assertEqual(len(token_hash), 64)
        self.assertEqual(stat.S_IMODE(self.database.stat().st_mode), 0o600)

    def test_database_backup_is_consistent_and_private(self):
        backup = Path(self.temp_dir.name) / "backups" / "aylin.sqlite3"

        destination = accounts.backup_database(self.database, backup)

        self.assertEqual(Path(destination), backup)
        self.assertEqual(stat.S_IMODE(backup.stat().st_mode), 0o600)
        self.assertEqual(
            accounts.list_accounts(backup)[0]["email"],
            "person@example.test",
        )

    def test_database_symlink_is_rejected(self):
        target = Path(self.temp_dir.name) / "protected.txt"
        target.write_text("leave this file alone", encoding="utf-8")
        link = Path(self.temp_dir.name) / "linked.sqlite3"
        link.symlink_to(target)

        with self.assertRaises(RuntimeError):
            accounts.initialize_database(link)

        self.assertEqual(target.read_text(encoding="utf-8"), "leave this file alone")


if __name__ == "__main__":
    unittest.main()
