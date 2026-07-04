# Orchestration

Phase 6 uses Prefect for the backend data refresh flow.

The flow is:

```text
ETL -> PostgreSQL validation -> RAG rebuild -> RAG validation -> API health
```

Manual run:

```bash
python -m orchestration.flows
```

Docker run:

```bash
docker compose exec -e PREFECT_API_URL=http://prefect-server:4200/api api python -m orchestration.flows
```

Deployment helper:

```bash
python -m orchestration.deploy
```

Scheduling is intentionally optional for Phase 6. A daily or weekly schedule can
be attached to the deployment later.
