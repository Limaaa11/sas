from app.utils.security import (
    decrypt_value,
    encrypt_value,
    generate_api_key,
    hash_api_key,
    sign_payload,
    verify_signature,
)


def test_generate_api_key_format():
    full_key, prefix, key_hash = generate_api_key()
    assert full_key.startswith("pk_live_")
    assert prefix == full_key[:18]
    assert key_hash == hash_api_key(full_key)


def test_generate_api_key_uniqueness():
    key1, _, _ = generate_api_key()
    key2, _, _ = generate_api_key()
    assert key1 != key2


def test_hash_api_key_deterministic():
    assert hash_api_key("pk_live_abc") == hash_api_key("pk_live_abc")
    assert hash_api_key("pk_live_abc") != hash_api_key("pk_live_xyz")


def test_hmac_signature_roundtrip():
    payload = {"model": "gpt-4o", "tokens_input": 150}
    secret = "test-secret"
    signature = sign_payload(payload, secret)
    assert verify_signature(payload, signature, secret) is True


def test_hmac_signature_rejects_tampering():
    payload = {"model": "gpt-4o", "tokens_input": 150}
    secret = "test-secret"
    signature = sign_payload(payload, secret)

    tampered = {"model": "gpt-4o", "tokens_input": 999999}
    assert verify_signature(tampered, signature, secret) is False


def test_hmac_signature_wrong_secret_fails():
    payload = {"model": "gpt-4o"}
    signature = sign_payload(payload, "secret-a")
    assert verify_signature(payload, signature, "secret-b") is False


def test_encrypt_decrypt_roundtrip():
    from app.config import get_settings

    settings = get_settings()
    plaintext = "https://hooks.slack.com/services/fake/webhook"
    encrypted = encrypt_value(plaintext, settings)
    assert encrypted != plaintext.encode()
    assert decrypt_value(encrypted, settings) == plaintext
