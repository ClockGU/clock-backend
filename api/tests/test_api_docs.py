"""
Clock - Master your timesheets
Copyright (C) 2023  Johann Wolfgang Goethe-Universität Frankfurt am Main

This program is free software: you can redistribute it and/or modify it under the terms of the
GNU Affero General Public License as published by the Free Software Foundation, either version 3 of
the License, or (at your option) any later version.

This program is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without
even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU Affero General Public License for more details.

You should have received a copy of the GNU Affero General Public License
along with this program.  If not, see <https://github.com/ClockGU/clock-backend/blob/master/licenses/>.
"""

import json
import re
from unittest.mock import patch

import pytest
import yaml
from django.conf import settings as django_settings
from django.contrib.auth.tokens import default_token_generator
from django.urls import reverse
from djoser.utils import encode_uid
from drf_spectacular.validation import validate_schema
from jsonschema import validate
from rest_framework.schemas.generators import EndpointEnumerator

from api.models import ClockedInShift, Contract, Shift

OWNER_FIELDS = {"user", "created_by", "modified_by"}


def test_public_openapi_schema(client):
    schemas = []
    for suffix, parse in ((".json", json.loads), (".yaml", yaml.safe_load)):
        url = reverse("api_docs:schema-json", kwargs={"format": suffix})
        assert url == f"/swagger{suffix}"
        response = client.get(url)
        assert response.status_code == 200
        assert response["Content-Type"].split(";")[0] == f"application/{suffix[1:]}"
        schemas.append(parse(response.content))

    schema, yaml_schema = schemas
    assert schema == yaml_schema
    assert schema["openapi"].startswith("3.")
    validate_schema(schema)
    assert schema["info"]["title"] == "Clock API"
    assert schema["info"]["version"] == "v1.0"

    paths = schema["paths"]
    assert (
        "application/pdf"
        in paths["/reports/{id}/export/"]["get"]["responses"]["200"]["content"]
    )
    assert "text/json" in paths["/gdpr/"]["get"]["responses"]["200"]["content"]
    assert (
        "application/json" in paths["/feedback/"]["post"]["responses"]["200"]["content"]
    )
    assert "get" in paths["/auth/o/authorize/"]
    assert (
        schema["components"]["schemas"]["Shift"]["properties"]["tags"]["type"]
        == "array"
    )


def test_supervisor_references_require_a_json_array(client):
    paths = client.get("/swagger.json").json()["paths"]
    operation = paths["/supervisor/references/validate"]["post"]
    content = operation["requestBody"]["content"]
    assert set(content) == {"application/json"}
    expected = {"type": "array", "items": {"type": "string"}}
    assert content["application/json"]["schema"] == expected
    response = operation["responses"]["200"]["content"]["application/json"]
    assert response["schema"] == expected


@pytest.mark.parametrize(
    "path, required_field",
    [
        ("/contracts/", "reference"),
        ("/shifts/", "tags"),
        ("/clockedinshifts/", "started"),
    ],
)
def test_documented_write_fields(client, path, required_field):
    schema = client.get("/swagger.json").json()
    detail = path + "{id}/"
    for method, url in (("post", path), ("put", detail), ("patch", detail)):
        body = schema["paths"][url][method]["requestBody"]
        assert set(body["content"]) == {"application/json"}
        ref = body["content"]["application/json"]["schema"]["$ref"]
        component = schema["components"]["schemas"][ref.split("/")[-1]]
        assert OWNER_FIELDS.isdisjoint(component["properties"])
        assert OWNER_FIELDS.isdisjoint(component.get("required", []))
        if method == "patch":
            assert not component.get("required")
        else:
            assert required_field in component["required"]


@pytest.mark.django_db
def test_clocked_in_shift_responses(client, user_object_jwt):
    url = "/clockedinshifts/"
    schema = client.get("/swagger.json").json()
    responses = schema["paths"][url]["get"]["responses"]
    success = responses["200"]["content"]["application/json"]["schema"]
    assert success == {"$ref": "#/components/schemas/ClockedInShift"}

    client.credentials(HTTP_AUTHORIZATION=f"Bearer {user_object_jwt}")
    response = client.get(url)
    assert response.status_code == 404
    assert response["Content-Type"] == "application/json"
    error = responses["404"]["content"]["application/json"]["schema"]
    assert "detail" in error["required"]
    assert error["properties"]["detail"]["type"] == "string"
    validate(response.json(), error)


