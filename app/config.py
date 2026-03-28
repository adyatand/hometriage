from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    agent_base_url: str = "http://127.0.0.1:8000"
    tampa_median_household_income_annual: float = 59_000.0
    affordability_ratio_max: float = 0.30
    vertex_search_placeholder: bool = True


settings = Settings()
