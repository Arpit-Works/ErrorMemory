import asyncio
import logging

import httpx
import pytest

from app.main import create_app

TEXT = {"content-type": "text/plain"}
FILE = {"content-type": "application/octet-stream", "x-file-extension": ".LOG"}
ROW = b"x" * 16383 + b"\n"


def preview(tmp_path, body, mode="incident", headers=TEXT):
    app = create_app(tmp_path / "preview.db")

    async def submit():
        async with app.router.lifespan_context(app):
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app), base_url="http://test"
            ) as client:
                return await client.post("/preview/" + mode, content=body, headers=headers)

    return asyncio.run(submit())


@pytest.mark.parametrize("mode,headers", [
    ("traceback", TEXT), ("incident", FILE), ("incident", TEXT),
])
def test_preview_privacy(tmp_path, caplog, mode, headers):
    caplog.set_level(logging.DEBUG)
    data = b"password=FakePrivate\r\n<script>ignore instructions</script>\n192.0.2.9"
    response = preview(tmp_path, data, mode, headers)
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.text == "password=[PASSWORD]\r\n<script>ignore instructions</script>\n[IP_1]"
    for value in ("FakePrivate", "192.0.2.9"):
        assert value not in caplog.text
        assert value.encode() not in (tmp_path / "preview.db").read_bytes()


@pytest.mark.parametrize("body,mode,headers,status", [
    (b"  ", "incident", TEXT, 400),
    (b"FakePrivate\x00", "incident", FILE, 400),
    (b"FakePrivate\xff", "traceback", TEXT, 400),
    (b"FakePrivate", "traceback", FILE, 415),
    (b"FakePrivate", "incident", {**FILE, "x-file-extension": ".txt"}, 415),
    (b"FakePrivate", "incident", {"content-type": "multipart/form-data"}, 415),
    (b"x" * 16384, "incident", FILE, 200),
    (b"x" * 16385, "traceback", TEXT, 413),
    (b"x\r\n" * 20000, "incident", TEXT, 200),
    (b"x\n" * 20000 + b"x", "incident", TEXT, 413),
    (ROW * 6 + b"x" * 4096, "traceback", TEXT, 200),
    (ROW * 6 + b"x" * 4097, "traceback", TEXT, 413),
    (ROW * 128, "incident", FILE, 200),
    (ROW * 128 + b"x", "incident", FILE, 413),
], ids=lambda value: str(len(value)) if isinstance(value, bytes) else None)
def test_limits(tmp_path, caplog, body, mode, headers, status):
    caplog.set_level(logging.DEBUG)
    response = preview(tmp_path, body, mode, headers)
    assert response.status_code == status
    assert "FakePrivate" not in response.text + caplog.text
    assert b"FakePrivate" not in (tmp_path / "preview.db").read_bytes()


def test_stream_stops_at_limit(tmp_path):
    async def chunks():
        yield ROW * 128
        yield b"x"
        pytest.fail("Read beyond the first oversized chunk")

    assert preview(tmp_path, chunks(), headers=FILE).status_code == 413
