"""Account maintenance commands for the trusted local operator."""

import logging
import secrets
from datetime import timedelta

import click
from sqlalchemy import delete, or_, select

from .accounts import normalize_email
from .auth import digest, lock_account, revoke_sessions
from .models import AuthSession, now


def register_commands(app):
    def sessions():
        factory = app.extensions.get("db_sessions")
        if factory is None:
            raise click.ClickException("Database is unavailable")
        return factory

    def load_account(db, email):
        account = lock_account(db, email=normalize_email(email))
        if account is None or not account.active:
            raise click.ClickException("No active account with that address")
        return account

    @app.cli.command("promote-admin")
    @click.argument("email")
    def promote_admin(email):
        with sessions().begin() as db:
            account = load_account(db, email)
            account.role = "admin"
            revoke_sessions(db, account.id)
            user_id = account.id
        audit("promote_admin", user_id)
        click.echo("Admin assigned. Sign in again.")

    @app.cli.command("issue-recovery")
    @click.argument("email")
    def issue_recovery(email):
        code = secrets.token_urlsafe(32)
        with sessions().begin() as db:
            account = load_account(db, email)
            account.recovery_hash = digest(code)
            account.recovery_expires_at = now() + timedelta(minutes=15)
            user_id = account.id
        audit("issue_recovery", user_id)
        click.echo(code)

    @app.cli.command("prune-sessions")
    def prune_sessions():
        with sessions().begin() as db:
            count = remove_stale_sessions(db)
        click.echo(f"Removed {count} expired or revoked sessions.")


def remove_stale_sessions(db):
    moment = now()
    stale = or_(
        AuthSession.expires_at <= moment,
        AuthSession.idle_expires_at <= moment,
        AuthSession.revoked_at.is_not(None),
    )
    ids = list(db.scalars(select(AuthSession.id_hash).where(stale).limit(1000)))
    if not ids:
        return 0
    return db.execute(delete(AuthSession).where(AuthSession.id_hash.in_(ids), stale)).rowcount


def audit(action, user_id):
    logging.getLogger(__name__).warning("operator action=%s user_id=%s", action, user_id)
