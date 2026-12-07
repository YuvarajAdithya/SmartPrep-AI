CREATE TABLE alembic_version (
    version_num VARCHAR(32) NOT NULL,
    CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
);

-- Running upgrade  -> 0001_foundation

CREATE TABLE content_sources (
    id VARCHAR(36) NOT NULL,
    name VARCHAR(200) NOT NULL,
    canonical_url VARCHAR(2048) NOT NULL,
    kind VARCHAR(20) NOT NULL,
    rights_status VARCHAR(20) NOT NULL,
    rights_evidence TEXT,
    verified_at DATETIME,
    PRIMARY KEY (id),
    CONSTRAINT ck_source_kind CHECK (kind IN ('sheet','study_plan','tutorial')),
    CONSTRAINT ck_source_rights CHECK (rights_status IN ('link_only','licensed','original'))
);

CREATE TABLE users (
    id VARCHAR(36) NOT NULL,
    email VARCHAR(254) NOT NULL,
    password_hash VARCHAR(255),
    `role` VARCHAR(16) NOT NULL,
    active BOOL NOT NULL,
    created_at DATETIME NOT NULL,
    PRIMARY KEY (id),
    CONSTRAINT ck_user_role CHECK (role IN ('student','admin')),
    UNIQUE (email)
);

CREATE TABLE auth_sessions (
    id_hash VARCHAR(64) NOT NULL,
    user_id VARCHAR(36) NOT NULL,
    csrf_hash VARCHAR(64) NOT NULL,
    expires_at DATETIME NOT NULL,
    revoked_at DATETIME,
    PRIMARY KEY (id_hash),
    FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_auth_sessions_expires_at ON auth_sessions (expires_at);

CREATE INDEX ix_auth_sessions_user_id ON auth_sessions (user_id);

CREATE TABLE learning_consents (
    user_id VARCHAR(36) NOT NULL,
    personalized_analysis BOOL NOT NULL,
    updated_at DATETIME NOT NULL,
    PRIMARY KEY (user_id),
    FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE TABLE problems (
    id VARCHAR(36) NOT NULL,
    source_id VARCHAR(36),
    title VARCHAR(200) NOT NULL,
    mode VARCHAR(20) NOT NULL,
    hosting VARCHAR(16) NOT NULL,
    original_url VARCHAR(2048),
    topic VARCHAR(100) NOT NULL,
    difficulty VARCHAR(20) NOT NULL,
    sheet_position INTEGER,
    PRIMARY KEY (id),
    CONSTRAINT ck_problem_hosting CHECK (hosting IN ('external','internal')),
    CONSTRAINT ck_problem_mode CHECK (mode IN ('verified','ai_practice')),
    FOREIGN KEY(source_id) REFERENCES content_sources (id)
);

CREATE TABLE skill_estimates (
    user_id VARCHAR(36) NOT NULL,
    skill_key VARCHAR(100) NOT NULL,
    score INTEGER NOT NULL,
    evidence_count INTEGER NOT NULL,
    algorithm_version VARCHAR(32) NOT NULL,
    updated_at DATETIME NOT NULL,
    PRIMARY KEY (user_id, skill_key),
    CONSTRAINT ck_skill_evidence_count CHECK (evidence_count >= 0),
    CONSTRAINT ck_skill_score CHECK (score >= 0 AND score <= 100),
    FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE TABLE problem_versions (
    id VARCHAR(36) NOT NULL,
    problem_id VARCHAR(36) NOT NULL,
    version INTEGER NOT NULL,
    statement TEXT,
    content_hash VARCHAR(64) NOT NULL,
    judge_bundle_ref VARCHAR(200),
    approval VARCHAR(16) NOT NULL,
    created_at DATETIME NOT NULL,
    PRIMARY KEY (id),
    CONSTRAINT ck_version_approval CHECK (approval IN ('draft','validated','approved','rejected')),
    CONSTRAINT ck_positive_version CHECK (version > 0),
    FOREIGN KEY(problem_id) REFERENCES problems (id),
    CONSTRAINT uq_problem_version UNIQUE (problem_id, version)
);

CREATE TABLE submissions (
    id VARCHAR(36) NOT NULL,
    user_id VARCHAR(36) NOT NULL,
    problem_version_id VARCHAR(36) NOT NULL,
    idempotency_key VARCHAR(64) NOT NULL,
    language VARCHAR(16) NOT NULL,
    state VARCHAR(16) NOT NULL,
    verdict VARCHAR(32),
    created_at DATETIME NOT NULL,
    PRIMARY KEY (id),
    CONSTRAINT ck_submission_language CHECK (language IN ('python','cpp','java')),
    CONSTRAINT ck_submission_state CHECK (state IN ('queued','running','completed','failed','cancelled')),
    CONSTRAINT ck_submission_verdict CHECK (verdict IS NULL OR verdict IN ('accepted','wrong_answer','compilation_error','runtime_error','time_limit','memory_limit','output_limit')),
    FOREIGN KEY(problem_version_id) REFERENCES problem_versions (id),
    FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE,
    CONSTRAINT uq_submission_request UNIQUE (user_id, idempotency_key)
);

CREATE INDEX ix_submissions_user_id ON submissions (user_id);

CREATE TABLE learning_events (
    id VARCHAR(36) NOT NULL,
    user_id VARCHAR(36) NOT NULL,
    submission_id VARCHAR(36),
    dedupe_key VARCHAR(100) NOT NULL,
    kind VARCHAR(64) NOT NULL,
    origin VARCHAR(16) NOT NULL,
    payload JSON NOT NULL,
    occurred_at DATETIME NOT NULL,
    PRIMARY KEY (id),
    CONSTRAINT ck_event_origin CHECK (origin IN ('judge','student','ai')),
    FOREIGN KEY(submission_id) REFERENCES submissions (id) ON DELETE SET NULL,
    FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE,
    CONSTRAINT uq_learning_event UNIQUE (user_id, dedupe_key)
);

CREATE INDEX ix_learning_events_user_id ON learning_events (user_id);

INSERT INTO alembic_version (version_num) VALUES ('0001_foundation');
