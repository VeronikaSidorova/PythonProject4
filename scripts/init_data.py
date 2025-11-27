import asyncio
import sys
import os

# Добавляем корневую директорию в путь
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import AsyncSessionLocal, create_tables
from app.models import Operator, Source, Assignment
from sqlalchemy import select


async def init_data():
    """Инициализация тестовых данных"""
    await create_tables()

    async with AsyncSessionLocal() as session:
        # Проверяем, есть ли уже данные
        result = await session.execute(select(Operator))
        existing_operators = result.scalars().all()

        if existing_operators:
            print("Данные уже существуют, пропускаем инициализацию")
            return

        # Создаем операторов
        operators = [
            Operator(name="Алексей Петров", email="alexey@company.com", load_limit=5),
            Operator(name="Мария Сидорова", email="maria@company.com", load_limit=8),
            Operator(name="Иван Козлов", email="ivan@company.com", load_limit=6),
            Operator(name="Елена Новикова", email="elena@company.com", load_limit=7, is_active=False),
        ]

        for operator in operators:
            session.add(operator)

        # Создаем источники
        sources = [
            Source(name="telegram_bot", description="Telegram бот"),
            Source(name="website_chat", description="Чат на сайте"),
            Source(name="whatsapp_bot", description="WhatsApp бот"),
            Source(name="vk_bot", description="VK бот"),
        ]

        for source in sources:
            session.add(source)

        await session.commit()

        # Назначаем операторов на источники с весами
        assignments = [
            # Telegram бот
            Assignment(operator_id=1, source_id=1, weight=30),
            Assignment(operator_id=2, source_id=1, weight=70),
            # Website чат
            Assignment(operator_id=2, source_id=2, weight=40),
            Assignment(operator_id=3, source_id=2, weight=60),
            # WhatsApp
            Assignment(operator_id=1, source_id=3, weight=50),
            Assignment(operator_id=3, source_id=3, weight=50),
        ]

        for assignment in assignments:
            session.add(assignment)

        await session.commit()
        print("✅ Тестовые данные успешно созданы!")
        print("Операторы: 4")
        print("Источники: 4")
        print("Назначения: 6")


if __name__ == "__main__":
    asyncio.run(init_data())