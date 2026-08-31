import os
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    openrouter_api_key: str = os.getenv("OPENROUTER_API_KEY", "")
    openrouter_model: str = os.getenv("OPENROUTER_MODEL", "google/gemini-2.5-flash")

    fx5u_ip: str = os.getenv("FX5U_IP", "192.168.0.250")
    robot_ip: str = os.getenv("ROBOT_IP", "192.168.0.251")

    kb_cache_path: str = os.getenv("KB_CACHE_PATH", "robot_kb_cache.json")

    # First admin account, auto-created on first run if no users exist yet.
    default_admin_username: str = os.getenv("IRIS_ADMIN_USER", "admin")
    default_admin_password: str = os.getenv("IRIS_ADMIN_PASS", "change-this-password")

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
