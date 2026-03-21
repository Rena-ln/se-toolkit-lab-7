import httpx
from typing import Optional, List, Dict, Any


class LMSAPIClient:
    """Client for LMS API with Bearer token authentication."""

    def __init__(self, base_url: str, api_key: str):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self._client: Optional[httpx.AsyncClient] = None

    async def get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                headers={"Authorization": f"Bearer {self.api_key}"},
                timeout=10.0,
            )
        return self._client

    async def close(self):
        if self._client and not self._client.is_closed:
            await self._client.aclose()

    async def health_check(self) -> tuple[bool, str]:
        """Check if backend is healthy. Returns (is_healthy, message)."""
        try:
            client = await self.get_client()
            response = await client.get("/items/")
            if response.status_code == 200:
                items = response.json()
                count = len(items)
                return True, f"Backend is healthy. {count} items available."
            else:
                return False, f"Backend returned HTTP {response.status_code}."
        except httpx.ConnectError as e:
            return (
                False,
                f"Connection refused ({self.base_url}). Check that the services are running.",
            )
        except httpx.HTTPStatusError as e:
            return (
                False,
                f"HTTP {e.response.status_code} {e.response.reason_phrase}. The backend service may be down.",
            )
        except Exception as e:
            return (
                False,
                f"Backend error: {str(e)}. Check that the services are running.",
            )

    async def get_labs(self) -> tuple[bool, str | List[Dict[str, Any]]]:
        """Get list of available labs. Returns (success, labs_or_error_message)."""
        try:
            client = await self.get_client()
            response = await client.get("/items/")
            if response.status_code == 200:
                items = response.json()
                labs = [item for item in items if item.get("type") == "lab"]
                return True, labs
            else:
                return False, f"Backend returned HTTP {response.status_code}."
        except httpx.ConnectError as e:
            return (
                False,
                f"Connection refused ({self.base_url}). Check that the services are running.",
            )
        except httpx.HTTPStatusError as e:
            return (
                False,
                f"HTTP {e.response.status_code} {e.response.reason_phrase}. The backend service may be down.",
            )
        except Exception as e:
            return (
                False,
                f"Backend error: {str(e)}. Check that the services are running.",
            )

    async def get_pass_rates(
        self, lab_id: str
    ) -> tuple[bool, str | List[Dict[str, Any]]]:
        """Get pass rates for a specific lab. Returns (success, rates_or_error_message)."""
        try:
            client = await self.get_client()
            response = await client.get(f"/analytics/pass-rates?lab={lab_id}")
            if response.status_code == 200:
                rates = response.json()
                if not rates:
                    return False, f"No data found for lab '{lab_id}'. Check lab ID."
                return True, rates
            elif response.status_code == 404:
                return (
                    False,
                    f"Lab '{lab_id}' not found. Use /labs to see available labs.",
                )
            else:
                return False, f"Backend returned HTTP {response.status_code}."
        except httpx.ConnectError as e:
            return (
                False,
                f"Connection refused ({self.base_url}). Check that the services are running.",
            )
        except httpx.HTTPStatusError as e:
            return (
                False,
                f"HTTP {e.response.status_code} {e.response.reason_phrase}. The backend service may be down.",
            )
        except Exception as e:
            return (
                False,
                f"Backend error: {str(e)}. Check that the services are running.",
            )

    async def get_scores(self, lab_id: str) -> tuple[bool, str | List[Dict[str, Any]]]:
        """Get score distribution (4 buckets) for a lab. Returns (success, scores_or_error)."""
        try:
            client = await self.get_client()
            response = await client.get(f"/analytics/scores?lab={lab_id}")
            if response.status_code == 200:
                scores = response.json()
                if not scores:
                    return False, f"No score data found for lab '{lab_id}'."
                return True, scores
            elif response.status_code == 404:
                return False, f"Lab '{lab_id}' not found."
            else:
                return False, f"Backend returned HTTP {response.status_code}."
        except httpx.ConnectError as e:
            return False, f"Connection refused ({self.base_url})."
        except httpx.HTTPStatusError as e:
            return False, f"HTTP {e.response.status_code} {e.response.reason_phrase}."
        except Exception as e:
            return False, f"Backend error: {str(e)}."

    async def get_timeline(
        self, lab_id: str
    ) -> tuple[bool, str | List[Dict[str, Any]]]:
        """Get submission timeline for a lab. Returns (success, timeline_or_error)."""
        try:
            client = await self.get_client()
            response = await client.get(f"/analytics/timeline?lab={lab_id}")
            if response.status_code == 200:
                timeline = response.json()
                return True, timeline
            elif response.status_code == 404:
                return False, f"Lab '{lab_id}' not found."
            else:
                return False, f"Backend returned HTTP {response.status_code}."
        except httpx.ConnectError as e:
            return False, f"Connection refused ({self.base_url})."
        except httpx.HTTPStatusError as e:
            return False, f"HTTP {e.response.status_code} {e.response.reason_phrase}."
        except Exception as e:
            return False, f"Backend error: {str(e)}."

    async def get_groups(self, lab_id: str) -> tuple[bool, str | List[Dict[str, Any]]]:
        """Get per-group performance for a lab. Returns (success, groups_or_error)."""
        try:
            client = await self.get_client()
            response = await client.get(f"/analytics/groups?lab={lab_id}")
            if response.status_code == 200:
                groups = response.json()
                return True, groups
            elif response.status_code == 404:
                return False, f"Lab '{lab_id}' not found."
            else:
                return False, f"Backend returned HTTP {response.status_code}."
        except httpx.ConnectError as e:
            return False, f"Connection refused ({self.base_url})."
        except httpx.HTTPStatusError as e:
            return False, f"HTTP {e.response.status_code} {e.response.reason_phrase}."
        except Exception as e:
            return False, f"Backend error: {str(e)}."

    async def get_top_learners(
        self, lab_id: str, limit: int = 5
    ) -> tuple[bool, str | List[Dict[str, Any]]]:
        """Get top N learners for a lab. Returns (success, learners_or_error)."""
        try:
            client = await self.get_client()
            response = await client.get(
                f"/analytics/top-learners?lab={lab_id}&limit={limit}"
            )
            if response.status_code == 200:
                learners = response.json()
                return True, learners
            elif response.status_code == 404:
                return False, f"Lab '{lab_id}' not found."
            else:
                return False, f"Backend returned HTTP {response.status_code}."
        except httpx.ConnectError as e:
            return False, f"Connection refused ({self.base_url})."
        except httpx.HTTPStatusError as e:
            return False, f"HTTP {e.response.status_code} {e.response.reason_phrase}."
        except Exception as e:
            return False, f"Backend error: {str(e)}."

    async def get_completion_rate(
        self, lab_id: str
    ) -> tuple[bool, str | Dict[str, Any]]:
        """Get completion rate for a lab. Returns (success, rate_or_error)."""
        try:
            client = await self.get_client()
            response = await client.get(f"/analytics/completion-rate?lab={lab_id}")
            if response.status_code == 200:
                rate = response.json()
                return True, rate
            elif response.status_code == 404:
                return False, f"Lab '{lab_id}' not found."
            else:
                return False, f"Backend returned HTTP {response.status_code}."
        except httpx.ConnectError as e:
            return False, f"Connection refused ({self.base_url})."
        except httpx.HTTPStatusError as e:
            return False, f"HTTP {e.response.status_code} {e.response.reason_phrase}."
        except Exception as e:
            return False, f"Backend error: {str(e)}."

    async def get_learners(self) -> tuple[bool, str | List[Dict[str, Any]]]:
        """Get list of enrolled learners. Returns (success, learners_or_error)."""
        try:
            client = await self.get_client()
            response = await client.get("/learners/")
            if response.status_code == 200:
                learners = response.json()
                return True, learners
            else:
                return False, f"Backend returned HTTP {response.status_code}."
        except httpx.ConnectError as e:
            return False, f"Connection refused ({self.base_url})."
        except httpx.HTTPStatusError as e:
            return False, f"HTTP {e.response.status_code} {e.response.reason_phrase}."
        except Exception as e:
            return False, f"Backend error: {str(e)}."

    async def trigger_sync(self) -> tuple[bool, str]:
        """Trigger ETL sync. Returns (success, message)."""
        try:
            client = await self.get_client()
            response = await client.post("/pipeline/sync")
            if response.status_code == 200:
                return True, "Sync completed successfully."
            else:
                return False, f"Backend returned HTTP {response.status_code}."
        except httpx.ConnectError as e:
            return False, f"Connection refused ({self.base_url})."
        except httpx.HTTPStatusError as e:
            return False, f"HTTP {e.response.status_code} {e.response.reason_phrase}."
        except Exception as e:
            return False, f"Backend error: {str(e)}."
