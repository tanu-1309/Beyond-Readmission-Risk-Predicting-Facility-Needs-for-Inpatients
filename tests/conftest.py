import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "code"))
sys.path.insert(0, str(ROOT / "code" / "postacute"))


@pytest.fixture(autouse=True)
def isolated_app(request, tmp_path):
    """Never touch the real account database; model tests run without sign-in."""
    if request.module.__name__ == "test_all":
        yield
        return
    import app as A
    before = dict(DESK_DB=A.app.config["DESK_DB"], AUTH_REQUIRED=A.app.config["AUTH_REQUIRED"])
    A.app.config.update(DESK_DB=str(tmp_path / "desk.db"), AUTH_REQUIRED=request.module.__name__ == "test_accounts")
    yield
    A.app.config.update(before)
