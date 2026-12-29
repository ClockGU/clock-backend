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

import datetime
from hashlib import sha256
from itertools import groupby, pairwise

import requests
from dateutil.relativedelta import relativedelta
from django.conf import settings
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.urls import reverse
from django.utils import timezone
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _

from api.models import ClockedInShift, Contract, Report, Shift, User


@admin.action(description="Unlock selected reports")
def unlock_reports(modeladmin, request, queryset):
    if modeladmin.model != Report:
        raise Exception("Unlocking reports is only allowed for Report model")
    hash = bytes(settings.ADMIN_KEYWORD, "utf-8") + bytes(
        settings.TIME_VAULT_API_KEY, "utf-8"
    )
    hashed_key = sha256(hash).hexdigest()

    # Check if all reports belong to the same contract
    g = groupby(map(lambda x: x.contract, queryset))
    if not (next(g, True) and not next(g, False)):
        modeladmin.message_user(
            request, "Selected reports belong to different contracts.", level="error"
        )
        return

    # Check if selected reports are consecutive months
    d = map(lambda x: x.month_year, queryset)
    diffs = all([a + relativedelta(months=1) == b for a, b in pairwise(d)])
    if not diffs:
        modeladmin.message_user(
            request, "Selected reports are not form consecutive months.", level="error"
        )
        return

    # Check if locked months after the last selected report exist
    locked_shifts_after = Shift.objects.filter(
        contract=queryset.last().contract,
        started__date__gte=queryset.last().month_year + relativedelta(months=1),
        locked=True,
    )
    if locked_shifts_after.exists():
        modeladmin.message_user(
            request,
            "There are locked shifts after the selected reports. Please unlock them first.",
            level="error",
        )
        return

    deleted_reports = 0
    for report in queryset:
        response = requests.delete(
            url=f"{settings.TIME_VAULT_URL}/delete/{report.contract.reference}/{report.month_year.month}/{report.month_year.year}",
            headers={"X-API-KEY": hashed_key},
        )

        if response.status_code == 410:
            modeladmin.message_user(
                request, "The report was already deleted.", level="warning"
            )
            break
        elif response.status_code != 204:
            modeladmin.message_user(
                request,
                f"An error occurred while deleting the report: {response.content}",
                level="error",
            )
        else:
            Shift.objects.filter(
                contract=report.contract,
                started__month=report.month_year.month,
                started__year=report.month_year.year,
            ).update(locked=False)
            deleted_reports += 1
    modeladmin.message_user(request, f"{deleted_reports} reports deleted.")


class ShiftMonthYearFilter(admin.SimpleListFilter):
    """
    Filter for Shifts by month and year.
    """

    title = _("Month and Year")
    parameter_name = "month"

    def lookups(self, request, model_admin):
        """
        Returns a list of tuples. The first element in each tuple is the coded value
        for the option that will appear in the URL query. The second element is the
        human-readable name for the option that will appear in the right sidebar.
        """
        return (
            ("1", _("January")),
            ("2", _("February")),
            ("3", _("March")),
            ("4", _("April")),
            ("5", _("May")),
            ("6", _("June")),
            ("7", _("July")),
            ("8", _("August")),
            ("9", _("September")),
            ("10", _("October")),
            ("11", _("November")),
            ("12", _("December")),
        )

    def queryset(self, request, queryset):
        """
        Returns the filtered queryset based on the value provided in the query string.
        """
        if self.value():
            month = self.value()
            year = request.GET.get("year", None)

            if year:
                return queryset.filter(started__month=month, started__year=year)
            return queryset.filter(started__month=month)
        return queryset


class YearFilter(admin.SimpleListFilter):
    """
    Filter for Shifts by year.
    """

    title = _("Year")
    parameter_name = "year"

    def lookups(self, request, model_admin):
        """
        Returns a list of tuples with years from 2020 to current year + 1.
        """
        current_year = timezone.now().year
        years = [(str(year), str(year)) for year in range(2020, current_year + 2)]
        return years

    def queryset(self, request, queryset):
        """
        Returns the filtered queryset based on the value provided in the query string.
        """
        if self.value():
            year = self.value()
            month = request.GET.get("month", None)

            if month:
                return queryset.filter(started__month=month, started__year=year)
            return queryset.filter(started__year=year)
        return queryset


class UserAdmin(BaseUserAdmin):
    list_display = (
        "id",
        "email",
        "username",
        "first_name",
        "last_name",
        "date_joined",
        "modified_at",
    )
    fieldsets = BaseUserAdmin.fieldsets
    fieldsets[1][1]["fields"] += (
        "language",
        "personal_number",
        "dsgvo_accepted",
        "onboarding_passed",
        "is_supervisor",
    )
    ordering = ("-date_joined",)
    readonly_fields = ("date_joined",)


