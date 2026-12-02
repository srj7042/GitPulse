from cryptography.fernet import Fernet

from app.security import (
    TokenCipher,
    create_oauth_state,
    create_session_token,
    verify_github_webhook_signature,
    verify_oauth_state,
    verify_session_token,
)


def test_token_encryption_roundtrip():
    key = Fernet.generate_key().decode()
    cipher = TokenCipher(key)
    secret_token = "ghs_super_secret_installation_token"
    encrypted = cipher.encrypt(secret_token)
    assert encrypted is not None
    assert secret_token not in encrypted
    assert cipher.decrypt(encrypted) == secret_token
    assert cipher.decrypt("not-valid-ciphertext") is None


def test_session_jwt_roundtrip(test_settings):
    token = create_session_token("user-123", "octodev", test_settings)
    payload = verify_session_token(token, test_settings)
    assert payload["sub"] == "user-123"
    assert payload["username"] == "octodev"


def test_oauth_state_roundtrip(test_settings):
    state = create_oauth_state(test_settings, {"flow": "install"})
    payload = verify_oauth_state(state, test_settings)
    assert payload["flow"] == "install"


def test_webhook_hmac_verification():
    body = b'{"action":"opened"}'
    secret = "my-webhook-secret"
    import hashlib, hmac
    valid_sig = "sha256=" + hmac.new(secret.encode(), msg=body, digestmod=hashlib.sha256).hexdigest()

    assert verify_github_webhook_signature(body, valid_sig, secret) is True
    assert verify_github_webhook_signature(body, "sha256=deadbeef", secret) is False
    assert verify_github_webhook_signature(body, None, secret) is False
    assert verify_github_webhook_signature(body, valid_sig, "") is False
