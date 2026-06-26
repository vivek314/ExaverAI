from collections.abc import Iterator
from contextlib import contextmanager

from langgraph.checkpoint.postgres import PostgresSaver

from app.config import settings


@contextmanager
def get_checkpointer() -> Iterator[PostgresSaver]:
    """Yield a PostgresSaver connected to Supabase Postgres.

    Raises ValueError if SUPABASE_DB_URL is not configured.
    Call .setup() on the yielded instance before first graph compilation.

    Usage:
        with get_checkpointer() as cp:
            cp.setup()
            graph = workflow.compile(checkpointer=cp)
    """
    if not settings.supabase_db_url:
        raise ValueError(
            "SUPABASE_DB_URL is not set. "
            "Add it to .env as a direct Postgres connection string."
        )
    with PostgresSaver.from_conn_string(settings.supabase_db_url) as saver:
        yield saver
