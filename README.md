# Homelab: containerized web stack with monitoring and CI

[![CI](https://github.com/margebadzeirakli2007-commits/serviceflow-homelab/actions/workflows/ci.yml/badge.svg)](https://github.com/margebadzeirakli2007-commits/serviceflow-homelab/actions/workflows/ci.yml)

A small Flask API with PostgreSQL behind an nginx reverse proxy, running in Docker on an Ubuntu VM (Proxmox). It has monitoring, nightly database backups and a CI pipeline that tests and publishes the application image.

The application is deliberately simple. The focus is the infrastructure around it.

## Architecture

```mermaid
flowchart LR
    user([Browser]) -->|:8080| nginx
    admin([Admin]) -->|SSH tunnel| grafana

    subgraph vm[Ubuntu VM on Proxmox]
        subgraph web1[web1 stack]
            nginx -->|frontend network| flask[Flask + gunicorn]
            flask -->|backend network, internal| db[(PostgreSQL 17)]
        end
        subgraph monitoring[monitoring stack]
            grafana[Grafana] --> prometheus[Prometheus]
            prometheus --> node[node_exporter]
            prometheus --> pgexp[postgres_exporter]
        end
        pgexp --> db
    end
```

## Stack

| Area | Tools |
|---|---|
| Application | Flask, gunicorn, PostgreSQL 17 |
| Reverse proxy | nginx |
| Containers | Docker, Docker Compose |
| Monitoring | Prometheus, Grafana, node_exporter, postgres_exporter |
| CI | GitHub Actions, ruff, GitHub Container Registry |
| Host | Ubuntu on Proxmox, ufw, cron |

## Design decisions

- **Two networks.** nginx cannot reach the database directly. The `backend` network is `internal`, so it has no route to the internet.
- **Only nginx is published.** Flask and PostgreSQL have no host ports.
- **Grafana listens on `127.0.0.1` only.** Ports published by Docker bypass ufw, so a firewall rule alone would not protect it. I reach it through an SSH tunnel.
- **Least privilege.** Flask runs as a non-root user. The exporter uses its own `monitor` database user, which has only the `pg_monitor` role.
- **Separate monitoring stack.** The application can be stopped or redeployed without stopping Prometheus and Grafana.
- **Secrets stay out of git.** Passwords live in `.env` files, which are ignored.

## CI pipeline

Every push to `main`:

1. lints the Python code with ruff
2. builds the Docker image
3. starts the container and checks `/health`
4. pushes the image to GitHub Container Registry, tagged `latest` and with the commit SHA

Deployment to the VM is manual.

## Running it

Requires Docker with the Compose plugin.

**1. Application**

Create `web1/.env`:

```
POSTGRES_PASSWORD=<choose a password>
```

```bash
cd web1
docker compose up -d --build
curl http://localhost:8080/api/health
curl http://localhost:8080/api/db
```

**2. Monitoring**

Create the database user (`\password` prompts for the password):

```bash
docker exec -it db1 psql -U labuser -d labdb
```

```sql
CREATE USER monitor;
GRANT pg_monitor TO monitor;
\password monitor
```

Put the same password in `monitoring/.env`:

```
MONITOR_DB_PASSWORD=<the monitor password>
```

```bash
cd monitoring
docker compose up -d prometheus node-exporter postgres-exporter grafana
```

Grafana is then on `http://localhost:3000`. Add Prometheus (`http://prometheus:9090`) as a data source and import dashboards 1860 (node) and 9628 (PostgreSQL).

## Backups

`scripts/backup-db.sh` runs nightly from cron. It dumps the database with `pg_dump`, fails if the dump is empty and deletes dumps older than 7 days. I have tested restoring from a dump.

## Known limitations

- Backups are stored on the same VM. An off-site copy is the next improvement.
- cAdvisor is defined but not running: v0.52.1 could not read container data from Docker 29's containerd image store.
- No HTTPS. The site is only used inside a home network.
- Everything runs on one VM, so it is a single point of failure.