@pytest.mark.freeze_time("2019-01-30")
@pytest.mark.django_db
@pytest.mark.parametrize(
    "path, model, fixture, patch_field",
    [
        ("/contracts/", Contract, "valid_contract_json", "name"),
        ("/shifts/", Shift, "valid_shift_json", "note"),
        ("/clockedinshifts/", ClockedInShift, "valid_clockedinshift_json", "started"),
    ],
)
def test_writes_use_authenticated_user(
    request, client, user_object, user_object_jwt, path, model, fixture, patch_field
):
    data = request.getfixturevalue(fixture).copy()
    for field in OWNER_FIELDS | {"created_at", "modified_at"}:
        data.pop(field, None)
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {user_object_jwt}")
    response = client.post(path, data, format="json")
    assert response.status_code == 201
    assert OWNER_FIELDS.isdisjoint(response.json())
    obj = model.objects.get(pk=response.json()["id"])
    assert obj.user_id == obj.created_by_id == obj.modified_by_id == user_object.pk

    detail = f"{path}{obj.pk}/"
    assert client.put(detail, data, format="json").status_code == 200
    partial = {patch_field: data[patch_field]}
    assert client.patch(detail, partial, format="json").status_code == 200
    obj.refresh_from_db()
    assert obj.user_id == obj.created_by_id == obj.modified_by_id == user_object.pk


def test_documented_authentication(client):
    schema = client.get("/swagger.json").json()
    schemes = schema["components"]["securitySchemes"]
    assert schemes["jwtAuth"]["type"] == "http"
    assert schemes["jwtAuth"]["scheme"] == "bearer"
    cookie = schemes["jwtCookieAuth"]
    assert cookie["type"] == "apiKey"
    assert cookie["in"] == "cookie"
    assert cookie["name"] == django_settings.JWT_AUTH_COOKIE

    public = set()
    for path, operations in schema["paths"].items():
        for method, operation in operations.items():
            security = operation.get("security", schema.get("security", []))
            if not security or {} in security:
                public.add((method, path))
            else:
                # Separate requirements allow either JWT transport independently.
                assert {"jwtAuth": []} in security, (method, path)
                assert {"jwtCookieAuth": []} in security, (method, path)

    # Every other operation, including downloads and supervisor data, requires auth.
    assert public == {
        ("get", "/auth/o/authorize/"),
        ("get", "/faqs/"),
        ("get", "/faqs/{id}/"),
        ("get", "/faqs/projects/{project}/"),
        ("post", "/auth/jwt/create/"),
        ("post", "/auth/jwt/refresh/"),
        ("post", "/auth/jwt/verify/"),
        ("post", "/auth/o/token/"),
        ("post", "/auth/users/"),
        ("post", "/auth/users/activation/"),
        ("post", "/auth/users/resend_activation/"),
        ("post", "/auth/users/reset_email/"),
        ("post", "/auth/users/reset_email_confirm/"),
        ("post", "/auth/users/reset_password/"),
        ("post", "/auth/users/reset_password_confirm/"),
        ("post", "/feedback/"),
        ("post", "/supervisor/auth/o/token/"),
    }


def test_documented_operations_match_routes(client):
    paths = client.get("/swagger.json").json()["paths"]

    def normalize(path):
        return re.sub(r"{[^}]+}", "{}", path)

    documented = {
        (normalize(path), method)
        for path, operations in paths.items()
        for method in operations
    }
    routed = {
        (normalize(path), method.lower())
        for path, method, _ in EndpointEnumerator().get_api_endpoints()
        if path not in ("/swagger/", "/swagger{format}", "/redoc/")
    }
    assert documented == routed


@pytest.mark.parametrize(
    "name, url",
    [("schema-swagger-ui", "/swagger/"), ("schema-redoc", "/redoc/")],
)
def test_public_api_documentation(client, name, url):
    assert reverse(f"api_docs:{name}") == url
    response = client.get(url)
    assert response.status_code == 200
    assert response["Content-Type"].startswith("text/html")
    assert b"/swagger.json" in response.content
    assert b"drf_spectacular_sidecar" in response.content


@pytest.mark.parametrize(
    "method, url",
    [
        ("GET", "/contracts/"),
        ("GET", "/gdpr/"),
        ("GET", "/reports/00000000-0000-0000-0000-000000000000/export/"),
        ("POST", "/supervisor/verify/"),
        ("GET", "/supervisor/reports/1/2026/"),
        ("POST", "/supervisor/references/validate"),
    ],
)
def test_api_still_requires_authentication(client, method, url):
    with patch("supervisor_api.views.requests.get") as remote:
        assert client.generic(method, url).status_code == 401
    remote.assert_not_called()


@pytest.mark.django_db
def test_only_supervisors_can_access_supervisor_data(client, user_object):
    client.force_authenticate(user_object)
    reports = "/supervisor/reports/1/2026/"
    references = "/supervisor/references/validate"
    with patch("supervisor_api.views.requests.get") as remote:
        assert client.get(reports).status_code == 403
        assert client.post(references, [], format="json").status_code == 403
        remote.assert_not_called()

        user_object.is_supervisor = True
        remote.return_value.json.return_value = []
        assert client.get(reports).status_code == 200
        remote.assert_called_once()
        assert client.post(references, [], format="json").status_code == 200


def test_missing_redirect_uri_is_bad_request(client):
    with patch("api.oauth.providers.goetheuni.views.GoetheUniOAuth2Adapter") as adapter:
        response = client.get(reverse("api:gotheuni_auth"))
    adapter.assert_not_called()
    assert response.status_code == 400
    assert response.content == b""


