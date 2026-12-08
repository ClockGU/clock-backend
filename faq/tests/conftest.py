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
from rest_framework.test import APIClient

from faq.models import Faq, FaqHeading

# This conftest file provides all necessary test data concerning the faq app.


@pytest.fixture
def client():
    return APIClient()


@pytest.fixture
def faq_heading_model_class():
    return FaqHeading


@pytest.fixture
def faq_model_class():
    return Faq


@pytest.fixture
def clock_heading_object():
    return FaqHeading.objects.create(
        show_in_clock=True, show_in_supervisor=False, prio_level=1
    )


@pytest.fixture
def supervisor_heading_object():
    return FaqHeading.objects.create(
        show_in_clock=False, show_in_supervisor=True, prio_level=1
    )


@pytest.fixture
def clock_faq_object(clock_heading_object):
    return Faq.objects.create(faq_heading=clock_heading_object, prioritization=1)


@pytest.fixture
def supervisor_faq_object(supervisor_heading_object):
    return Faq.objects.create(faq_heading=supervisor_heading_object, prioritization=1)
