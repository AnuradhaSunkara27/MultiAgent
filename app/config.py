import os
from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    # Application Info
    APP_NAME: str = "Multi-Agent Natural Language to SQL Analytics"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"

    # Database Configuration (PostgreSQL primary, SQLite fallback for zero-friction local mode)
    DATABASE_URL: str = Field(
        default="postgresql://postgres:postgres@localhost:5432/ecommerce_db",
        description="Primary PostgreSQL connection string",
    )
    READONLY_DATABASE_URL: Optional[str] = Field(
        default="postgresql://readonly_user:readonly_pass@localhost:5432/ecommerce_db",
        description="Read-only PostgreSQL connection string for execution agent",
    )
    USE_SQLITE_FALLBACK: bool = Field(
        default=True,
        description="Fallback to local SQLite database if PostgreSQL connection fails",
    )
    SQLITE_PATH: str = Field(
        default="ecommerce.db",
        description="Path to local SQLite database when fallback is active",
    )

    # AWS Bedrock Configuration
    AWS_REGION: str = Field(default="us-east-1", description="AWS Region for Bedrock")
    AWS_ACCESS_KEY_ID: Optional[str] = Field(default=None, description="AWS Access Key ID")
    AWS_SECRET_ACCESS_KEY: Optional[str] = Field(default=None, description="AWS Secret Access Key")
    AWS_SESSION_TOKEN: Optional[str] = Field(default=None, description="AWS Session Token if applicable")
    BEDROCK_MODEL_ID: str = Field(
        default="anthropic.claude-3-5-sonnet-20241022-v2:0",
        description="Amazon Bedrock Claude Model ID",
    )

    # LLM Mode ('bedrock', 'mock', 'local')
    LLM_PROVIDER: str = Field(
        default="bedrock",
        description="LLM provider: 'bedrock' or 'mock' (mock provides deterministic, high-accuracy offline responses)",
    )

    # LangSmith Observability
    LANGCHAIN_TRACING_V2: str = Field(default="false", description="Enable LangSmith Tracing")
    LANGCHAIN_ENDPOINT: str = Field(
        default="https://api.smith.langchain.com",
        description="LangSmith API endpoint",
    )
    LANGCHAIN_API_KEY: Optional[str] = Field(default=None, description="LangSmith API Key")
    LANGCHAIN_PROJECT: str = Field(
        default="multi-agent-nl-sql-ecommerce",
        description="LangSmith Project Name",
    )

    # Query Execution & Security Limits
    MAX_RETRIES: int = Field(default=3, description="Maximum SQL Writer correction attempts")
    MAX_ROWS: int = Field(default=100, description="Strict maximum rows returned by executor")
    QUERY_TIMEOUT_SECONDS: int = Field(default=15, description="Query execution timeout in seconds")

    # API Configuration
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


settings = Settings()
