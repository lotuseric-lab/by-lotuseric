from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "By LOTUSERIC Autonomous Quant AI"
    app_env: str = "development"
    app_host: str = "0.0.0.0"
    app_port: int = 8002

    trading_mode: str = "paper"
    live_trading_enabled: bool = False

    okx_base_url: str = "https://www.okx.com"
    okx_demo_trading: bool = False
    default_bar: str = "5m"
    request_timeout_seconds: float = 10.0
    max_instruments_per_request: int = 100


settings = Settings()
