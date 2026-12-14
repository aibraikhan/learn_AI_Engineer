-- 0002: Users, Permission-based RBAC (5 roles x 18 permissions), and Cohorts (ABAC)
CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    email TEXT UNIQUE NOT NULL,
    display_name TEXT NOT NULL,
    password_hash TEXT NOT NULL DEFAULT '',
    password_salt TEXT NOT NULL DEFAULT '',
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS roles (
    id TEXT PRIMARY KEY,
    slug TEXT UNIQUE NOT NULL,
    description TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS permissions (
    id TEXT PRIMARY KEY,
    code TEXT UNIQUE NOT NULL,
    description TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS role_permissions (
    role_id TEXT NOT NULL REFERENCES roles(id) ON DELETE CASCADE,
    permission_id TEXT NOT NULL REFERENCES permissions(id) ON DELETE CASCADE,
    PRIMARY KEY (role_id, permission_id)
);

CREATE TABLE IF NOT EXISTS user_roles (
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role_id TEXT NOT NULL REFERENCES roles(id) ON DELETE CASCADE,
    PRIMARY KEY (user_id, role_id)
);

CREATE TABLE IF NOT EXISTS cohorts (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    mentor_user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS cohort_members (
    cohort_id TEXT NOT NULL REFERENCES cohorts(id) ON DELETE CASCADE,
    student_user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    PRIMARY KEY (cohort_id, student_user_id)
);

-- Seed 5 production roles
INSERT OR IGNORE INTO roles (id, slug, description) VALUES
    ('role-guest', 'guest', 'Read-only roadmap & M1-01 demo preview without execution rights'),
    ('role-student', 'student', 'Learner with isolated personal progress, sandbox quota, and BYOK AI'),
    ('role-mentor', 'mentor', 'Cohort reviewer with ABAC read/review access to assigned students'),
    ('role-content-author', 'content_author', 'Curriculum author without access to security audit or user roles'),
    ('role-admin', 'admin', 'Platform & security administrator with full RBAC and audit permissions');

-- Seed 18 granular permissions matching docs/RBAC_AND_SECURITY.md
INSERT OR IGNORE INTO permissions (id, code, description) VALUES
    ('perm-01', 'curriculum:read:public', 'Read roadmap M1-M15 and module metadata'),
    ('perm-02', 'lesson:read:content', 'Read full lesson theory, examples, and hints'),
    ('perm-03', 'sandbox:execute:self', 'Execute Python/SQL lessons in sandbox'),
    ('perm-04', 'progress:write:self', 'Save drafts, hints, XP, and FSRS reviews for self'),
    ('perm-05', 'notebook:manage:self', 'Read and update personal paper notebook entries'),
    ('perm-06', 'boss:verify:self', 'Run Boss project verification for self'),
    ('perm-07', 'ai:playground:use', 'Use AI Playground with Mock or personal BYOK key'),
    ('perm-08', 'ai:settings:manage_self', 'Configure personal AI engine and BYOK key'),
    ('perm-09', 'backup:export:self', 'Export HMAC-signed backup of personal progress'),
    ('perm-10', 'backup:import:self', 'Restore HMAC-signed backup into personal progress'),
    ('perm-11', 'progress:read:cohort', 'ABAC read progress of students assigned to actor cohort'),
    ('perm-12', 'boss:review:cohort', 'ABAC review Boss submissions of assigned cohort students'),
    ('perm-13', 'curriculum:draft:write', 'Create and update draft curriculum items'),
    ('perm-14', 'curriculum:publish', 'Publish verified curriculum changes'),
    ('perm-15', 'users:manage', 'Create/deactivate accounts and manage cohorts'),
    ('perm-16', 'roles:assign', 'Assign or revoke user roles'),
    ('perm-17', 'sessions:revoke:any', 'Emergency revoke active sessions across users'),
    ('perm-18', 'audit:read', 'Read and verify cryptographic audit_chain');

-- guest
INSERT OR IGNORE INTO role_permissions (role_id, permission_id) VALUES
    ('role-guest', 'perm-01');

-- student (perm-01..perm-10)
INSERT OR IGNORE INTO role_permissions (role_id, permission_id) VALUES
    ('role-student', 'perm-01'),
    ('role-student', 'perm-02'),
    ('role-student', 'perm-03'),
    ('role-student', 'perm-04'),
    ('role-student', 'perm-05'),
    ('role-student', 'perm-06'),
    ('role-student', 'perm-07'),
    ('role-student', 'perm-08'),
    ('role-student', 'perm-09'),
    ('role-student', 'perm-10');

-- mentor (perm-01..perm-09 + perm-11, perm-12; intentionally no backup:import:self, audit:read, or users:manage)
INSERT OR IGNORE INTO role_permissions (role_id, permission_id) VALUES
    ('role-mentor', 'perm-01'),
    ('role-mentor', 'perm-02'),
    ('role-mentor', 'perm-03'),
    ('role-mentor', 'perm-04'),
    ('role-mentor', 'perm-05'),
    ('role-mentor', 'perm-06'),
    ('role-mentor', 'perm-07'),
    ('role-mentor', 'perm-08'),
    ('role-mentor', 'perm-09'),
    ('role-mentor', 'perm-11'),
    ('role-mentor', 'perm-12');

-- content_author (perm-01..perm-09 + perm-13, perm-14; Separation of Duties: no audit:read, no users/roles)
INSERT OR IGNORE INTO role_permissions (role_id, permission_id) VALUES
    ('role-content-author', 'perm-01'),
    ('role-content-author', 'perm-02'),
    ('role-content-author', 'perm-03'),
    ('role-content-author', 'perm-04'),
    ('role-content-author', 'perm-05'),
    ('role-content-author', 'perm-06'),
    ('role-content-author', 'perm-07'),
    ('role-content-author', 'perm-08'),
    ('role-content-author', 'perm-09'),
    ('role-content-author', 'perm-13'),
    ('role-content-author', 'perm-14');

-- admin (all 18 permissions)
INSERT OR IGNORE INTO role_permissions (role_id, permission_id)
SELECT 'role-admin', id FROM permissions;

-- Seed default local-owner account (student + admin) for seamless single-owner local & password mode
INSERT OR IGNORE INTO users (id, email, display_name, password_hash, password_salt, is_active, created_at)
VALUES ('local-owner', 'owner@local.forge', 'Local Owner', '', '', 1, '2026-01-01T00:00:00+00:00');

INSERT OR IGNORE INTO user_roles (user_id, role_id) VALUES
    ('local-owner', 'role-student'),
    ('local-owner', 'role-admin');
