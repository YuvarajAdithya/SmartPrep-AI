from sqlalchemy import create_engine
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
    app.extensions["db_engine"] = engine
    app.extensions["db_sessions"] = sessionmaker(engine, expire_on_commit=False)
