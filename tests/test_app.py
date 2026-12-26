import asyncio

import httpx

from app.main import create_app


def test_preview_workspace(tmp_path):
    database = tmp_path / "data" / "test.db"
    app = create_app(database)

    async def check():
        async with app.router.lifespan_context(app):
            assert database.is_file()
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app), base_url="http://test"
            ) as client:
                for path, selected, hidden in [
                    ("/", "traceback", "incident"),
                    ("/?mode=incident", "incident", "traceback"),
                    ("/?mode=other", "traceback", "incident"),
                ]:
                    page = await client.get(path)
                    assert page.status_code == 200
                    assert f'?mode={selected}" aria-current="page"' in page.text
                    assert f'?mode={hidden}" aria-current="false"' in page.text
                    assert "Python traceback" in page.text and "Incident logs" in page.text
                    assert "Preview masking" in page.text and 'accept=".log"' in page.text
                    assert "<form" not in page.text
                for asset in ("css/app.css", "js/modes.js", "vendor/react.js", "vendor/react-dom.js"):
                    response = await client.get("/static/" + asset)
                    assert response.status_code == 200 and response.content
                assert (await client.post("/", content="fake example")).status_code == 405

    asyncio.run(check())
