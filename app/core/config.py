from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    PROJECT_NAME: str = "Content Factory"
    VERSION: str = "1.0.0"
    OLLAMA_BASE_URL: str
    DEFAULT_LLM_MODEL: str
    
    COMFYUI_BASE_URL: str
    OUTPUT_DIR: str = "./data/images"

    model_config = SettingsConfigDict(env_file=".env")

settings = Settings()