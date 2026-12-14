from pydantic import BaseModel, Field


class ChallengeResponse(BaseModel):
    agent_id: str
    challenge: str
    expires_in: int


class VerifyRequest(BaseModel):
    challenge: str = Field(min_length=20, max_length=200)
    signature: str = Field(min_length=20, max_length=500)
    scopes: list[str] = Field(default_factory=lambda: ["agents:read"])
