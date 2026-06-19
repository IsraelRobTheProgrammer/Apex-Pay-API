from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_hostname: str
    database_username: str
    database_port: str
    database_name: str
    test_db_name: str
    database_password: str
    jwt_secret_key: str
    access_token_expire_minutes: int
    refresh_token_expire_days: int
    algorithm: str
    email_host: str
    email_host_user: str
    default_from_email: str
    email_host_password: str
    email_host_port: int
    flutterwave_base_url: str
    flutterwave_payout_bank_code: str
    flutterwave_secret_key: str
    flutterwave_default_country: str
    flutterwave_default_currency: str
    

    model_config = SettingsConfigDict(env_file=".env")


settings = Settings()
