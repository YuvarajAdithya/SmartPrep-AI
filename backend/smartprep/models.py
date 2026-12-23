"""Foundation tables only. Feature-specific schemas evolve with their owning stages."""

from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base


def new_id():
    return str(uuid4())


def now():
    return datetime.now(UTC).replace(tzinfo=None)  # UTC in MySQL DATETIME


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role IN ('student','admin')", name="ck_user_role"),
        UniqueConstraint("github_id", name="uq_user_github"),
        UniqueConstraint("recovery_hash", name="uq_user_recovery"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str | None] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(16), default="student")
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    display_name: Mapped[str | None] = mapped_column(String(80))
    github_id: Mapped[str | None] = mapped_column(String(32))
    recovery_hash: Mapped[str | None] = mapped_column(String(64))
    recovery_expires_at: Mapped[datetime | None] = mapped_column(DateTime)


class AuthSession(Base):
    __tablename__ = "auth_sessions"
    id_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    csrf_hash: Mapped[str] = mapped_column(String(64))
    expires_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime)
    idle_expires_at: Mapped[datetime | None] = mapped_column(DateTime)


class ContentSource(Base):
    __tablename__ = "content_sources"
    __table_args__ = (
        CheckConstraint("kind IN ('sheet','study_plan','tutorial')", name="ck_source_kind"),
        CheckConstraint(
            "rights_status IN ('link_only','licensed','original')", name="ck_source_rights"
        ),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    name: Mapped[str] = mapped_column(String(200))
    canonical_url: Mapped[str] = mapped_column(String(2048))
    kind: Mapped[str] = mapped_column(String(20))
    rights_status: Mapped[str] = mapped_column(String(20), default="link_only")
    rights_evidence: Mapped[str | None] = mapped_column(Text)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime)


