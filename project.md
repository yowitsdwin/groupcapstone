# Capstone Group Matcher (Production-Ready System Specification)

An automated, highly concurrent, empathetic web platform designed to facilitate team formation and track selection for 4th-year IT students. The system ensures that all students—including solo, introverted, or unaligned individuals—can securely self-organize into 5-member capstone teams aligned with one of the 17 United Nations Sustainable Development Goals (SDGs).

---

# 1. System Topology & Architecture Blueprint

```text
[ Vercel (Frontend SPA) ]
       │
       ▼ (HTTPS)
[ Amazon API Gateway ]
       │
       ├──► [ Global Ingress Throttling ]
       │        └── Drops requests exceeding 5 req/sec/IP
       │
       ▼ (JWT Validation via Cognito JWKS)
[ AWS ECS Fargate (FastAPI Container) ]
       │
       ▼ (PostgreSQL Connection Pooling)
[ Supabase (Managed PostgreSQL) ]
```

## Infrastructure Layer Requirements

### Edge Layer

- **Amazon API Gateway (HTTP API)** acts as the ingress controller.
- Enforces **5 requests per second per IP address**.
- Requests exceeding the limit are rejected immediately with:

```http
HTTP 429 Too Many Requests
```

### Identity Layer

- **Amazon Cognito User Pools**
- Google OAuth2 Federation
- API Gateway JWT Authorizer validates:

```
Authorization: Bearer <JWT>
```

using Cognito JWKS before forwarding requests to FastAPI.

### Compute Layer

- **AWS ECS Fargate**
- Python **3.11+**
- **FastAPI**
- ASGI Server:
  - `uvicorn`
  - or `gunicorn` with `uvicorn.workers.UvicornWorker`
- Task autoscaling triggers upon reaching high CPU/Memory thresholds or concurrent connection limits.

### Persistence Layer

- **Supabase (Managed PostgreSQL)**
- Serverless PostgreSQL
- Accessible via connection pooling (port 6543)
- Handles concurrent connections safely from ECS Fargate tasks.

---

# 2. Relational Database Schema

```sql
-- Extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Enum Types
CREATE TYPE lobby_status AS ENUM (
    'active',
    'locked',
    'completed'
);

-----------------------------------------------------
-- USERS
-----------------------------------------------------

CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),

    cognito_sub VARCHAR(255) UNIQUE NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,

    username VARCHAR(50) UNIQUE NOT NULL,
    display_name VARCHAR(100) NOT NULL,

    social_link TEXT NOT NULL,

    lobby_id UUID,

    is_locked_in BOOLEAN NOT NULL DEFAULT FALSE,

    last_login TIMESTAMP WITH TIME ZONE
        NOT NULL DEFAULT CURRENT_TIMESTAMP,

    created_at TIMESTAMP WITH TIME ZONE
        NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-----------------------------------------------------
-- LOBBIES
-----------------------------------------------------

CREATE TABLE lobbies (

    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),

    host_id UUID UNIQUE NOT NULL
        REFERENCES users(id)
        ON DELETE CASCADE,

    sdg_track INT NOT NULL
        CHECK (sdg_track BETWEEN 1 AND 17),

    status lobby_status NOT NULL
        DEFAULT 'active',

    track_updated_at TIMESTAMP WITH TIME ZONE
        NOT NULL DEFAULT CURRENT_TIMESTAMP,

    created_at TIMESTAMP WITH TIME ZONE
        NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-----------------------------------------------------
-- FOREIGN KEY
-----------------------------------------------------

ALTER TABLE users
ADD CONSTRAINT fk_user_lobby
FOREIGN KEY (lobby_id)
REFERENCES lobbies(id)
ON DELETE SET NULL;

-----------------------------------------------------
-- INDEXES
-----------------------------------------------------

CREATE INDEX idx_lobbies_status_sdg
ON lobbies(status, sdg_track)
WHERE status='active';

CREATE INDEX idx_users_lobby_id
ON users(lobby_id)
WHERE lobby_id IS NOT NULL;

CREATE INDEX idx_users_last_login
ON users(last_login);
```

---

# 3. Core System Flows

## Flow A — Registration & Authentication

1. User signs in with Google via Cognito.
2. Cognito returns JWT tokens.
3. Client includes the JWT in every request.
4. API validates JWT.
5. If no user exists for the JWT `sub`, return:

```json
{
  "registration_required": true
}
```

with

```http
403 Forbidden
```

6. User completes profile registration:

```
POST /api/v1/users/register
```

Required fields:

- username
- display_name
- social_link

---

## Flow B — Atomic Lobby Join (Race Condition Safe)

Joining a lobby is executed entirely inside one database transaction.

