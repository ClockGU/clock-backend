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
from django.db import models

from faq.models import FaqHeading


class TestFaqHeadingModel:
    @pytest.mark.django_db
    def test_show_in_clock_field(self):
        heading = FaqHeading.objects.create(show_in_clock=True, prio_level=1)
        assert heading.show_in_clock is True

    @pytest.mark.django_db
    def test_show_in_supervisor_field(self):
        heading = FaqHeading.objects.create(show_in_supervisor=True, prio_level=1)
        assert heading.show_in_supervisor is True


class TestFaqHeadingFields:
    """
    This Testsuit summerizes the basic field tests:
    1. Do all fields exist
    2. Do all fields have the correct format/class instance
    """

    def test_model_has_id_field(self, faq_heading_model_class):
        assert hasattr(faq_heading_model_class, "id")

    def test_model_has_de_heading_field(self, faq_heading_model_class):
        assert hasattr(faq_heading_model_class, "de_heading")

    def test_model_has_en_heading_field(self, faq_heading_model_class):
        assert hasattr(faq_heading_model_class, "en_heading")

    def test_model_has_show_in_clock_field(self, faq_heading_model_class):
        assert hasattr(faq_heading_model_class, "show_in_clock")

    def test_model_has_show_in_supervisor_field(self, faq_heading_model_class):
        assert hasattr(faq_heading_model_class, "show_in_supervisor")

    def test_model_has_prio_level_field(self, faq_heading_model_class):
        assert hasattr(faq_heading_model_class, "prio_level")

    def test_field_type_id(self, faq_heading_model_class):
        assert isinstance(
            faq_heading_model_class._meta.get_field("id"), models.AutoField
        )

    def test_field_type_de_heading(self, faq_heading_model_class):
        assert isinstance(
            faq_heading_model_class._meta.get_field("de_heading"), models.CharField
        )

    def test_field_type_en_heading(self, faq_heading_model_class):
        assert isinstance(
            faq_heading_model_class._meta.get_field("en_heading"), models.CharField
        )

    def test_field_type_show_in_clock(self, faq_heading_model_class):
        assert isinstance(
            faq_heading_model_class._meta.get_field("show_in_clock"),
            models.BooleanField,
        )

    def test_field_type_show_in_supervisor(self, faq_heading_model_class):
        assert isinstance(
            faq_heading_model_class._meta.get_field("show_in_supervisor"),
            models.BooleanField,
        )

    def test_field_type_prio_level(self, faq_heading_model_class):
        assert isinstance(
            faq_heading_model_class._meta.get_field("prio_level"), models.IntegerField
        )


class TestFaqFields:
    """
    This Testsuit summerizes the basic field tests:
    1. Do all fields exist
    2. Do all fields have the correct format/class instance
    """

    def test_model_has_id_field(self, faq_model_class):
        assert hasattr(faq_model_class, "id")

    def test_model_has_de_question_field(self, faq_model_class):
        assert hasattr(faq_model_class, "de_question")

    def test_model_has_de_answer_field(self, faq_model_class):
        assert hasattr(faq_model_class, "de_answer")

    def test_model_has_en_question_field(self, faq_model_class):
        assert hasattr(faq_model_class, "en_question")

    def test_model_has_en_answer_field(self, faq_model_class):
        assert hasattr(faq_model_class, "en_answer")

    def test_model_has_faq_heading_field(self, faq_model_class):
        assert hasattr(faq_model_class, "faq_heading")

    def test_model_has_prioritization_field(self, faq_model_class):
        assert hasattr(faq_model_class, "prioritization")

    def test_field_type_id(self, faq_model_class):
        assert isinstance(faq_model_class._meta.get_field("id"), models.AutoField)

    def test_field_type_de_question(self, faq_model_class):
        assert isinstance(
            faq_model_class._meta.get_field("de_question"), models.CharField
        )

    def test_field_type_de_answer(self, faq_model_class):
        assert isinstance(
            faq_model_class._meta.get_field("de_answer"), models.TextField
        )

    def test_field_type_en_question(self, faq_model_class):
        assert isinstance(
            faq_model_class._meta.get_field("en_question"), models.CharField
        )

    def test_field_type_en_answer(self, faq_model_class):
        assert isinstance(
            faq_model_class._meta.get_field("en_answer"), models.TextField
        )

    def test_field_type_faq_heading(self, faq_model_class):
        assert isinstance(
            faq_model_class._meta.get_field("faq_heading"), models.ForeignKey
        )

    def test_field_type_prioritization(self, faq_model_class):
        assert isinstance(
            faq_model_class._meta.get_field("prioritization"), models.IntegerField
        )
