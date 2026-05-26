from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "sqlite:///./concierge.db"
    anthropic_api_key: str = ""
    brave_api_key: str = ""
    review_base_url: str = "http://localhost:8000"
    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_from: str = ""
    postmark_token: str = ""
    notion_token: str = ""
    default_model: str = "claude-sonnet-4-6"

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False, extra="ignore")


settings = Settings()
