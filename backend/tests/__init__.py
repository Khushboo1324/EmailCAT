import os

os.environ.setdefault("EMAILCAT_ENVIRONMENT", "test")
os.environ.setdefault("EMAILCAT_DATABASE_URL", "sqlite+pysqlite:///:memory:")
