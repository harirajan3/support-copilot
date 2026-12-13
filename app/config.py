from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    llm_provider: str = "gemini"
    llm_api_key: str = ""
    llm_model: str = "gemini-3.8-flash"
    llm_timeout_seconds: int = 30
    chroma_path: str = "chroma_db"
    chroma_collection: str = "shopeasy_docs"
    db_path: str = "shopeasy.db"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()