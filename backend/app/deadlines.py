from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.cache import (
    get_cached_json,
    invalidate_user_cache,
    set_cached_json,
    user_cache_key,
)
from app.database import get_db
from app.dependencies import get_current_user
from app.models import Deadline, User
from app.schemas import (
    DeadlineCreate,
    DeadlineEdit,
    DeadlineResponse,
    DeadlineUpdate,
    GradeUpdate,
)

router = APIRouter(
    prefix="/api/deadlines",
    tags=["deadlines"],
)


@router.post(
    "",
    response_model=DeadlineResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_deadline(
    deadline_data: DeadlineCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    deadline = Deadline(
        title=deadline_data.title.strip(),
        course=deadline_data.course,
        due_date=deadline_data.due_date,
        kind=deadline_data.kind,
        priority=deadline_data.priority,
        owner_id=current_user.id,
    )

    db.add(deadline)
    db.commit()
    db.refresh(deadline)
    invalidate_user_cache(current_user.id, "deadlines")

    return deadline


@router.put("/{deadline_id}", response_model=DeadlineResponse)
def edit_deadline(
    deadline_id: int,
    deadline_data: DeadlineEdit,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    deadline = db.scalar(
        select(Deadline).where(
            Deadline.id == deadline_id,
            Deadline.owner_id == current_user.id,
        )
    )

    if deadline is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Deadline not found.",
        )

    deadline.title = deadline_data.title.strip()
    deadline.course = deadline_data.course
    deadline.due_date = deadline_data.due_date
    deadline.kind = deadline_data.kind
    deadline.priority = deadline_data.priority

    db.commit()
    db.refresh(deadline)
    invalidate_user_cache(current_user.id, "deadlines")

    return deadline


@router.get("", response_model=list[DeadlineResponse])
def list_deadlines(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    cache_key = user_cache_key("deadlines", current_user.id)
    cached_deadlines = get_cached_json(cache_key)
    if cached_deadlines is not None:
        return cached_deadlines

    statement = (
        select(Deadline)
        .where(Deadline.owner_id == current_user.id)
        .order_by(Deadline.due_date, Deadline.created_at)
    )

    deadlines = db.scalars(statement).all()
    set_cached_json(
        cache_key,
        [
            DeadlineResponse.model_validate(deadline).model_dump(mode="json")
            for deadline in deadlines
        ],
    )
    return deadlines


@router.patch("/{deadline_id}", response_model=DeadlineResponse)
def update_deadline(
    deadline_id: int,
    deadline_data: DeadlineUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    deadline = db.scalar(
        select(Deadline).where(
            Deadline.id == deadline_id,
            Deadline.owner_id == current_user.id,
        )
    )

    if deadline is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Deadline not found.",
        )

    deadline.completed = deadline_data.completed
    db.commit()
    db.refresh(deadline)
    invalidate_user_cache(current_user.id, "deadlines")

    return deadline


@router.delete("/{deadline_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_deadline(
    deadline_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    deadline = db.scalar(
        select(Deadline).where(
            Deadline.id == deadline_id,
            Deadline.owner_id == current_user.id,
        )
    )

    if deadline is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Deadline not found.",
        )

    db.delete(deadline)
    db.commit()
    invalidate_user_cache(current_user.id, "deadlines")

    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.patch("/{deadline_id}/grade", response_model=DeadlineResponse)
def record_grade(
    deadline_id: int,
    grade_data: GradeUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    deadline = db.scalar(
        select(Deadline).where(
            Deadline.id == deadline_id,
            Deadline.owner_id == current_user.id,
        )
    )

    if deadline is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Deadline not found.",
        )

    deadline.grade = grade_data.grade
    db.commit()
    db.refresh(deadline)
    invalidate_user_cache(current_user.id, "deadlines")

    return deadline
