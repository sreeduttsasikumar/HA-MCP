"""Home Assistant REST API client."""

import httpx
from typing import Any


class HomeAssistantClient:
    """Async client for the Home Assistant REST API."""

    def __init__(self, base_url: str, token: str):
        self.base_url = base_url.rstrip("/")
        self.headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        }

    async def _get(self, path: str) -> Any:
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"{self.base_url}/api{path}",
                headers=self.headers,
                timeout=15,
            )
            resp.raise_for_status()
            return resp.json()

    async def _post(self, path: str, payload: dict | None = None) -> Any:
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{self.base_url}/api{path}",
                headers=self.headers,
                json=payload or {},
                timeout=15,
            )
            resp.raise_for_status()
            return resp.json()

    # ------------------------------------------------------------------ #
    # States
    # ------------------------------------------------------------------ #

    async def get_states(self) -> list[dict]:
        """Return all entity states."""
        return await self._get("/states")

    async def get_state(self, entity_id: str) -> dict:
        """Return the state of a single entity."""
        return await self._get(f"/states/{entity_id}")

    # ------------------------------------------------------------------ #
    # Services
    # ------------------------------------------------------------------ #

    async def call_service(
        self, domain: str, service: str, data: dict | None = None
    ) -> list[dict]:
        """Call a Home Assistant service and return the affected states."""
        return await self._post(f"/services/{domain}/{service}", data)

    # ------------------------------------------------------------------ #
    # Areas / Devices / Entities  (template endpoint)
    # ------------------------------------------------------------------ #

    async def get_areas(self) -> list[dict]:
        """Return all areas via the template endpoint."""
        payload = {
            "template": (
                "{% set areas = areas() %}"
                "["
                "{% for a in areas %}"
                '{"area_id":"{{ a }}","name":"{{ area_name(a) }}"}'
                "{% if not loop.last %},{% endif %}"
                "{% endfor %}"
                "]"
            )
        }
        result = await self._post("/template", payload)
        import json
        return json.loads(result)

    # ------------------------------------------------------------------ #
    # History
    # ------------------------------------------------------------------ #

    async def get_history(self, entity_id: str, hours: int = 24) -> list:
        """Return the last N hours of history for an entity."""
        from datetime import datetime, timedelta, timezone

        start = (
            datetime.now(timezone.utc) - timedelta(hours=hours)
        ).isoformat()
        return await self._get(
            f"/history/period/{start}?filter_entity_id={entity_id}&minimal_response=true"
        )

    # ------------------------------------------------------------------ #
    # Config (basic ping)
    # ------------------------------------------------------------------ #

    async def check_api(self) -> dict:
        """Check that the API is reachable."""
        return await self._get("/")
