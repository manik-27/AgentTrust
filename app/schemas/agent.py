from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from pydantic import BaseModel, ConfigDict, Field, field_validator


ALLOWED_SCOPES = {
    "agents:read",
    "agents:write",
    "agents:execute",
}


class AgentCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=500)
    public_key: str = Field(min_length=50, max_length=500)

    @field_validator("public_key")
    @classmethod
    def validate_public_key(cls, value: str) -> str:
        try:
            key = serialization.load_pem_public_key(value.encode("utf-8"))
        except (ValueError, TypeError):
            raise ValueError("Invalid PEM public key")

        if not isinstance(key, Ed25519PublicKey):
            raise ValueError("Only Ed25519 public keys are supported")

        return value


class AgentScopesUpdate(BaseModel):
    scopes: list[str] = Field(min_length=1)

    @field_validator("scopes")
    @classmethod
    def validate_scopes(cls, value: list[str]) -> list[str]:
        if len(value) != len(set(value)):
            raise ValueError("Duplicate scopes are not allowed")

        if not set(value).issubset(ALLOWED_SCOPES):
            raise ValueError("One or more scopes are not permitted")

        return value


class AgentResponse(BaseModel):
    id: str
    name: str
    description: str | None
    public_key: str
    scopes: list[str]
    is_active: bool

    model_config = ConfigDict(from_attributes=True)
