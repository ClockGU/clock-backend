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

import pytest
from django.urls import reverse


class TestFaqsApiEndpoint:
    @pytest.mark.django_db
    def test_list_returns_all_faqs(
        self, client, clock_faq_object, supervisor_faq_object
    ):
        response = client.get(path=reverse("faq:faqs-list"))
        assert response.status_code == 200
        ids = [faq["id"] for faq in response.data]
        assert sorted(ids) == sorted([clock_faq_object.id, supervisor_faq_object.id])

    @pytest.mark.django_db
    def test_show_in_clock_filter(
        self, client, clock_faq_object, supervisor_faq_object
    ):
        response = client.get(
            path=reverse("faq:faqs-get_faqs", kwargs={"project": "clock"})
        )
        assert response.status_code == 200
        ids = [faq["id"] for faq in response.data]
        assert clock_faq_object.id in ids
        assert supervisor_faq_object.id not in ids

    @pytest.mark.django_db
    def test_show_in_supervisor_filter(
        self, client, clock_faq_object, supervisor_faq_object
    ):
        response = client.get(
            path=reverse("faq:faqs-get_faqs", kwargs={"project": "supervisor"})
        )
        assert response.status_code == 200
        ids = [faq["id"] for faq in response.data]
        assert supervisor_faq_object.id in ids
        assert clock_faq_object.id not in ids