def test_feedback_accepts_anonymous_requests(client, mailoutbox):
    data = {
        "name": "Example",
        "email": "example@example.org",
        "title": "Feedback",
        "message": "Documentation test",
    }
    response = client.post("/feedback/", data, format="json")
    assert response.status_code == 200
    assert response["Content-Type"] == "application/json"
    assert len(mailoutbox) == 1


@pytest.mark.django_db
@pytest.mark.parametrize("transport", ["header", "cookie"])
def test_gdpr_export_media_type(client, user_object_jwt, transport):
    if transport == "header":
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {user_object_jwt}")
    else:
        client.cookies[django_settings.JWT_AUTH_COOKIE] = user_object_jwt
    response = client.get("/gdpr/")
    assert response.status_code == 200
    assert response["Content-Type"] == "text/json"


@pytest.mark.django_db
@pytest.mark.parametrize(
    "action",
    [
        "activation",
        "resend_activation",
        "set_password",
        "reset_password",
        "reset_password_confirm",
        "set_email",
        "reset_email",
        "reset_email_confirm",
    ],
)
def test_djoser_no_content(client, user_object, action, settings, mailoutbox):
    url = f"/auth/users/{action}/"
    schema = client.get("/swagger.json").json()
    operation = schema["paths"][url]["post"]
    assert "application/json" in operation["requestBody"]["content"]
    requires_auth = action in {"set_password", "set_email"}

    if action in {"activation", "resend_activation"}:
        user_object.is_active = False
        user_object.save()

    if requires_auth:
        assert client.post(url).status_code == 401
        client.force_authenticate(user_object)
        data = {"current_password": "Test_password"}
    elif action == "activation" or action.endswith("_confirm"):
        data = {
            "uid": encode_uid(user_object.pk),
            "token": default_token_generator.make_token(user_object),
        }
    else:
        # Enable the mail flows only for this test. Django uses its in-memory outbox.
        settings.DJOSER = {
            **settings.DJOSER,
            "SEND_ACTIVATION_EMAIL": True,
            "ACTIVATION_URL": "activate/{uid}/{token}",
            "PASSWORD_RESET_CONFIRM_URL": "password/{uid}/{token}",
            "USERNAME_RESET_CONFIRM_URL": "email/{uid}/{token}",
        }
        data = {"email": user_object.email}

    if action in {"set_password", "reset_password_confirm"}:
        data["new_password"] = "Another-Test-Password-42"
    if action in {"set_email", "reset_email_confirm"}:
        data["new_email"] = "updated@example.org"

    response = client.post(url, data, format="json")
    assert response.status_code == 204
    assert response.content == b""
    if "email" in data:
        assert len(mailoutbox) == 1
        assert mailoutbox[0].to == [user_object.email]
    responses = operation["responses"]
    assert {code for code in responses if code.startswith("2")} == {"204"}
    assert "content" not in responses["204"]


def test_resend_activation_error_schema(client):
    schema = client.get("/swagger.json").json()
    operation = schema["paths"]["/auth/users/resend_activation/"]["post"]
    error = operation["responses"]["400"]
    body = error["content"]["application/json"]["schema"]
    assert body["type"] == "object"
    assert "email" in body["required"]
    assert body["properties"]["email"] == {"type": "array", "items": {"type": "string"}}


@pytest.mark.django_db
@pytest.mark.parametrize("enabled", [False, True], ids=["disabled", "enabled"])
@pytest.mark.parametrize("email_case", ["valid", "missing", "invalid"])
def test_resend_activation(
    client, user_object, settings, mailoutbox, enabled, email_case
):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    settings.DJOSER = {
        **settings.DJOSER,
        "SEND_ACTIVATION_EMAIL": enabled,
        "ACTIVATION_URL": "activate/{uid}/{token}",
    }
    user_object.is_active = False
    user_object.save()
    data = {
        "valid": {"email": user_object.email},
        "missing": {},
        "invalid": {"email": "invalid"},
    }[email_case]
    url = "/auth/users/resend_activation/"
    responses = client.get("/swagger.json").json()["paths"][url]["post"]["responses"]
    response = client.post(url, data, format="json")
    documented = responses[str(response.status_code)]

    if email_case == "valid":
        assert response.status_code == (204 if enabled else 400)
        assert response.content == b""
        assert "Content-Type" not in response
        if enabled:
            assert "content" not in documented
        else:
            assert "empty" in documented["description"].lower()
    else:
        assert response.status_code == 400
        assert response["Content-Type"] == "application/json"
        payload = response.json()
        validate(payload, documented["content"][response["Content-Type"]]["schema"])
        errors = payload["email"]
        assert isinstance(errors, list) and errors
        assert all(isinstance(message, str) and message for message in errors)

    if enabled and email_case == "valid":
        assert len(mailoutbox) == 1
        assert mailoutbox[0].to == [user_object.email]
    else:
        assert not mailoutbox
