import hashlib
import hmac
from typing import Generator

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.config import Settings, get_settings
from app.db import Base, get_db
from app.main import app
from app.models.db_models import GitHubInstallation, User
from app.security import SESSION_COOKIE_NAME, TokenCipher, create_session_token


@pytest.fixture()
def test_settings() -> Settings:
    return Settings(
        environment="test",
        backend_url="http://127.0.0.1:8000",
        frontend_url="http://127.0.0.1:5173",
        database_url="sqlite:///:memory:",
        session_secret="test-session-secret-key-for-pytest-only-32chars",
        encryption_key=Fernet.generate_key().decode(),
        github_app_id="12345",
        github_app_slug="gitpulse-test-app",
        github_client_id="Iv1.testclientid",
        github_client_secret="test-client-secret",
        github_private_key="-----BEGIN RSA PRIVATE KEY-----\nTEST\n-----END RSA PRIVATE KEY-----",
        github_webhook_secret="test-webhook-secret-123",
    )


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client(db_session: Session, test_settings: Settings) -> Generator[TestClient, None, None]:
    def override_get_db():
        yield db_session

    def override_get_settings():
        return test_settings

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_settings] = override_get_settings
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture()
def test_user(db_session: Session, test_settings: Settings) -> User:
    cipher = TokenCipher(test_settings.get_encryption_key())
    user = User(
        github_user_id=999001,
        github_username="octodev",
        name="Octo Dev",
        email="octodev@example.com",
        avatar_url="https://avatars.githubusercontent.com/u/999001",
        encrypted_oauth_token=cipher.encrypt("ghu_test_oauth_token"),
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture()
def active_installation(db_session: Session, test_user: User, test_settings: Settings) -> GitHubInstallation:
    cipher = TokenCipher(test_settings.get_encryption_key())
    inst = GitHubInstallation(
        user_id=test_user.id,
        installation_id=555111,
        account_login="octodev",
        account_type="User",
        repository_selection="all",
        status="active",
        encrypted_access_token=cipher.encrypt("ghs_test_inst_token"),
    )
    db_session.add(inst)
    db_session.commit()
    db_session.refresh(inst)
    return inst


@pytest.fixture()
def auth_client(client: TestClient, test_user: User, test_settings: Settings) -> TestClient:
    token = create_session_token(test_user.id, test_user.github_username, test_settings)
    client.cookies.set(SESSION_COOKIE_NAME, token)
    return client


def sign_webhook_payload(body: bytes, secret: str) -> str:
    return "sha256=" + hmac.new(secret.encode("utf-8"), msg=body, digestmod=hashlib.sha256).hexdigest()
