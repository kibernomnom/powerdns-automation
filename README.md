# PowerDNS Automation API

A FastAPI service that wraps PowerDNS's REST API into a simple interface for
programmatic subdomain provisioning — the kind of automation a hosting
provider needs when a new client/server is created and needs a DNS record
without a human touching a DNS panel.

## Why this exists

Manually editing DNS zone files or clicking through a panel doesn't scale.
This service exposes three endpoints that any provisioning system (including
the Ansible playbook in [ansible-jenkins-cicd](https://github.com/kibernomnom/ansible-jenkins-cicd))
could call to register a new host the moment it's created.

## Architecture

Client/provisioning script
        │ POST /subdomains {name, ip}
        ▼
FastAPI automation service
        │ aiohttp → PowerDNS REST API
        ▼
PowerDNS authoritative server (SQLite backend)
        │ real A record, served over actual DNS
        ▼
dig server01.clients.example.com → 10.0.0.5


## API

| Method | Path                  | Description                        |
|--------|------------------------|--------------------------------------|
| POST   | `/subdomains`           | Create/update an A record (idempotent) |
| GET    | `/subdomains`           | List all registered A records       |
| DELETE | `/subdomains/{name}`    | Remove a subdomain's A record        |
| GET    | `/health`               | Liveness check                       |

## Example

```bash
curl -X POST http://localhost:8000/subdomains \
  -H "Content-Type: application/json" \
  -d '{"name": "server01", "ip": "10.0.0.5"}'

dig @127.0.0.1 -p 5353 server01.clients.example.com A +short
# -> 10.0.0.5
```

## Running it

```bash
docker compose up -d --build
```

Brings up PowerDNS (port 5353 for DNS, 8081 for its own API) and this
automation service (port 8000). The base zone (`clients.example.com.`) is
created automatically on first startup if it doesn't exist.

## Notes

- The official `powerdns/pdns-auth-49` image only translates a subset of
  `PDNS_*` env vars into config — API/webserver settings had to be supplied
  as a mounted config file under PowerDNS's `include-dir` instead.
- `upsert_record` uses PowerDNS's `REPLACE` changetype, making repeated calls
  with the same name safe to retry — no duplicate-record errors.

## Tech stack

FastAPI, aiohttp, PowerDNS, Docker Compose.
