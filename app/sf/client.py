import httpx, time, os
from app.core.config import settings
import jwt

BASE = settings.SF_DOMAIN

class SFClient:
    def __init__(self):
        self.token = self._jwt_bearer()
        self.h = {"Authorization": f"Bearer {self.token}"}


    def _jwt_bearer(self):
        payload = {
            "iss": settings.SF_CONSUMER_KEY,
            "sub": settings.SF_USERNAME,
            "aud": BASE,
            "exp": int(time.time()) + 300,
        }
        key = open(settings.SF_PRIVATE_KEY_PATH, "r").read()
        token = jwt.encode(payload, key, algorithm="RS256")
        r = httpx.post(f"{BASE}/services/oauth2/token",
                data={"grant_type":"urn:ietf:params:oauth:grant-type:jwt-bearer","assertion":token})
        r.raise_for_status()
        return r.json()["access_token"]


    def tooling(self, q: str):
        r = httpx.get(f"{BASE}/services/data/v61.0/tooling/query", params={"q": q}, headers=self.h)
        if r.status_code >= 400:
            print("Tooling error payload:", r.text)
        r.raise_for_status()
        return r.json()


    def soql(self, q: str):
        r = httpx.get(f"{BASE}/services/data/v61.0/query", params={"q": q}, headers=self.h)
        r.raise_for_status()
        return r.json()