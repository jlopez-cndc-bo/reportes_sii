"""index.html se revalida siempre; el resto (assets con hash) no se toca."""
import asyncio
from types import SimpleNamespace

from app.main import index_sin_cache


def _cabeceras(path):
    async def siguiente(_):
        return SimpleNamespace(headers={})
    req = SimpleNamespace(url=SimpleNamespace(path=path))
    return asyncio.run(index_sin_cache(req, siguiente)).headers


def test_index_sin_cache_y_assets_intactos():
    assert _cabeceras("/")["Cache-Control"] == "no-cache"
    assert _cabeceras("/index.html")["Cache-Control"] == "no-cache"
    assert "Cache-Control" not in _cabeceras("/assets/index-abc123.js")
