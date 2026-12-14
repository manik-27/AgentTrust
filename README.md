# AgentTrust

AgentTrust is an identity and authentication service for AI agents, built with FastAPI, Ed25519 challenge-response authentication, JWT access tokens, Redis, and persistent security audit logs.

## Features

- Agent registration and lifecycle management.
- Ed25519 public-key authentication.
- Expiring, single-use Redis authentication challenges.
- Atomic challenge consumption using Redis transactions.
- JWT access tokens with permission scopes.
- Server-controlled permissions: `agents:read`, `agents:write`, `agents:execute`.
- Token invalidation after agent deactivation or permission reduction.
- Administrator-only agent management.
- Persistent security audit logging.
- Agent-specific and administrator audit-log access.
- Automated authentication and authorization tests.

## Technology Stack

- Python 3.12
- FastAPI
- SQLAlchemy
- SQLite
- Redis
- Ed25519 cryptography
- JWT
- Pytest

## Local Setup

1. Clone the repository and enter its directory.
2. Create a virtual environment: `python3.12 -m venv .venv`
3. Activate it: `source .venv/bin/activate`
4. Install dependencies: `python -m pip install -r requirements.txt`
5. Create a `.env` file containing:

   - `SECRET_KEY=<your-secret-key>`
   - `ADMIN_API_KEY=<your-admin-api-key>`
   - `DATABASE_URL=sqlite:///./agenttrust.db`
   - `REDIS_URL=redis://localhost:6379/0`

6. Start Redis.
7. Apply database migrations: `python -m alembic upgrade head`
8. Start the API: `uvicorn app.main:app --reload`

## Database Migrations

- Apply pending migrations: `python -m alembic upgrade head`
- Check current revision: `python -m alembic current`
- Check schema consistency: `python -m alembic check`

## API Documentation

Once the server is running:

- API: http://127.0.0.1:8000
- Interactive documentation: http://127.0.0.1:8000/docs

## Main API Routes

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Health check |
| POST | `/api/v1/agents/` | Register an agent (admin) |
| GET | `/api/v1/agents/` | List agents (admin) |
| GET | `/api/v1/agents/{agent_id}` | Retrieve an agent (admin) |
| PATCH | `/api/v1/agents/{agent_id}/deactivate` | Deactivate an agent (admin) |
| PATCH | `/api/v1/agents/{agent_id}/scopes` | Update agent permissions (admin) |
| POST | `/api/v1/auth/challenge/{agent_id}` | Request an authentication challenge |
| POST | `/api/v1/auth/verify/{agent_id}` | Verify signature and issue JWT |
| GET | `/api/v1/protected/profile` | Retrieve authenticated profile |
| POST | `/api/v1/protected/execute` | Protected execution endpoint |
| GET | `/api/v1/audit/logs` | Retrieve own audit logs |
| GET | `/api/v1/audit/admin/logs` | Retrieve all audit logs (admin) |

Administrator endpoints require the `X-Admin-Key` header. Protected agent endpoints require a Bearer JWT.

## Authentication Flow

1. An administrator registers an agent with its Ed25519 public key.
2. The agent requests a one-time challenge.
3. The agent signs `agent_id:challenge` with its private key.
4. AgentTrust verifies the signature.
5. AgentTrust issues a JWT with server-assigned permission scopes.
6. The agent uses the JWT to access authorized endpoints.
7. A consumed challenge cannot be reused.

## Tests

Run the full test suite with: `python -m pytest -q`

## Security Notes

- AgentTrust does not store agent private keys.
- Challenges expire and can only be consumed once.
- Challenge consumption uses an atomic Redis transaction.
- Permissions are assigned by administrators.
- Inactive agents and tokens with revoked permissions are rejected.
- Audit logs do not store challenges, signatures, or access tokens.
- Administrator access uses a separate API key.

## Development Status

This project is under active development. SQLite is used for local development. Database migrations and production deployment hardening remain future work.
