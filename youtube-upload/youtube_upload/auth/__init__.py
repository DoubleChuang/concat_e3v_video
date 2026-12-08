"""Wrapper for Google OAuth2 API."""

import logging

import googleapiclient.discovery
import httplib2
import oauth2client

from youtube_upload.auth import browser
from youtube_upload.auth import console
from oauth2client import client
from oauth2client import file

logger = logging.getLogger(__name__)

YOUTUBE_UPLOAD_SCOPE = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube"]

_STREAM_PROPERTIES = ("read", "seek", "tell")


class ReauthRequired(Exception):
    """Stored YouTube credentials are permanently invalid and must be recreated."""


def _get_credentials_interactively(flow, storage, get_code_callback):
    """Return the credentials asking the user."""
    logger.info("starting interactive YouTube authorization")
    flow.redirect_uri = oauth2client.client.OOB_CALLBACK_URN
    authorize_url = flow.step1_get_authorize_url()
    code = get_code_callback(authorize_url)
    if code:
        credential = flow.step2_exchange(code, http=None)
        storage.put(credential)
        credential.set_store(storage)
        logger.info("interactive YouTube authorization succeeded")
        return credential


def _get_credentials(flow, storage, get_code_callback):
    """Return the user credentials. If not found, run the interactive flow."""
    existing_credentials = storage.get()
    if existing_credentials and not existing_credentials.invalid:
        return existing_credentials
    else:
        return _get_credentials_interactively(flow, storage, get_code_callback)


def _delete_stored_credentials(storage):
    try:
        storage.delete()
    except Exception:
        logger.exception("failed to delete invalid YouTube credentials file")


def _refresh_credentials(credentials, storage):
    """Refresh credentials, turning permanent failures into ReauthRequired."""
    logger.info("refreshing YouTube access token")
    try:
        credentials.refresh(httplib2.Http())
    except client.AccessTokenRefreshError as exc:
        if "invalid_grant" in str(exc).lower():
            logger.warning(
                "stored YouTube authorization is no longer valid (%s); "
                "clearing it so the user can re-authorize",
                exc,
            )
            _delete_stored_credentials(storage)
            raise ReauthRequired(str(exc)) from exc
        logger.warning("temporary YouTube token refresh failure: %s", exc)
        raise


def _stream_position(body):
    if all(getattr(body, prop, None) for prop in _STREAM_PROPERTIES):
        try:
            return body.tell()
        except (OSError, ValueError):
            return None
    return None


def _is_stream(body):
    return body is not None and hasattr(body, "read")


def _authorize_http(credentials, storage, http):
    """Authorize httplib2.Http, refreshing tokens on expiry and 401 responses.

    Unlike oauth2client.transport.wrap_http_for_auth, a 401 retry with a body
    stream that cannot be rewound raises httplib2.HttpLib2Error instead of
    silently sending an empty body. Resumable uploads catch that error and
    resume from the server-reported offset.
    """
    orig_request = http.request

    def new_request(uri, method="GET", body=None, headers=None,
                    redirections=httplib2.DEFAULT_MAX_REDIRECTS,
                    connection_type=None):
        headers = {} if headers is None else dict(headers)
        if not credentials.access_token or credentials.access_token_expired:
            _refresh_credentials(credentials, storage)
        credentials.apply(headers)
        body_position = _stream_position(body)

        resp, content = orig_request(
            uri, method=method, body=body, headers=headers,
            redirections=redirections, connection_type=connection_type)

        # A stored token may expire between the time it is retrieved and the
        # time the request is made, so we may need to try twice.
        for _ in range(2):
            if resp.status != 401:
                break
            _refresh_credentials(credentials, storage)
            credentials.apply(headers)
            if _is_stream(body) and body_position is None:
                raise httplib2.HttpLib2Error(
                    "refreshed access token after a 401, but the request body "
                    "cannot be rewound; retry the upload to resume"
                )
            if body_position is not None:
                body.seek(body_position)
            resp, content = orig_request(
                uri, method=method, body=body, headers=headers,
                redirections=redirections, connection_type=connection_type)

        return resp, content

    http.request = new_request
    http.request.credentials = credentials
    return http


def get_resource(client_secrets_file, credentials_file, get_code_callback):
    """Authenticate and return a googleapiclient.discovery.Resource object."""
    logger.info(
        "YouTube auth: client_secrets=%s credentials=%s",
        client_secrets_file,
        credentials_file,
    )
    get_flow = oauth2client.client.flow_from_clientsecrets
    flow = get_flow(client_secrets_file, scope=YOUTUBE_UPLOAD_SCOPE)
    storage = oauth2client.file.Storage(credentials_file)
    credentials = _get_credentials(flow, storage, get_code_callback)
    if credentials:
        logger.info(
            "YouTube credentials loaded: invalid=%s access_token_expired=%s "
            "token_expiry=%s",
            credentials.invalid,
            credentials.access_token_expired,
            credentials.token_expiry,
        )
        if credentials.access_token_expired:
            _refresh_credentials(credentials, storage)
        httplib = httplib2.Http()
        httplib.redirect_codes = httplib.redirect_codes - {308}
        http = _authorize_http(credentials, storage, httplib)
        return googleapiclient.discovery.build("youtube", "v3", http=http)
