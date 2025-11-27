import random
import logging
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import List, Optional, Tuple
from . import models

logger = logging.getLogger(__name__)


class LeadDistributor:

    @staticmethod
    async def find_or_create_lead(
            db: AsyncSession,
            email: str,
            phone: str = None,
            name: str = None
    ) -> models.Lead:
        """Найти или создать лида по email"""
        try:
            result = await db.execute(
                select(models.Lead).where(models.Lead.email == email)
            )
            lead = result.scalar_one_or_none()

            if not lead:
                lead = models.Lead(email=email, phone=phone, name=name)
                db.add(lead)
                await db.commit()
                await db.refresh(lead)
                logger.info(f"Создан новый лид: {lead}")
            else:
                logger.info(f"Найден существующий лид: {lead}")

            return lead
        except Exception as e:
            await db.rollback()
            logger.error(f"Ошибка при поиске/создании лида: {e}")
            raise

    @staticmethod
    async def get_available_operators(
            db: AsyncSession,
            source_id: int
    ) -> List[Tuple[models.Operator, int]]:
        """Получить доступных операторов для источника с их весами"""
        try:
            query = (
                select(models.Operator, models.Assignment.weight)
                .join(models.Assignment)
                .where(
                    models.Assignment.source_id == source_id,
                    models.Operator.is_active == True,
                    models.Operator.current_load < models.Operator.load_limit
                )
            )

            result = await db.execute(query)
            operators_with_weights = result.all()

            logger.info(f"Для источника {source_id} найдено {len(operators_with_weights)} доступных операторов")
            return operators_with_weights

        except Exception as e:
            logger.error(f"Ошибка при получении операторов: {e}")
            return []

    @staticmethod
    def select_operator_by_weight(operators_with_weights: List[Tuple[models.Operator, int]]) -> Optional[
        models.Operator]:
        """Выбрать оператора по весовому распределению"""
        if not operators_with_weights:
            return None

        operators, weights = zip(*[(op, weight) for op, weight in operators_with_weights])

        total_weight = sum(weights)
        if total_weight == 0:
            return None

        rand_val = random.uniform(0, total_weight)
        cumulative = 0

        for i, weight in enumerate(weights):
            cumulative += weight
            if rand_val <= cumulative:
                selected_operator = operators[i]
                logger.info(f"Выбран оператор: {selected_operator.name} с весом {weight}")
                return selected_operator

        return operators[-1]

    @staticmethod
    async def distribute_contact(
            db: AsyncSession,
            source_id: int,
            lead_email: str,
            lead_phone: str = None,
            lead_name: str = None,
            message: str = None
    ) -> models.Contact:
        """Основной метод распределения обращения"""

        # 1. Найти или создать лида
        lead = await LeadDistributor.find_or_create_lead(db, lead_email, lead_phone, lead_name)

        # 2. Получить доступных операторов с весами
        operators_with_weights = await LeadDistributor.get_available_operators(db, source_id)

        # 3. Выбрать оператора
        selected_operator = LeadDistributor.select_operator_by_weight(operators_with_weights)

        # 4. Создать обращение
        contact = models.Contact(
            lead_id=lead.id,
            source_id=source_id,
            operator_id=selected_operator.id if selected_operator else None,
            message=message,
            is_active=True
        )

        db.add(contact)

        # 5. Обновить нагрузку оператора
        if selected_operator:
            selected_operator.current_load += 1
            logger.info(f"Нагрузка оператора {selected_operator.name} увеличена до {selected_operator.current_load}")

        await db.commit()
        await db.refresh(contact)

        logger.info(
            f"Создано обращение ID: {contact.id}, оператор: {selected_operator.name if selected_operator else 'не назначен'}")
        return contact

    @staticmethod
    async def get_distribution_stats(db: AsyncSession) -> dict:
        """Получить статистику распределения"""
        # Статистика по операторам
        from sqlalchemy import select, func
        result = await db.execute(
            select(
                models.Operator.name,
                models.Operator.current_load,
                models.Operator.load_limit,
                func.count(models.Contact.id).label('total_contacts')
            )
            .outerjoin(models.Contact)
            .group_by(models.Operator.id)
        )
        stats = result.all()

        return {
            "operators": [
                {
                    "name": name,
                    "current_load": current_load,
                    "load_limit": load_limit,
                    "total_contacts": total_contacts
                }
                for name, current_load, load_limit, total_contacts in stats
            ]
        }