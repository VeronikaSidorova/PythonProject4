from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from typing import List
import logging

from . import models, schemas, distribution
from .database import get_db, create_tables
from .crud import (
    create_operator, get_operators, update_operator,
    create_source, get_sources,
    create_assignment, get_assignments,
    get_contacts_detailed, get_leads
)

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Lead CRM API",
    description="Система распределения лидов между операторами",
    version="1.0.0"
)

@app.on_event("startup")
async def startup_event():
    await create_tables()
    logger.info("Таблицы базы данных созданы")

@app.get("/")
async def root():
    return {"message": "Lead CRM API", "version": "1.0.0"}

# Operators
@app.post("/operators/", response_model=schemas.Operator, status_code=status.HTTP_201_CREATED)
async def create_operator_endpoint(
    operator: schemas.OperatorCreate,
    db: AsyncSession = Depends(get_db)
):
    """Создать нового оператора"""
    try:
        return await create_operator(db, operator)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Ошибка при создании оператора: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Ошибка при создании оператора"
        )

@app.get("/operators/", response_model=List[schemas.Operator])
async def read_operators(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db)
):
    """Получить список операторов"""
    return await get_operators(db, skip=skip, limit=limit)

@app.patch("/operators/{operator_id}", response_model=schemas.Operator)
async def update_operator_endpoint(
    operator_id: int,
    operator_update: schemas.OperatorUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Обновить оператора"""
    try:
        db_operator = await update_operator(db, operator_id, operator_update)
        if not db_operator:
            raise HTTPException(status_code=404, detail="Operator not found")
        return db_operator
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Ошибка при обновлении оператора: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Ошибка при обновлении оператора"
        )

# Sources
@app.post("/sources/", response_model=schemas.Source, status_code=status.HTTP_201_CREATED)
async def create_source_endpoint(
    source: schemas.SourceCreate,
    db: AsyncSession = Depends(get_db)
):
    """Создать новый источник"""
    try:
        return await create_source(db, source)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Ошибка при создании источника: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Ошибка при создании источника"
        )

@app.get("/sources/", response_model=List[schemas.Source])
async def read_sources(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db)
):
    """Получить список источников"""
    return await get_sources(db, skip=skip, limit=limit)

# Assignments
@app.post("/assignments/", response_model=schemas.Assignment, status_code=status.HTTP_201_CREATED)
async def create_assignment_endpoint(
    assignment: schemas.AssignmentCreate,
    db: AsyncSession = Depends(get_db)
):
    """Назначить оператора на источник с весом"""
    try:
        return await create_assignment(db, assignment)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Ошибка при создании назначения: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Ошибка при создании назначения"
        )

@app.get("/assignments/", response_model=List[schemas.Assignment])
async def read_assignments(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db)
):
    """Получить список назначений"""
    return await get_assignments(db, skip=skip, limit=limit)

# Contacts - основная логика распределения
@app.post("/contacts/", response_model=schemas.Contact, status_code=status.HTTP_201_CREATED)
async def create_contact(
    contact: schemas.ContactCreate,
    db: AsyncSession = Depends(get_db)
):
    """Создать обращение и распределить оператора"""
    try:
        distributor = distribution.LeadDistributor()
        created_contact = await distributor.distribute_contact(
            db=db,
            source_id=contact.source_id,
            lead_email=contact.lead_email,
            lead_phone=contact.lead_phone,
            lead_name=contact.lead_name,
            message=contact.message
        )
        return created_contact
    except Exception as e:
        logger.error(f"Ошибка при создании обращения: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Ошибка при распределении обращения"
        )

@app.get("/contacts/", response_model=List[schemas.Contact])
async def read_contacts(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db)
):
    """Получить список обращений"""
    return await get_contacts_detailed(db, skip=skip, limit=limit)

# Новый эндпоинт для получения контактов с деталями
@app.get("/contacts/detailed/", response_model=List[schemas.ContactDetail])
async def read_contacts_detailed(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db)
):
    """Получить список обращений с детальной информацией"""
    from sqlalchemy import select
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
@app.get("/leads/", response_model=List[schemas.Lead])
async def read_leads(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db)
):
    """Получить список лидов"""
    return await get_leads(db, skip=skip, limit=limit)

# Статистика
@app.get("/stats/distribution/")
async def get_distribution_stats(db: AsyncSession = Depends(get_db)):
    """Получить статистику распределения"""
    distributor = distribution.LeadDistributor()
    return await distributor.get_distribution_stats(db)

def run_server():
    """Функция для запуска через Poetry"""
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)

if __name__ == "__main__":
    run_server()