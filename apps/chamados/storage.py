
import os
import requests

from urllib.parse import quote
from django.core.files.storage import Storage
from django.core.files.base import ContentFile
from django.core.exceptions import ImproperlyConfigured


class SupabaseStorage(Storage):

    def __init__(self):
        self.base_url = os.environ.get(
            "SUPABASE_URL", ""
        ).rstrip("/")

        self.key = os.environ.get(
            "SUPABASE_SECRET_KEY", ""
        )

        self.bucket = os.environ.get(
            "SUPABASE_BUCKET", "anexos"
        )

        if not self.base_url or not self.key:
            raise ImproperlyConfigured(
                "Credenciais do Supabase não configuradas."
            )

    def _url(self, name):
        path = quote(name, safe="/")
        bucket = quote(self.bucket, safe="")

        return (
            f"{self.base_url}/storage/v1/object/"
            f"{bucket}/{path}"
        )

    def _headers(self):
        headers = {
            "apikey": self.key,
        }
        if not self.key.startswith("sb_secret_"):
            headers["Authorization"] = f"Bearer {self.key}"

        return headers

    def _save(self, name, content):
        content.seek(0)

        response = requests.post(
            self._url(name),
            headers={
                **self._headers(),
                "Content-Type": (
                    getattr(
                        content,
                        "content_type",
                        "application/octet-stream"
                    )
                ),
            },
            data=content.read(),
            timeout=30,
        )

        response.raise_for_status()

        return name

    def _open(self, name, mode="rb"):
        response = requests.get(
            (
                f"{self.base_url}/storage/v1/object/authenticated/"
                f"{quote(self.bucket, safe='')}/"
                f"{quote(name, safe='/')}"
            ),
            headers=self._headers(),
            timeout=30,
        )

        response.raise_for_status()

        return ContentFile(response.content, name=name)

    def exists(self, name):
        response = requests.head(
            self._url(name),
            headers=self._headers(),
            timeout=15,
        )

        if response.status_code in (400, 404):
            return False

        response.raise_for_status()
        return True

    def url(self, name):
        raise NotImplementedError(
            "Anexos privados devem ser acessados "
            "por uma view autenticada do Django."
        )
