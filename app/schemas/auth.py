from pydantic import BaseModel, ConfigDict, Field


class ChallengeResponse(BaseModel):
    agent_id: str
    challenge: str
    expires_in: int


class VerifyRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    challenge: str = Field(min_length=20, max_length=200)
    signature: str = Field(min_length=20, max_length=500)
