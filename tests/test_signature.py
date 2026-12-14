import base64

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.asymmetric.rsa import generate_private_key

from app.services.signature import verify_signature


def create_key_pair():
    private_key = Ed25519PrivateKey.generate()
    public_key_pem = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("utf-8")
    return private_key, public_key_pem


def test_valid_signature():
    private_key, public_key_pem = create_key_pair()
    message = "agenttrust-authentication-challenge"
    signature = base64.b64encode(
        private_key.sign(message.encode("utf-8"))
    ).decode("ascii")

    assert verify_signature(public_key_pem, message, signature) is True


def test_tampered_message_rejected():
    private_key, public_key_pem = create_key_pair()
    signature = base64.b64encode(
        private_key.sign(b"original-message")
    ).decode("ascii")

    assert verify_signature(
        public_key_pem, "modified-message", signature
    ) is False


def test_invalid_signature_rejected():
    _, public_key_pem = create_key_pair()

    assert verify_signature(
        public_key_pem, "test-message", "invalid-signature"
    ) is False


def test_wrong_key_rejected():
    _, public_key_pem = create_key_pair()
    another_private_key, _ = create_key_pair()
    signature = base64.b64encode(
        another_private_key.sign(b"test-message")
    ).decode("ascii")

    assert verify_signature(
        public_key_pem, "test-message", signature
    ) is False


def test_malformed_pem_rejected():
    assert verify_signature(
        "not-a-valid-pem-key", "test-message", "c2lnbmF0dXJl"
    ) is False


def test_rsa_public_key_rejected():
    rsa_private_key = generate_private_key(
        public_exponent=65537,
        key_size=2048,
    )
    rsa_public_key_pem = rsa_private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("utf-8")

    assert verify_signature(
        rsa_public_key_pem, "test-message", "c2lnbmF0dXJl"
    ) is False
