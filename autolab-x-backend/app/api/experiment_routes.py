"""
AutoLab-X :: Experiment API Routes
Endpoints to kick off the closed-loop discovery pipeline, inspect
experiments, and review results.
"""

from __future__ import annotations

from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AutoLabException
from app.core.logging import get_logger
from app.database.models import Experiment, ExperimentStatus
from app.database.postgres import get_db_session
from app.schemas.experiment import (
    ExperimentDetailResponse,
    ExperimentListResponse,
    ExperimentResponse,
    ExperimentStartRequest,
)
from app.services.knowledge_graph_service import knowledge_graph_service
from app.services.pipeline_orchestrator import pipeline_orchestrator

log = get_logger(__name__)

router = APIRouter(prefix="/experiments", tags=["experiments"])


@router.post("/start", status_code=202, summary="Kick off a full closed-loop discovery cycle")
async def start_experiment(payload: ExperimentStartRequest):
    """
    Entry point for the entire AutoLab-X loop: given a research goal, this
    runs Scientist -> Planner -> Executor -> Critic -> Memory -> Evolution
    and returns a summary of the completed (or paused-for-approval) cycle.
    """
    try:
        result = await pipeline_orchestrator.run_full_cycle(
            goal_title=payload.goal_title,
            goal_description=payload.goal_description,
            domain=payload.domain,
            priority=payload.priority,
            auto_approve_hypothesis=payload.auto_approve_hypothesis,
        )
        return result
    except AutoLabException as exc:
        log.error("api.start_experiment.failed", error=exc.message, details=exc.details)
        raise HTTPException(status_code=exc.status_code, detail=exc.to_dict()) from exc


@router.post("/{hypothesis_id}/continue", summary="Resume the pipeline after human hypothesis approval")
async def continue_experiment(hypothesis_id: UUID):
    try:
        result = await pipeline_orchestrator.continue_cycle_from_hypothesis(hypothesis_id)
        return result
    except AutoLabException as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.to_dict()) from exc


@router.get("", response_model=ExperimentListResponse, summary="List experiments")
async def list_experiments(
    status: Optional[ExperimentStatus] = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db_session),
):
    query = select(Experiment)
    count_query = select(func.count()).select_from(Experiment)

    if status:
        query = query.where(Experiment.status == status)
        count_query = count_query.where(Experiment.status == status)

    total_result = await db.execute(count_query)
    total = total_result.scalar_one()

    query = query.order_by(Experiment.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    experiments = result.scalars().all()

    return ExperimentListResponse(
        items=[ExperimentResponse.model_validate(e) for e in experiments],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{experiment_id}", response_model=ExperimentDetailResponse, summary="Get experiment detail")
async def get_experiment(experiment_id: UUID, db: AsyncSession = Depends(get_db_session)):
    experiment = await db.get(Experiment, experiment_id, options=[])
    if not experiment:
        raise HTTPException(status_code=404, detail={"error_code": "EXPERIMENT_NOT_FOUND"})

    from sqlalchemy.orm import selectinload

    result = await db.execute(
        select(Experiment).where(Experiment.id == experiment_id).options(selectinload(Experiment.steps))
    )
    experiment = result.scalar_one()
    return ExperimentDetailResponse(
        **ExperimentResponse.model_validate(experiment).model_dump(),
        steps=[s for s in experiment.steps],
    )


@router.get("/{experiment_id}/lineage", summary="Full causal lineage from the knowledge graph")
async def get_experiment_lineage(experiment_id: UUID):
    lineage = await knowledge_graph_service.get_experiment_lineage(str(experiment_id))
    if not lineage:
        raise HTTPException(status_code=404, detail={"error_code": "LINEAGE_NOT_FOUND"})
    return lineage


@router.get("/domain/{domain}/summary", summary="Aggregate research progress for a domain")
async def get_domain_summary(domain: str):
    return await knowledge_graph_service.get_domain_summary(domain)