from pydantic import BaseModel
import os


class Settings(BaseModel):
    SF_DOMAIN: str = os.getenv("SF_DOMAIN", "https://poojatest-dev-ed.my.salesforce.com")
    SF_USERNAME: str = os.getenv("SF_USERNAME", "poojaba@testsales.com")
    SF_CONSUMER_KEY: str = os.getenv("SF_CONSUMER_KEY", "3MVG9d8..z.hDcPLNBgEwfp.dDRHYHWTaqoVG24Rz4TzEkqSzNb695tiE1U4Ihc7CrQC3Bx8N6QVKtR1k2yG9")
    SF_PRIVATE_KEY_PATH: str = os.getenv("SF_PRIVATE_KEY_PATH", "certs/server_pkcs8.key")
    DB_URL: str = os.getenv("DB_URL", "sqlite:///./smartmeta.db")
    EMBED_MODEL: str = os.getenv("EMBED_MODEL", "all-MiniLM-L6-v2")


settings = Settings()