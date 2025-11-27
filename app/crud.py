from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List, Optional

from sqlalchemy.orm import selectinload

from . import models, schemas
from fastapi import HTTPException


# Operators
async def create_operator(db: AsyncSession, operator: schemas.OperatorCreate) -> models.Operator:
    # Проверяем, нет ли уже оператора с таким email
    result = await db.execute(
        select(models.Operator).where(models.Operator.email == operator.email)
    )
    existing_operator = result.scalar_one_or_none()

    if existing_operator:
        raise HTTPException(
            status_code=400,
            detail="Operator with this email already exists"
        )

    db_operator = models.Operator(**operator.dict())
    db.add(db_operator)
    await db.commit()
    await db.refresh(db_operator)
    return db_operator


async def get_operators(db: AsyncSession, skip: int = 0, limit: int = 100) -> List[models.Operator]:
    result = await db.execute(select(models.Operator).offset(skip).limit(limit))
    return result.scalars().all()


async def get_operator(db: AsyncSession, operator_id: int) -> Optional[models.Operator]:
    result = await db.execute(select(models.Operator).where(models.Operator.id == operator_id))
    return result.scalar_one_or_none()


async def update_operator(
        db: AsyncSession,
        operator_id: int,
        operator_update: schemas.OperatorUpdate
) -> Optional[models.Operator]:
    db_operator = await get_operator(db, operator_id)
    if not db_operator:
        return None

    # Если обновляется email, проверяем его уникальность
    if operator_update.email and operator_update.email != db_operator.email:
        result = await db.execute(
            select(models.Operator).where(
                models.Operator.email == operator_update.email,
                models.Operator.id != operator_id
            )
        )
        existing_operator = result.scalar_one_or_none()

        if existing_operator:
            raise HTTPException(
                status_code=400,
                detail="Operator with this email already exists"
            )

    update_data = operator_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_operator, field, value)

    try:
        await db.commit()
        await db.refresh(db_operator)
        return db_operator
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=400,
            detail=f"Error updating operator: {str(e)}"
        )


# Sources
async def create_source(db: AsyncSession, source: schemas.SourceCreate) -> models.Source:
    # Проверяем уникальность имени источника
    result = await db.execute(
        select(models.Source).where(models.Source.name == source.name)
    )
    existing_source = result.scalar_one_or_none()

    if existing_source:
        raise HTTPException(
            status_code=400,
            detail="Source with this name already exists"
        )

    db_source = models.Source(**source.dict())
    db.add(db_source)
    await db.commit()
    await db.refresh(db_source)
    return db_source


async def get_sources(db: AsyncSession, skip: int = 0, limit: int = 100) -> List[models.Source]:
    result = await db.execute(select(models.Source).offset(skip).limit(limit))
    return result.scalars().all()


# Assignments
async def create_assignment(db: AsyncSession, assignment: schemas.AssignmentCreate) -> models.Assignment:
    # Проверяем, существует ли оператор и источник
    operator = await get_operator(db, assignment.operator_id)
    if not operator:
        raise HTTPException(status_code=404, detail="Operator not found")

    source = await get_source(db, assignment.source_id)
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")

    # Проверяем, не существует ли уже такое назначение
    result = await db.execute(
        select(models.Assignment).where(
            models.Assignment.operator_id == assignment.operator_id,
            models.Assignment.source_id == assignment.source_id
        )
    )
    existing_assignment = result.scalar_one_or_none()

    if existing_assignment:
        raise HTTPException(
            status_code=400,
            detail="Assignment for this operator and source already exists"
        )

    db_assignment = models.Assignment(**assignment.dict())
    db.add(db_assignment)
    await db.commit()
    await db.refresh(db_assignment)
    return db_assignment


async def get_assignments(db: AsyncSession, skip: int = 0, limit: int = 100) -> List[models.Assignment]:
    result = await db.execute(select(models.Assignment).offset(skip).limit(limit))
    return result.scalars().all()


# Contacts
async def get_contacts_detailed(db: AsyncSession, skip: int = 0, limit: int = 100) -> List[models.Contact]:
    result = await db.execute(
        select(models.Contact)
        .options(
            selectinload(models.Contact.lead),
            selectinload(models.Contact.source),
            selectinload(models.Contact.operator)
        )
        .offset(skip)
        .limit(limit)
    )
    return result.scalars().all()


# Leads
async def get_leads(db: AsyncSession, skip: int = 0, limit: int = 100) -> List[models.Lead]:
    result = await db.execute(select(models.Lead).offset(skip).limit(limit))
    return result.scalars().all()


# Вспомогательная функция для получения источника
async def get_source(db: AsyncSession, source_id: int) -> Optional[models.Source]:
    result = await db.execute(select(models.Source).where(models.Source.id == source_id))
    return result.scalar_one_or_none()