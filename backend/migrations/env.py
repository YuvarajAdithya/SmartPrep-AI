import os

from alembic import context
from sqlalchemy import create_engine, pool

from smartprep import models  # noqa: F401
from smartprep.db import Base

url = os.environ.get("DATABASE_URL")
if not url:
    raise RuntimeError("DATABASE_URL is required; no silent database fallback")

if context.is_offline_mode():
    context.configure(url=url, target_metadata=Base.metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    engine = create_engine(url, poolclass=pool.NullPool)
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=Base.metadata, compare_type=True)
        with context.begin_transaction():
            context.run_migrations()
