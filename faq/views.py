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

from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.viewsets import ReadOnlyModelViewSet

from faq.models import Faq
from faq.serializers import FaqSerializer

PROJECTS = {"clock", "supervisor"}


class FaqsViewSet(ReadOnlyModelViewSet):
    queryset = Faq.objects.all()
    serializer_class = FaqSerializer
    name = "faqs"
    permission_classes = [AllowAny]

    @extend_schema(
        parameters=[
            OpenApiParameter(
                "project", location=OpenApiParameter.PATH, enum=sorted(PROJECTS)
            )
        ],
        responses=FaqSerializer(many=True),
    )
    @action(
        detail=False,
        methods=[
            "GET",
        ],
        url_name="get_faqs",
        url_path="projects/(?P<project>[^/.]+)",
    )
    def get_faqs(self, request, project, *args, **kwargs):
        if project not in PROJECTS:
            return Response({"detail": "Project not found"}, 404)
        queryset = self.get_queryset()
        filters = {"faq_heading__show_in_{}".format(project): True}
        instances = queryset.filter(**filters)
        serializer = self.get_serializer(instances, many=True)
        return Response(serializer.data)
