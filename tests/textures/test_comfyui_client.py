import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from planetgen.textures.comfyui_client import ComfyUIClient, WorkflowResult


def test_workflow_result_creation():
    result = WorkflowResult(
        prompt_id="abc-123",
        images={"output": ["/path/to/image.png"]},
        success=True,
    )
    assert result.prompt_id == "abc-123"
    assert result.success is True


@pytest.mark.asyncio
async def test_submit_workflow():
    client = ComfyUIClient(base_url="http://localhost:8188")

    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"prompt_id": "test-id-123"}

    with patch("httpx.AsyncClient.post", return_value=mock_response):
        prompt_id = await client.submit_workflow({"prompt": {"1": {"class_type": "KSampler"}}})

    assert prompt_id == "test-id-123"


@pytest.mark.asyncio
async def test_get_status_completed():
    client = ComfyUIClient(base_url="http://localhost:8188")

    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "test-id": {
            "status": {"completed": True},
            "outputs": {
                "9": {"images": [{"filename": "output_00001_.png", "subfolder": "", "type": "output"}]}
            },
        }
    }

    with patch("httpx.AsyncClient.get", return_value=mock_response):
        result = await client.get_result("test-id")

    assert result.success is True
    assert len(result.images) > 0


@pytest.mark.asyncio
async def test_download_image(tmp_path):
    client = ComfyUIClient(base_url="http://localhost:8188")

    # Create fake PNG data
    fake_png = b"\x89PNG\r\n\x1a\n" + b"\x00" * 100

    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.content = fake_png

    out_path = tmp_path / "test_output.png"

    with patch("httpx.AsyncClient.get", return_value=mock_response):
        await client.download_image("output_00001_.png", "", out_path)

    assert out_path.exists()
    assert out_path.read_bytes() == fake_png
