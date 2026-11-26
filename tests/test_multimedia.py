from io import BytesIO

from fastapi.testclient import TestClient
from PIL import Image

from jarvis import multimedia


def test_hugginggpt_stages_and_image_processing(monkeypatch):
    called = []
    async def fake_llm(stage, context):
        called.append((stage, context))
        return {
            "parse_task": '[{"task":"image-to-text"}]',
            "choose_model": '{"id":"pillow-image-stats"}',
            "response_results": "Muestra roja.",
        }[stage]
    monkeypatch.setattr(multimedia, "llm", fake_llm)
    picture = BytesIO()
    Image.new("RGB", (101, 51), (220, 10, 20)).save(picture, format="PNG")
    with TestClient(multimedia.app) as client:
        res = client.post("/hugginggpt", content=picture.getvalue(),
                          headers={"Content-Type": "application/octet-stream"})
        assert res.status_code == 200, res.text
        assert res.json()["result"]["dominant_rgb"] == [[220, 10, 20]]
        assert res.json()["result"]["width"] == 101
        assert "101 × 51" in res.json()["message"]
        assert "#DC0A14" in res.json()["message"]
        assert res.json()["interpretation"] is None
        assert res.json()["fallbacks"] == ["summary"]
        assert [stage for stage, _ in called] == ["parse_task", "choose_model", "response_results"]
        assert client.post("/hugginggpt", content=b"bad",
                           headers={"Content-Type": "application/octet-stream"}).status_code == 422
