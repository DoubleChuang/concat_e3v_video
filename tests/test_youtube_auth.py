import io
import sys
from pathlib import Path

import httplib2
import pytest
from oauth2client.client import HttpAccessTokenRefreshError

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "youtube-upload"))

from youtube_upload import auth  # noqa: E402


class Resp:
    def __init__(self, status):
        self.status = status


class FakeCredentials:
    def __init__(self, expired=False):
        self.access_token = "old-token"
        self.access_token_expired = expired
        self.refreshes = 0
        self.raise_on_refresh = None

    def apply(self, headers):
        headers["Authorization"] = "Bearer " + self.access_token

    def refresh(self, http=None):
        self.refreshes += 1
        if self.raise_on_refresh is not None:
            raise self.raise_on_refresh
        self.access_token = "new-token"
        self.access_token_expired = False


class FakeStorage:
    def __init__(self):
        self.deleted = 0

    def delete(self):
        self.deleted += 1


class FakeHttp:
    def __init__(self, statuses):
        self._statuses = list(statuses)
        self.calls = []

    def request(
        self,
        uri,
        method="GET",
        body=None,
        headers=None,
        redirections=5,
        connection_type=None,
    ):
        data = body.read() if hasattr(body, "read") else body
        self.calls.append(
            {
                "authorization": (headers or {}).get("Authorization"),
                "data": data,
            }
        )
        return Resp(self._statuses.pop(0)), b""


class UnrewindableBody:
    """Stream body without seek/tell, like googleapiclient's _StreamSlice."""

    def __init__(self, data):
        self._inner = io.BytesIO(data)

    def read(self, n=-1):
        return self._inner.read(n)


def test_authorized_http_rewinds_rewindable_body_on_401():
    cred = FakeCredentials()
    http = FakeHttp([401, 200])
    auth._authorize_http(cred, FakeStorage(), http)
    stream = io.BytesIO(b"chunk-data")

    resp, _ = http.request("https://example/upload", method="PUT", body=stream, headers={})

    assert resp.status == 200
    assert [c["data"] for c in http.calls] == [b"chunk-data", b"chunk-data"]
    assert [c["authorization"] for c in http.calls] == [
        "Bearer old-token",
        "Bearer new-token",
    ]


def test_authorized_http_resends_bytes_body_on_401():
    cred = FakeCredentials()
    http = FakeHttp([401, 200])
    auth._authorize_http(cred, FakeStorage(), http)

    resp, _ = http.request("https://example/api", method="POST", body=b'{"a":1}', headers={})

    assert resp.status == 200
    assert [c["data"] for c in http.calls] == [b'{"a":1}', b'{"a":1}']
    assert http.calls[1]["authorization"] == "Bearer new-token"


def test_authorized_http_raises_for_unrewindable_body_on_401():
    cred = FakeCredentials()
    http = FakeHttp([401, 200])
    auth._authorize_http(cred, FakeStorage(), http)

    with pytest.raises(httplib2.HttpLib2Error):
        http.request("https://example/upload", method="PUT", body=UnrewindableBody(b"payload"), headers={})

    assert len(http.calls) == 1
    assert cred.refreshes == 1
    assert cred.access_token == "new-token"


def test_authorized_http_refreshes_before_request_when_expired():
    cred = FakeCredentials(expired=True)
    http = FakeHttp([200])
    auth._authorize_http(cred, FakeStorage(), http)

    http.request("https://example/api", headers={})

    assert cred.refreshes == 1
    assert http.calls[0]["authorization"] == "Bearer new-token"


def test_refresh_credentials_deletes_store_on_invalid_grant():
    cred = FakeCredentials()
    cred.raise_on_refresh = HttpAccessTokenRefreshError(
        "invalid_grant: Token has been expired or revoked."
    )
    storage = FakeStorage()

    with pytest.raises(auth.ReauthRequired):
        auth._refresh_credentials(cred, storage)

    assert storage.deleted == 1


def test_refresh_credentials_keeps_store_on_transient_failure():
    cred = FakeCredentials()
    cred.raise_on_refresh = HttpAccessTokenRefreshError("Invalid response 500.")
    storage = FakeStorage()

    with pytest.raises(HttpAccessTokenRefreshError):
        auth._refresh_credentials(cred, storage)

    assert storage.deleted == 0
