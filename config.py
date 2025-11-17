import logging
import os
from functools import lru_cache
from typing import Optional

from dotenv import load_dotenv

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

load_dotenv()


class Settings:
    def __init__(self) -> None:
        logger.info("Loading application settings from environment")
        self.database_url = self._get_env("DATABASE_URL")
        self.workos_api_key = self._get_env("WORKOS_API_KEY")
        self.workos_client_id = self._get_env("WORKOS_CLIENT_ID")
        self.workos_organization_id = self._get_env("WORKOS_ORGANIZATION_ID")
        self.jwt_secret_key = self._get_env("JWT_SECRET_KEY")
        self.jwt_algorithm = os.getenv("JWT_ALGORITHM", "HS256")
        self.jwt_access_token_expires_seconds = int(
            os.getenv("JWT_ACCESS_TOKEN_EXPIRES_SECONDS", "3600")
        )
        self.aws_region = (
            os.getenv("APP_AWS_REGION") or os.getenv("AWS_REGION") or "ap-south-1"
        )
        self.aws_access_key_id: Optional[str] = os.getenv("AWS_ACCESS_KEY_ID")
        self.aws_secret_access_key: Optional[str] = os.getenv("AWS_SECRET_ACCESS_KEY")
        self.s3_bucket_name = self._get_env("S3_BUCKET_NAME")
        self.cloudfront_domain = self._get_env("CLOUDFRONT_DOMAIN")
        self.presigned_url_expires_seconds = int(
            os.getenv("PRESIGNED_URL_EXPIRES_SECONDS", "900")
        )
        self.environment = os.getenv("ENVIRONMENT", "dev")
        self.workos_webhook_secret = self._get_env("WORKOS_WEBHOOK_SECRET")

    @staticmethod
    def _get_env(key: str) -> str:
        value = os.getenv(key)
        if value is None or value == "":
            logger.warning("Environment variable %s is not set", key)
            return ""
        return value


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
