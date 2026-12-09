import logging
import os

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from app.pdns_client import PowerDNSClient, PowerDNSError

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

PDNS_API_URL = os.getenv("PDNS_API_URL", "http://localhost:8081")
PDNS_API_KEY = os.getenv("PDNS_API_KEY", "demo-api-key-change-me")
BASE_ZONE = os.getenv("BASE_ZONE", "clients.example.com.")
NAMESERVERS = os.getenv("NAMESERVERS", "ns1.example.com.").split(",")

app = FastAPI(title="PowerDNS Automation API")
client = PowerDNSClient(PDNS_API_URL, PDNS_API_KEY)


class SubdomainIn(BaseModel):
    name: str
    ip: str


@app.on_event("startup")
async def ensure_base_zone() -> None:
    if not await client.zone_exists(BASE_ZONE):
        logger.info("Base zone %s not found, creating it", BASE_ZONE)
        await client.create_zone(BASE_ZONE, NAMESERVERS)


@app.post("/subdomains", status_code=201)
async def create_subdomain(sub: SubdomainIn) -> dict:
    fqdn = f"{sub.name}.{BASE_ZONE}"
    try:
        await client.upsert_record(BASE_ZONE, fqdn, "A", sub.ip)
    except PowerDNSError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return {"fqdn": fqdn, "ip": sub.ip}


@app.delete("/subdomains/{name}", status_code=204)
async def delete_subdomain(name: str) -> None:
    fqdn = f"{name}.{BASE_ZONE}"
    try:
        await client.delete_record(BASE_ZONE, fqdn, "A")
    except PowerDNSError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.get("/subdomains")
async def list_subdomains() -> list[dict]:
    records = await client.list_records(BASE_ZONE)
    return [r for r in records if r["type"] == "A"]


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}
