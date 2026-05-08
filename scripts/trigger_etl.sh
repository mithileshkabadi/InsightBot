#!/bin/bash
set -e

echo "Starting ETL container..."
docker compose up -d etl

echo "Triggering ETL inside container..."
docker compose exec -T etl python etl_pipeline.py

echo "Data refreshed in Superset!"
