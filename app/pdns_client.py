import aiohttp


class PowerDNSError(Exception):
    """Raised on any non-2xx response from the PowerDNS API."""


class PowerDNSClient:
    def __init__(self, base_url: str, api_key: str, server_id: str = "localhost"):
        self.base_url = base_url.rstrip("/")
        self.headers = {"X-API-Key": api_key, "Content-Type": "application/json"}
        self.server_id = server_id

    async def _request(self, method: str, path: str, json: dict | None = None) -> dict | None:
        url = f"{self.base_url}/api/v1/servers/{self.server_id}{path}"
        async with aiohttp.ClientSession(headers=self.headers) as session:
            async with session.request(method, url, json=json, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                if resp.status >= 400:
                    body = await resp.text()
                    raise PowerDNSError(f"{method} {path} -> {resp.status}: {body}")
                if resp.status == 204 or resp.content_length == 0:
                    return None
                return await resp.json()

    async def zone_exists(self, zone: str) -> bool:
        try:
            await self._request("GET", f"/zones/{zone}")
            return True
        except PowerDNSError as exc:
            if "404" in str(exc):
                return False
            raise

    async def create_zone(self, zone: str, nameservers: list[str]) -> dict:
        payload = {
            "name": zone,
            "kind": "Native",
            "nameservers": nameservers,
        }
        return await self._request("POST", "/zones", json=payload)

    async def upsert_record(self, zone: str, name: str, rtype: str, content: str, ttl: int = 300) -> None:
        payload = {
            "rrsets": [
                {
                    "name": name,
                    "type": rtype,
                    "ttl": ttl,
                    "changetype": "REPLACE",
                    "records": [{"content": content, "disabled": False}],
                }
            ]
        }
        await self._request("PATCH", f"/zones/{zone}", json=payload)

    async def delete_record(self, zone: str, name: str, rtype: str) -> None:
        payload = {"rrsets": [{"name": name, "type": rtype, "changetype": "DELETE"}]}
        await self._request("PATCH", f"/zones/{zone}", json=payload)

    async def list_records(self, zone: str) -> list[dict]:
        data = await self._request("GET", f"/zones/{zone}")
        return data.get("rrsets", [])
