import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from fastapi import HTTPException
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app import auth
from app.database import Base
from app.models import EmailVerification
from app.schemas import (
    EmailResendRequest,
    EmailVerificationRequest,
    LoginRequest,
    UserCreate,
)


class EmailVerificationTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        db_path = Path(self.temp_dir.name) / "verification.db"
        db_url = "sqlite:///" + str(db_path).replace("\\", "/")
        self.engine = create_engine(db_url)
        Base.metadata.create_all(bind=self.engine)
        self.db = Session(self.engine)
        self.delivered_codes = []
        self.config_patch = patch.object(auth, "ensure_email_delivery_configured")
        self.send_patch = patch.object(
            auth,
            "send_verification_code",
            side_effect=lambda email, code: self.delivered_codes.append((email, code)),
        )
        self.config_patch.start()
        self.send_patch.start()

    def tearDown(self):
        self.db.close()
        self.engine.dispose()
        self.send_patch.stop()
        self.config_patch.stop()
        self.temp_dir.cleanup()

    def test_registration_requires_gmail_domain(self):
        with self.assertRaises(HTTPException) as error:
            auth.register_user(
                UserCreate(
                    full_name="Test Student",
                    email="student@example.com",
                    password="ExamplePass123",
                ),
                self.db,
            )

        self.assertEqual(error.exception.status_code, 422)

    def test_user_must_verify_code_before_password_login(self):
        email = "student@gmail.com"
        result = auth.register_user(
            UserCreate(
                full_name="Test Student",
                email=email,
                password="ExamplePass123",
            ),
            self.db,
        )
        code = self.delivered_codes[-1][1]

        self.assertEqual(result["email"], email)
        self.assertNotIn(code, result.values())
        with self.assertRaises(HTTPException) as error:
            auth.login_user(
                LoginRequest(email=email, password="ExamplePass123"),
                self.db,
            )
        self.assertEqual(error.exception.status_code, 403)

        wrong_code = "000000" if code != "000000" else "000001"
        with self.assertRaises(HTTPException) as error:
            auth.verify_email(
                EmailVerificationRequest(email=email, code=wrong_code),
                self.db,
            )
        self.assertEqual(error.exception.status_code, 400)

        auth.verify_email(
            EmailVerificationRequest(email=email, code=code),
            self.db,
        )
        token = auth.login_user(
            LoginRequest(email=email, password="ExamplePass123"),
            self.db,
        )
        self.assertTrue(token["access_token"])
        self.assertIsNone(self.db.scalar(select(EmailVerification)))

    def test_resend_cooldown_and_expired_code_replacement(self):
        email = "student@gmail.com"
        auth.register_user(
            UserCreate(
                full_name="Test Student",
                email=email,
                password="ExamplePass123",
            ),
            self.db,
        )

        with self.assertRaises(HTTPException) as error:
            auth.resend_verification_code(EmailResendRequest(email=email), self.db)
        self.assertEqual(error.exception.status_code, 429)

        verification = self.db.scalar(select(EmailVerification))
        verification.sent_at = datetime.now(timezone.utc) - timedelta(minutes=2)
        verification.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
        self.db.commit()

        with self.assertRaises(HTTPException) as error:
            auth.verify_email(
                EmailVerificationRequest(
                    email=email,
                    code=self.delivered_codes[0][1],
                ),
                self.db,
            )
        self.assertEqual(error.exception.status_code, 410)

        auth.resend_verification_code(EmailResendRequest(email=email), self.db)
        renewed_code = self.delivered_codes[-1][1]
        auth.verify_email(
            EmailVerificationRequest(email=email, code=renewed_code),
            self.db,
        )


if __name__ == "__main__":
    unittest.main()