class Problem(Base):
    __tablename__ = "problems"
    __table_args__ = (
        CheckConstraint("mode IN ('verified','ai_practice')", name="ck_problem_mode"),
        CheckConstraint("hosting IN ('external','internal')", name="ck_problem_hosting"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    source_id: Mapped[str | None] = mapped_column(ForeignKey("content_sources.id"))
    title: Mapped[str] = mapped_column(String(200))
    mode: Mapped[str] = mapped_column(String(20))
    hosting: Mapped[str] = mapped_column(String(16))
    original_url: Mapped[str | None] = mapped_column(String(2048))
    topic: Mapped[str] = mapped_column(String(100))
    difficulty: Mapped[str] = mapped_column(String(20))
    sheet_position: Mapped[int | None] = mapped_column(Integer)


class ProblemVersion(Base):
    __tablename__ = "problem_versions"
    __table_args__ = (
        UniqueConstraint("problem_id", "version", name="uq_problem_version"),
        CheckConstraint("version > 0", name="ck_positive_version"),
        CheckConstraint(
            "approval IN ('draft','validated','approved','rejected')", name="ck_version_approval"
        ),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    problem_id: Mapped[str] = mapped_column(ForeignKey("problems.id"))
    version: Mapped[int] = mapped_column(Integer)
    statement: Mapped[str | None] = mapped_column(Text)
    content_hash: Mapped[str] = mapped_column(String(64))
    # Store only an opaque reference; hidden tests belong to the judge boundary.
    judge_bundle_ref: Mapped[str | None] = mapped_column(String(200))
    approval: Mapped[str] = mapped_column(String(16), default="draft")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class ExternalProgress(Base):
    __tablename__ = "external_progress"
    __table_args__ = (
        CheckConstraint("status IN ('attempted','self_reported')", name="ck_external_status"),
    )
    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    version_id: Mapped[str] = mapped_column(ForeignKey("problem_versions.id"), primary_key=True)
    status: Mapped[str] = mapped_column(String(24))
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class Submission(Base):
    __tablename__ = "submissions"
    __table_args__ = (
        UniqueConstraint("user_id", "idempotency_key", name="uq_submission_request"),
        CheckConstraint("language IN ('python','cpp','java')", name="ck_submission_language"),
        CheckConstraint(
            "state IN ('queued','running','completed','failed','cancelled')",
            name="ck_submission_state",
        ),
        CheckConstraint(
            "verdict IS NULL OR verdict IN ('accepted','wrong_answer','compilation_error',"
            "'runtime_error','time_limit','memory_limit','output_limit')",
            name="ck_submission_verdict",
        ),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    problem_version_id: Mapped[str] = mapped_column(ForeignKey("problem_versions.id"))
    idempotency_key: Mapped[str] = mapped_column(String(64))
    language: Mapped[str] = mapped_column(String(16))
    state: Mapped[str] = mapped_column(String(16), default="queued")
    verdict: Mapped[str | None] = mapped_column(String(32))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class JudgeJob(Base):
    __tablename__ = "judge_jobs"
    __table_args__ = (
        CheckConstraint("attempts >= 0 AND attempts <= 2", name="ck_judge_attempts"),
        CheckConstraint(
            "(lease_hash IS NULL AND lease_until IS NULL) OR "
            "(lease_hash IS NOT NULL AND lease_until IS NOT NULL)",
            name="ck_judge_lease_pair",
        ),
    )
    submission_id: Mapped[str] = mapped_column(
        ForeignKey("submissions.id", ondelete="CASCADE"), primary_key=True
    )
    source: Mapped[str] = mapped_column(Text)
    samples_only: Mapped[bool] = mapped_column(Boolean)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    lease_hash: Mapped[str | None] = mapped_column(String(64))
    lease_until: Mapped[datetime | None] = mapped_column(DateTime)
    outcome: Mapped[str | None] = mapped_column(String(24))
    bundle_digest: Mapped[str | None] = mapped_column(String(64), index=True)
    result: Mapped[dict | None] = mapped_column(JSON(none_as_null=True))


class LearningConsent(Base):
    __tablename__ = "learning_consents"
    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    personalized_analysis: Mapped[bool] = mapped_column(Boolean, default=False)
    teaching_style: Mapped[str] = mapped_column(
        String(16), default="guided", server_default="guided"
    )
    reset_at: Mapped[datetime | None] = mapped_column(DateTime)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class StudentOnboarding(Base):
    __tablename__ = "student_onboarding"
    __table_args__ = (
        CheckConstraint("language IN ('python','cpp','java')", name="ck_onboarding_language"),
        CheckConstraint("goal IN ('fundamentals','dsa','interviews')", name="ck_onboarding_goal"),
        CheckConstraint("experience IN ('new','some','regular')", name="ck_onboarding_experience"),
    )
    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    language: Mapped[str] = mapped_column(String(12))
    goal: Mapped[str] = mapped_column(String(20))
    experience: Mapped[str] = mapped_column(String(20))
    assessment_id: Mapped[str] = mapped_column(String(36), default=new_id)
    question_version: Mapped[str] = mapped_column(String(20))
    result: Mapped[dict | None] = mapped_column(JSON(none_as_null=True))


class CurriculumProgress(Base):
    __tablename__ = "curriculum_progress"
    __table_args__ = (
        CheckConstraint("language IN ('python','cpp','java')", name="ck_curriculum_language"),
        CheckConstraint("best_correct >= 0", name="ck_curriculum_score"),
    )
    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    language: Mapped[str] = mapped_column(String(12), primary_key=True)
    lesson_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    content_version: Mapped[str] = mapped_column(String(24), primary_key=True)
    best_correct: Mapped[int] = mapped_column(Integer)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime)


class WorkspaceDraft(Base):
    __tablename__ = "workspace_drafts"
    __table_args__ = (
        CheckConstraint("revision >= 1", name="ck_workspace_revision"),
        CheckConstraint("language IN ('python','cpp','java')", name="ck_workspace_language"),
    )
    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    exercise: Mapped[str] = mapped_column(String(32), primary_key=True)
    language: Mapped[str] = mapped_column(String(12), primary_key=True)
    code: Mapped[str] = mapped_column(Text)
    revision: Mapped[int] = mapped_column(Integer)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class LearningEvent(Base):
    __tablename__ = "learning_events"
    __table_args__ = (
        UniqueConstraint("user_id", "dedupe_key", name="uq_learning_event"),
        CheckConstraint("origin IN ('judge','student','ai')", name="ck_event_origin"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    submission_id: Mapped[str | None] = mapped_column(
        ForeignKey("submissions.id", ondelete="SET NULL")
    )
    dedupe_key: Mapped[str] = mapped_column(String(100))
    kind: Mapped[str] = mapped_column(String(64))
    origin: Mapped[str] = mapped_column(String(16))
    payload: Mapped[dict] = mapped_column(JSON)
    occurred_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class SkillEstimate(Base):
    __tablename__ = "skill_estimates"
    __table_args__ = (
        CheckConstraint("score >= 0 AND score <= 100", name="ck_skill_score"),
        CheckConstraint("evidence_count >= 0", name="ck_skill_evidence_count"),
    )
    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    skill_key: Mapped[str] = mapped_column(String(100), primary_key=True)
    score: Mapped[int] = mapped_column(Integer)
    evidence_count: Mapped[int] = mapped_column(Integer, default=0)
    algorithm_version: Mapped[str] = mapped_column(String(32))
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class PracticeExercise(Base):
    __tablename__ = "practice_exercises"
    __table_args__ = (CheckConstraint("origin IN ('ai','fallback')", name="ck_practice_origin"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    origin: Mapped[str] = mapped_column(String(16))
    fallback_reason: Mapped[str | None] = mapped_column(String(32))
    model: Mapped[str | None] = mapped_column(String(128))
    content: Mapped[dict] = mapped_column(JSON)
    content_hash: Mapped[str] = mapped_column(String(64))
    selection_reason: Mapped[str] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class PracticeAttempt(Base):
    __tablename__ = "practice_attempts"
    submission_id: Mapped[str] = mapped_column(
        ForeignKey("submissions.id", ondelete="CASCADE"), primary_key=True
    )
    practice_id: Mapped[str] = mapped_column(
        ForeignKey("practice_exercises.id", ondelete="CASCADE"), index=True
    )
