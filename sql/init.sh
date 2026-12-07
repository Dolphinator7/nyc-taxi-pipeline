#!/bin/bash
# Runs once, when the PostgreSQL volume is first created.
# Airflow keeps its own metadata in a separate database.
psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "CREATE DATABASE airflow;"