```sql
BEGIN;

SELECT status
FROM lobbies
WHERE id = :target_lobby
FOR UPDATE;

SELECT COUNT(*)
FROM users
WHERE lobby_id = :target_lobby;

-- If lobby has available space

UPDATE users
SET
    lobby_id = :target_lobby,
    is_locked_in = FALSE
WHERE id = :current_user;

COMMIT;
```

Otherwise:

```sql
ROLLBACK;
```

Return:

```http
400 Bad Request
```

```json
{
  "detail": "LOBBY_FULL_OR_INACTIVE"
}
```

---

## Flow C — Team Lock-In

```text
Join Lobby
      │
      ▼
Lobby reaches 5 members
      │
      ▼
Hidden from Public Search
      │
      ▼
Each member clicks Lock-In
      │
      ▼
All members locked?
      │
 ┌────┴─────┐
 │          │
Yes         No
 │          │
 ▼          ▼
Host      Finalize Disabled
Can Finalize
 │
 ▼
Lobby Status = completed
```

---

## Track Change Cooldown

Endpoint:

```
PATCH /api/v1/lobbies/track
```

Constraint:

```
NOW() - track_updated_at >= 3 minutes
```

Otherwise return:

```http
429 Too Many Requests
```

along with remaining cooldown time.

---

## Leave / Kick Behavior

When a member leaves or is removed:

```
POST /api/v1/lobbies/leave
```

or

```
POST /api/v1/lobbies/kick
```

The system resets:

```text
lobby_id = NULL
is_locked_in = FALSE
```

If membership falls below five:

- Lobby status becomes **active**
- Lobby becomes publicly searchable again.

---

# 4. REST API Specification

## GET /api/v1/lobbies

### Purpose

Retrieve active public lobbies.

### Query Parameters

| Parameter | Type | Required |
|-----------|------|----------|
| sdg_track | Integer (1–17) | No |
| lobby_id | UUID | No |

### Example Response

```json
[
  {
    "lobby_id": "9b1deb4d-3b7d-4bad-9bdd-2b0d7b3dcb6d",
    "host_name": "Aldwin Tumulak",
    "sdg_track": 4,
    "current_member_count": 3,
    "slots_remaining": 2,
    "created_at": "2026-07-04T13:24:01Z"
  }
]
```

---

## POST /api/v1/lobbies/join

### Request

```json
{
  "lobby_id": "9b1deb4d-3b7d-4bad-9bdd-2b0d7b3dcb6d"
}
```

### Responses

#### Success

```http
200 OK
```

```json
{
  "status": "joined",
  "lobby_id": "..."
}
```

---

#### Lobby Full

```http
400 Bad Request
```

```json
{
  "detail": "LOBBY_FULL_OR_INACTIVE"
}
```

---

#### Already in Lobby

```http
409 Conflict
```

```json
{
  "detail": "USER_ALREADY_IN_A_LOBBY"
}
```

---

# 5. High-Load Resilience

## Client Polling Jitter

Instead of synchronized polling every 10 seconds, clients randomize their request interval.

```javascript
const nextDelay =
    10000 + (Math.random() * 3000 - 1500);
```

Result:

- Minimum: **8.5 seconds**
- Maximum: **11.5 seconds**

This distributes client requests evenly and avoids thundering herd spikes.

---

## Lazy Eviction Strategy

When listing lobbies, hosts inactive for more than 48 hours are automatically excluded.

```sql
SELECT l.*
FROM lobbies l
JOIN users u
ON l.host_id = u.id
WHERE
    u.last_login >= NOW() - INTERVAL '2 days'
    AND l.status='active';
```

A lightweight daily cleanup task removes orphaned records.

---

# 6. Load Testing Blueprint (k6)

## Scenario 1 — Sustained Capacity

Goal:

- 420 concurrent virtual users
- Ramp-up: 60 seconds
- Maintain load for 10 minutes
- Target:

```
0%
HTTP 500 errors
```

---

## Scenario 2 — API Gateway Rate Limiting

Single client sends:

```
15 requests
within
1 second
```

Expected result:

| Result | Count |
|---------|------:|
| HTTP 200 | 5 |
| HTTP 429 | 10 |

---

## Scenario 3 — Atomic Join Race Test

Setup:

- Lobby has exactly **1 remaining slot**.
- Launch **50 simultaneous join requests**.

Expected outcome:

| Result | Count |
|---------|------:|
| HTTP 200 | 1 |
| HTTP 400 | 49 |

This validates that row-level locking prevents over-allocation under high concurrency.

---

# Production Goals

- Secure authentication via Amazon Cognito
- Fully asynchronous FastAPI backend
- Horizontal autoscaling with AWS ECS Fargate
- Serverless PostgreSQL ACID-compliant transactions via Supabase
- Race-condition-safe lobby management
- Automatic inactivity cleanup
- API Gateway edge throttling
- Optimized client polling with jitter
- Scalable to at least **420 concurrent active users**
- Zero application-level HTTP 500 errors during target load testing
