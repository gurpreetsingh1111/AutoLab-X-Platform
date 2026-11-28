# AutoLab-X-Platform

Self-evolving multi-agent autonomous research and experiment platform with FastAPI orchestration, knowledge graphs, and interactive analytics.

## Overview

AutoLab-X is designed as a closed-loop autonomous research and experiment platform where specialized agents collaborate on hypothesis generation, experiment planning/execution, evaluation, and memory updates with human-in-the-loop oversight.

## Architecture & Modules

* **`auto-ab-x-backend/`**: FastAPI backend service containing API routes (`agent_routes.py`, `chat_routes.py`, `experiment_routes.py`), multi-agent modules (`agents/`), orchestration workflows (`workflows/`), core configuration/logging (`core/`), database models/clients (`database/`), schemas (`schemas/`), and domain services (`services/`).
* **`FrontEndUIX/`**: Frontend interface and dashboard views for monitoring experiments, agent states, metrics, and workflows.
* **`docker-compose.yml` & `Dockerfile`**: Containerized setup for running backend services and dependencies.
* **`scripts/` & `tests/`**: Utility scripts and test suites for verifying APIs and workflows.
* **Design & Planning Docs (`Autolab.docx`, `dashboard.docx`)**: Architecture notes, agent/workflow breakdowns, and dashboard UI layout specs.

## Project Status

Active development — core backend APIs, orchestration structure, frontend UI, and Docker configuration are in progress.

## Setup & Running Locally

### 1. Environment Configuration
Copy `.env.example` to `.env` and fill in the required environment variables (API keys, database URLs, etc.).

### 2. Backend Setup
```bash
cd auto-ab-x-backend
pip install -r ../requirements.txt
uvicorn app.main:app --reload
