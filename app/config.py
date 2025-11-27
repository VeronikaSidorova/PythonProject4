from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    project_name: str = "Lead CRM"
    version: str = "1.0.0"
    database_url: str = "sqlite+aiosqlite:///./lead_crm.db"


settings = Settings()