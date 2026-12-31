from app import ping


def test_ping() -> None:
    assert ping() == "ok"
