import json
from collections.abc import AsyncIterator
from typing import Any

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db.engine import make_engine, make_sessions
from app.notify import sending
from app.notify.messages import KINDS
from app.settings import get_settings
from tests.notify.kinds import TEST_KINDS
from tests.support.servers import Recorder


@pytest.fixture(autouse=True)
def test_kinds(monkeypatch: pytest.MonkeyPatch) -> None:
    for name, kind in TEST_KINDS.items():
        monkeypatch.setitem(KINDS, name, kind)


@pytest.fixture
async def sessions() -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    engine = make_engine(get_settings().database_url.get_secret_value())
    yield make_sessions(engine)
    await engine.dispose()


class Postmark:
    """Stands in for Postmark, and can be told to refuse."""

    PATH = "/postmark/email"

    def __init__(self, recorder: Recorder) -> None:
        self.recorder = recorder
        self.accept()

    def accept(self) -> None:
        self.answer(200, '{"ErrorCode": 0, "Message": "OK"}')

    def answer(self, status: int, text: str) -> None:
        self.recorder.answers[self.PATH] = (status, text)

    @property
    def messages(self) -> list[dict[str, Any]]:
        """Every message asked for, sent or refused."""
        return [
            json.loads(body)
            for _, path, body in self.recorder.requests
            if path == self.PATH
        ]


@pytest.fixture
def postmark(recorder: Recorder, monkeypatch: pytest.MonkeyPatch) -> Postmark:
    settings = get_settings().model_copy(
        update={"local_services_url": f"http://{recorder.address}"}
    )
    monkeypatch.setattr(sending, "get_settings", lambda: settings)
    return Postmark(recorder)
