from rest_framework import serializers

from .models import Claim, ClaimDetail, CPTCode, DenialReason, Insurer, ClaimNote


class InsurerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Insurer
        fields = ["id", "name"]


class CPTCodeSerializer(serializers.ModelSerializer):
    class Meta:
        model = CPTCode
        fields = ["id", "code"]


class DenialReasonSerializer(serializers.ModelSerializer):
    class Meta:
        model = DenialReason
        fields = ["id", "text"]


class ClaimDetailSerializer(serializers.ModelSerializer):
    denial_reason = DenialReasonSerializer(allow_null=True)
    cpt_codes = CPTCodeSerializer(many=True)

    class Meta:
        model = ClaimDetail
        fields = ["denial_reason", "cpt_codes"]


class ClaimSerializer(serializers.ModelSerializer):
    insurer = InsurerSerializer()
    detail = ClaimDetailSerializer(required=False)
    flagged_by = serializers.SerializerMethodField()

    class Meta:
        model = Claim
        fields = [
            "id",
            "external_id",
            "patient_name",
            "billed_amount",
            "paid_amount",
            "status",
            "insurer",
            "discharge_date",
            "flagged",
            "flagged_at",
            "flagged_by",
            "detail",
        ]

    def get_flagged_by(self, obj):
        return getattr(obj.flagged_by, "username", None)


class ClaimListSerializer(serializers.ModelSerializer):
    insurer = serializers.CharField(source="insurer.name")

    class Meta:
        model = Claim
        fields = [
            "id",
            "external_id",
            "patient_name",
            "billed_amount",
            "paid_amount",
            "status",
            "insurer",
            "discharge_date",
        ]


class MetricsSerializer(serializers.Serializer):
    total_claims = serializers.IntegerField()
    denied_claims = serializers.IntegerField()
    approved_claims = serializers.IntegerField()
    total_billed = serializers.DecimalField(max_digits=12, decimal_places=2)
    total_paid = serializers.DecimalField(max_digits=12, decimal_places=2)
    top_denial_reasons = serializers.ListField()
    top_cpt_codes = serializers.ListField()
    by_insurer = serializers.ListField()


class ClaimNoteSerializer(serializers.ModelSerializer):
    author = serializers.SerializerMethodField()

    class Meta:
        model = ClaimNote
        fields = ["id", "text", "created_at", "updated_at", "author"]

    def get_author(self, obj):
        return getattr(obj.author, "username", None)
