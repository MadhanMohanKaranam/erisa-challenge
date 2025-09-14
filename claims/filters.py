import django_filters

from .models import Claim


class ClaimFilter(django_filters.FilterSet):
    min_billed = django_filters.NumberFilter(field_name="billed_amount", lookup_expr="gte")
    max_billed = django_filters.NumberFilter(field_name="billed_amount", lookup_expr="lte")
    min_paid = django_filters.NumberFilter(field_name="paid_amount", lookup_expr="gte")
    max_paid = django_filters.NumberFilter(field_name="paid_amount", lookup_expr="lte")
    insurer = django_filters.CharFilter(field_name="insurer__name", lookup_expr="icontains")
    status = django_filters.CharFilter(field_name="status", lookup_expr="iexact")
    start_date = django_filters.DateFilter(field_name="discharge_date", lookup_expr="gte")
    end_date = django_filters.DateFilter(field_name="discharge_date", lookup_expr="lte")

    class Meta:
        model = Claim
        fields = [
            "status",
            "insurer",
            "min_billed",
            "max_billed",
            "min_paid",
            "max_paid",
            "start_date",
            "end_date",
        ]

