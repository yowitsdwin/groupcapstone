-- ============================================================
-- Capstone Group Matcher — Initial Database Schema
-- Migration: 001_initial_schema.sql
-- ============================================================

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
