from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker


class Base(DeclarativeBase):
    pass


def configure_database(app, url):
    if not url:
        app.extensions["db_engine"] = None
        return
    kwargs = {"pool_pre_ping": True}
    if url.startswith("mysql"):
        kwargs["connect_args"] = {"connect_timeout": 2, "read_timeout": 2, "write_timeout": 2}
    engine = create_engine(url, **kwargs)
    if engine.dialect.name == "sqlite":

        @event.listens_for(engine, "connect")
        def enable_foreign_keys(connection, _):
            connection.execute("PRAGMA foreign_keys=ON")

    app.extensions["db_engine"] = engine
    app.extensions["db_sessions"] = sessionmaker(engine, expire_on_commit=False)
