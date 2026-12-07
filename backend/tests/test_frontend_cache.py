"""index.html se revalida siempre; los assets con hash no se tocan."""
from fastapi.testclient import TestClient

from app.main import _DIST, app


def test_index_sin_cache_y_assets_intactos():
    if not _DIST.is_dir():
        return  # sin build del frontend no se sirve nada
    c = TestClient(app)
    assert c.get("/").headers["cache-control"] == "no-cache"
    assert c.get("/index.html").headers["cache-control"] == "no-cache"
    asset = next((_DIST / "assets").glob("*.js")).name
    assert c.get(f"/assets/{asset}").headers.get("cache-control") != "no-cache"
