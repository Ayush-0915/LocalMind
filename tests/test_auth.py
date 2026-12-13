import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from auth import (
    AccountAlreadyExistsError,
    account_chats_directory,
    authenticate_user,
    create_account,
    initialize_auth_db,
)


class AuthenticationTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "accounts.sqlite3"
        initialize_auth_db(self.db_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_password_is_hashed_and_login_checks_credentials(self):
        account = create_account("Student@example.com", "correct-horse-42", self.db_path)
        self.assertTrue(account.is_first_account)

        with closing(sqlite3.connect(self.db_path)) as connection:
            salt, password_hash = connection.execute(
                "SELECT password_salt, password_hash FROM users WHERE id = ?",
                (account.id,),
            ).fetchone()

        self.assertEqual(len(salt), 16)
        self.assertNotEqual(password_hash, b"correct-horse-42")
        authenticated = authenticate_user(
            " student@EXAMPLE.com ", "correct-horse-42", self.db_path
        )
        self.assertIsNotNone(authenticated)
        self.assertEqual(authenticated.id, account.id)
        self.assertEqual(authenticated.email, account.email)
        self.assertIsNone(authenticate_user("student@example.com", "wrong-password", self.db_path))
        self.assertIsNone(authenticate_user("unknown@example.com", "correct-horse-42", self.db_path))

    def test_accounts_have_distinct_ids_and_duplicate_emails_are_rejected(self):
        first = create_account("first@example.com", "password-one", self.db_path)
        second = create_account("second@example.com", "password-two", self.db_path)

        self.assertNotEqual(first.id, second.id)
        self.assertTrue(first.is_first_account)
        self.assertFalse(second.is_first_account)
        first_chats = account_chats_directory(Path(self.temp_dir.name) / "chats", first.id)
        second_chats = account_chats_directory(Path(self.temp_dir.name) / "chats", second.id)
        first_chats.mkdir(parents=True)
        (first_chats / "private-chat.json").write_text("private", encoding="utf-8")
        self.assertTrue((first_chats / "private-chat.json").exists())
        self.assertFalse((second_chats / "private-chat.json").exists())
        with self.assertRaises(AccountAlreadyExistsError):
            create_account(" FIRST@example.com ", "another-password", self.db_path)

    def test_registration_rejects_invalid_email_and_short_password(self):
        with self.assertRaises(ValueError):
            create_account("not-an-email", "valid-password", self.db_path)
        with self.assertRaises(ValueError):
            create_account("student@example.com", "short", self.db_path)
        with self.assertRaises(ValueError):
            account_chats_directory(Path(self.temp_dir.name) / "chats", "../outside")


if __name__ == "__main__":
    unittest.main()
