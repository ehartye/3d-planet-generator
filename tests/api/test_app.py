"""Tests for the FastAPI REST endpoints (designer mode)."""
from __future__ import annotations

import pytest
from unittest.mock import patch, MagicMock

from fastapi.testclient import TestClient

from planetgen.api.app import app, get_manager
from planetgen.orchestration.job_manager import (
    PlanetJobManager,
    PlanetJob,
    JobStatus,
    AssetResult,
)


@pytest.fixture(autouse=True)
def _fresh_manager():
    """Replace the app-level manager with a fresh instance for every test.

    This ensures tests are fully isolated -- no leftover jobs from other tests.
    """
    manager = PlanetJobManager(use_celery=False)
    app.dependency_overrides[get_manager] = lambda: manager
    yield manager
    app.dependency_overrides.clear()


@pytest.fixture
def client():
    return TestClient(app)


# ---------------------------------------------------------------------------
# POST /planets
# ---------------------------------------------------------------------------


def test_create_planet(client):
    """POST /planets with seed 42 returns 200 and the correct seed."""
    resp = client.post("/planets", json={"seed": 42})
    assert resp.status_code == 200
    data = resp.json()
    assert data["seed"] == 42
    assert "status" in data
    assert "total_tasks" in data
    assert "completed_tasks" in data
    assert "progress" in data


def test_create_planet_custom_class(client):
    """POST /planets with a specific planet_class returns 200."""
    resp = client.post("/planets", json={"seed": 42, "planet_class": "volcanic"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["seed"] == 42


# ---------------------------------------------------------------------------
# GET /planets/{seed}
# ---------------------------------------------------------------------------


def test_get_planet_status(client):
    """After creating a planet, GET /planets/{seed} returns its status."""
    client.post("/planets", json={"seed": 42})
    resp = client.get("/planets/42")
    assert resp.status_code == 200
    data = resp.json()
    assert data["seed"] == 42
    assert data["status"] in {s.value for s in JobStatus}


def test_get_planet_not_found(client):
    """GET /planets/999 when no planet was created returns 404."""
    resp = client.get("/planets/999")
    assert resp.status_code == 404


# ---------------------------------------------------------------------------
# GET /planets/{seed}/assets
# ---------------------------------------------------------------------------


def test_list_assets(client):
    """After creating a planet, GET /planets/{seed}/assets returns a list."""
    client.post("/planets", json={"seed": 42})
    resp = client.get("/planets/42/assets")
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    # After enqueue_tasks, there should be asset results
    assert len(data) > 0
    # Each asset should have the expected keys
    for asset in data:
        assert "asset_id" in asset
        assert "category" in asset
        assert "success" in asset


def test_list_assets_not_found(client):
    """GET /planets/999/assets for a non-existent planet returns 404."""
    resp = client.get("/planets/999/assets")
    assert resp.status_code == 404


# ---------------------------------------------------------------------------
# POST /planets/{seed}/assets/{asset_id}/action
# ---------------------------------------------------------------------------


def test_asset_action_approve(client):
    """Approve action on an existing asset returns 200."""
    client.post("/planets", json={"seed": 42})
    assets_resp = client.get("/planets/42/assets")
    assets = assets_resp.json()
    assert len(assets) > 0, "Need at least one asset to test actions"

    asset_id = assets[0]["asset_id"]
    resp = client.post(
        f"/planets/42/assets/{asset_id}/action",
        json={"action": "approve"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["asset_id"] == asset_id
    assert data["action"] == "approve"
    assert data["success"] is True


def test_asset_action_invalid(client):
    """An invalid action string returns 400."""
    client.post("/planets", json={"seed": 42})
    assets_resp = client.get("/planets/42/assets")
    assets = assets_resp.json()
    assert len(assets) > 0, "Need at least one asset to test actions"

    asset_id = assets[0]["asset_id"]
    resp = client.post(
        f"/planets/42/assets/{asset_id}/action",
        json={"action": "invalid"},
    )
    assert resp.status_code == 400


# ---------------------------------------------------------------------------
# GET /planets/{seed}/preview
# ---------------------------------------------------------------------------


def test_preview_planet(client):
    """GET /planets/{seed}/preview returns task counts without generating."""
    resp = client.get("/planets/42/preview")
    assert resp.status_code == 200
    data = resp.json()
    assert data["seed"] == 42
    assert "counts" in data
    assert "total" in data
    assert isinstance(data["counts"], dict)
    assert data["total"] > 0


# ---------------------------------------------------------------------------
# App metadata
# ---------------------------------------------------------------------------


def test_api_title():
    """The FastAPI app title is set to 'PlanetGen API'."""
    assert app.title == "PlanetGen API"
