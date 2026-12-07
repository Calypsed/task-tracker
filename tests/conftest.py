import os
import pytest
from alembic import command
from alembic.config import Config
from datetime import datetime, timezone
from typing import Any

FIXED_NOW = datetime(2025, 1, 2, 3, 45, 6, 789, tzinfo=timezone.utc)

@pytest.fixture(scope="session")
def migrate_test_database():
    old_url = os.environ["ALEMBIC_DATABASE_URL"]
    test_url = os.environ["TEST_DATABASE_URL"]

    try:
        os.environ["ALEMBIC_DATABASE_URL"] = test_url

        config = Config("alembic.ini")
        command.upgrade(config, "head")

    finally:
        os.environ["ALEMBIC_DATABASE_URL"] = old_url

class ControllableClock():
    def __init__(self, now: datetime):
        self.now = now

    def __call__(self) -> Any:
        return lambda: self.now

@pytest.fixture
def clock():
    return ControllableClock(FIXED_NOW)