admin.site.register(User, UserAdmin)


class ContractAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "link_user",
        "name",
        "minutes",
        "start_date",
        "end_date",
        "modified_at",
    )
    list_per_page = 100
    ordering = ("-modified_at",)
    search_fields = (
        "user__first_name",
        "user__last_name",
        "user__id",
        "user__email",
        "reference",
    )
    list_filter = (
        "start_date",
        "end_date",
    )

    def link_user(self, obj):
        """
        Display linked user's full name (or username) for Contract.
        Contract.user may be a UUID (not a FK), so resolve to User if needed.
        """
        try:
            user_ref = obj.user
            # If this is a raw UUID/string/UUIDField, look up the User record
            if not hasattr(user_ref, "get_full_name"):
                user_obj = User.objects.filter(pk=user_ref).first()
            else:
                user_obj = user_ref

            if user_obj:
                label = (
                    user_obj.get_full_name()
                    or getattr(user_obj, "username", None)
                    or str(user_obj.pk)
                )
                url = reverse("admin:api_user_change", args=[user_obj.pk])
                return format_html('<a href="{}">{}</a>', url, label)

            # fallback: show the raw value
            return str(user_ref)
        except Exception:
            return str(getattr(obj, "user", ""))

    link_user.short_description = "user"


admin.site.register(Contract, ContractAdmin)


@admin.action(description="Unlock selected shifts")
def unlock_shifts_action(modeladmin, request, queryset):
    queryset.update(locked=False)


class ShiftAdmin(admin.ModelAdmin):
    list_display = ("id", "link_user", "started", "stopped", "locked", "modified_at")
    list_per_page = 200
    ordering = ("-modified_at",)
    search_fields = (
        "user__id",
        "contract__id",
        "contract__reference",
        "user__first_name",
        "user__last_name",
    )
    list_filter = (
        ShiftMonthYearFilter,
        YearFilter,
    )
    actions = [unlock_shifts_action]

    def link_user(self, obj):
        """
        Creates a link to the corresponding User object to display in the columns.
        :param obj:
        :return: string
        """
        user = obj.user
        # prefer full name, fall back to username, then id
        label = user.get_full_name() or getattr(user, "username", None) or str(user.pk)
        url = reverse("admin:api_user_change", args=[user.pk])
        return format_html('<a href="{}">{}</a>', url, label)

    link_user.short_description = "user"


admin.site.register(Shift, ShiftAdmin)


class ClockedInShiftAdmin(ShiftAdmin):
    list_display = ("id", "link_user", "link_contract", "created_at", "duration")

    def link_contract(self, obj):
        """
        Creates a link to the corresponding Contract object to display in the columns.
        :param obj:
        :return: string
        """
        contract = obj.contract
        url = reverse("admin:api_contract_change", args=[contract.pk])
        return format_html('<a href="{}">{}</a>', url, contract.pk)

    def duration(self, obj):
        started = obj.started
        now = timezone.now()

        sec = (now - started).seconds
        hours = sec // 3600
        minutes = (sec // 60) - (hours * 60)

        return f"{hours:02d}:{minutes:02d}"

    link_contract.short_description = "contract"
    duration.short_description = "duration"


admin.site.register(ClockedInShift, ClockedInShiftAdmin)


class ReportAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "link_user",
        "format_date",
        "link_contract",
        "created_at",
        "modified_at",
    )
    search_fields = ("user__id", "contract__id", "contract__reference")
    list_filter = ("month_year",)
    actions = [unlock_reports]

    @admin.display(ordering="month_year")
    def format_date(self, obj):
        date = obj.month_year

        return date.strftime("%B %Y")

    def link_user(self, obj):
        """
        Creates a link to the corresponding User object to display in the columns.
        :param obj:
        :return: string
        """
        user = obj.user
        label = user.get_full_name() or getattr(user, "username", None) or str(user.pk)
        url = reverse("admin:api_user_change", args=[user.pk])
        return format_html('<a href="{}">{}</a>', url, label)

    def link_contract(self, obj):
        """
        Creates a link to the corresponding Contract object to display in the columns.
        :param obj:
        :return: string
        """
        contract = obj.contract
        url = reverse("admin:api_contract_change", args=[contract.pk])
        return format_html('<a href="{}">{}</a>', url, contract.pk)

    format_date.short_description = "date"
    link_user.short_description = "user"
    link_contract.short_description = "contract"


admin.site.register(Report, ReportAdmin)
