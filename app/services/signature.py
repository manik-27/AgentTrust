import base64
import binascii

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey


def verify_signature(
    public_key_pem: str,
    message: str,
    signature_b64: str,
) -> bool:
    try:
        key = serialization.load_pem_public_key(
            public_key_pem.encode("utf-8")
        )

        if not isinstance(key, Ed25519PublicKey):
            return False

        signature = base64.b64decode(
            signature_b64,
            validate=True,
        )

        key.verify(signature, message.encode("utf-8"))
        return True

    except (
        ValueError,
        TypeError,
        InvalidSignature,
        binascii.Error,
    ):
        return False
