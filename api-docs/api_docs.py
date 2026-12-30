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

from django.urls import path, re_path, reverse_lazy
from drf_spectacular.extensions import OpenApiViewExtension
from drf_spectacular.renderers import OpenApiJsonRenderer2, OpenApiYamlRenderer2
from drf_spectacular.utils import OpenApiResponse, extend_schema, extend_schema_view
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)


class DjoserUserSchema(OpenApiViewExtension):
    target_class = "djoser.views.UserViewSet"

    def view_replacement(self):
        # Djoser uses these serializers for input only. Successful actions return no body.
        @extend_schema_view(
            activation=extend_schema(responses={204: None}),
            resend_activation=extend_schema(
                responses={
                    204: OpenApiResponse(
                        description="Activation email sending is enabled."
                    ),
                    400: OpenApiResponse(
                        description=(
                            "Missing or invalid email returns JSON field errors. "
                            "For a valid email, the response body is empty if "
                            "activation emails are disabled (the default)."
                        ),
                        response={
                            "type": "object",
                            "required": ["email"],
                            "properties": {
                                "email": {"type": "array", "items": {"type": "string"}}
                            },
                        },
                    ),
                }
            ),
            set_password=extend_schema(responses={204: None}),
            reset_password=extend_schema(responses={204: None}),
            reset_password_confirm=extend_schema(responses={204: None}),
            set_username=extend_schema(responses={204: None}),
            reset_username=extend_schema(responses={204: None}),
            reset_username_confirm=extend_schema(responses={204: None}),
        )
        class UserViewSet(self.target):
            pass

        return UserViewSet


class ClockSchemaView(SpectacularAPIView):
    renderer_classes = [OpenApiJsonRenderer2, OpenApiYamlRenderer2]

    def get_format_suffix(self, **kwargs):
        # The existing schema-json URL includes the dot in its format argument.
        return kwargs["format"].lstrip(".")


app_name = "api_docs"
schema_url = reverse_lazy("api_docs:schema-json", kwargs={"format": ".json"})
urlpatterns = [
    re_path(
        r"^swagger(?P<format>\.json|\.yaml)$",
        ClockSchemaView.as_view(),
        name="schema-json",
    ),
    path(
        "swagger/",
        SpectacularSwaggerView.as_view(url=schema_url),
        name="schema-swagger-ui",
    ),
    path("redoc/", SpectacularRedocView.as_view(url=schema_url), name="schema-redoc"),
]
