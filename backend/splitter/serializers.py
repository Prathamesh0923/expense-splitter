from rest_framework import serializers

from .models import Expense, Group, Member, Payment
from .money import format_cents, to_hundredths
from .splits import SPLIT_TYPES, compute_shares

CURRENCIES = ["USD", "EUR", "GBP", "INR", "CAD", "AUD"]  # all use 2 decimal places


class AmountField(serializers.Field):
    """A positive money amount: "12.50" on the wire, 1250 in the database."""

    def to_internal_value(self, data):
        try:
            cents = to_hundredths(data)
        except ValueError as error:
            raise serializers.ValidationError(str(error))
        if cents == 0:
            raise serializers.ValidationError("Amount must be greater than zero.")
        return cents

    def to_representation(self, value):
        return format_cents(value)


class MemberField(serializers.IntegerField):
    """A member id that must belong to the group in the serializer context."""

    def to_internal_value(self, data):
        pk = super().to_internal_value(data)
        member = self.context["group"].members.filter(pk=pk).first()
        if member is None:
            raise serializers.ValidationError("Not a member of this group.")
        return member

    def to_representation(self, value):
        return value.pk


class GroupSerializer(serializers.ModelSerializer):
    currency = serializers.ChoiceField(choices=CURRENCIES, default="USD")
    members = serializers.ListField(
        child=serializers.CharField(max_length=60), write_only=True, required=False, max_length=50
    )

    class Meta:
        model = Group
        fields = ["id", "name", "currency", "created_at", "members"]

    def validate_members(self, names):
        if len({n.lower() for n in names}) != len(names):
            raise serializers.ValidationError("Member names must be unique.")
        return names

    def create(self, data):
        names = data.pop("members", [])
        group = Group.objects.create(**data)
        Member.objects.bulk_create(Member(group=group, name=n) for n in names)
        return group


class MemberSerializer(serializers.ModelSerializer):
    class Meta:
        model = Member
        fields = ["id", "name"]

    def validate_name(self, name):
        if self.context["group"].members.filter(name__iexact=name).exists():
            raise serializers.ValidationError("That name is already in the group.")
        return name


class ShareInputSerializer(serializers.Serializer):
    member = serializers.IntegerField()
    value = serializers.CharField(max_length=20, required=False, allow_blank=True, default="")


class ExpenseSerializer(serializers.Serializer):
    id = serializers.IntegerField(read_only=True)
    description = serializers.CharField(max_length=140)
    amount = AmountField(source="amount_cents")
    paid_by = MemberField()
    split_type = serializers.ChoiceField(choices=SPLIT_TYPES, default="equal")
    date = serializers.DateField(required=False)
    participants = ShareInputSerializer(many=True, write_only=True, allow_empty=False)

    def validate(self, data):
        members = {m.id: m for m in self.context["group"].members.all()}
        participants = sorted(data.pop("participants"), key=lambda p: p["member"])
        ids = [p["member"] for p in participants]
        if len(set(ids)) != len(ids):
            raise serializers.ValidationError({"participants": "Each person can appear once."})
        if not set(ids) <= members.keys():
            raise serializers.ValidationError({"participants": "Not a member of this group."})
        split_type = data["split_type"]
        values = [p["value"] for p in participants]
        try:
            cents = compute_shares(data["amount_cents"], split_type, values)
        except ValueError as error:
            raise serializers.ValidationError({"participants": str(error)})
        if split_type == "equal":
            values = [""] * len(values)
        data["computed_shares"] = [(members[i], c, v) for i, c, v in zip(ids, cents, values)]
        return data

    def to_representation(self, expense):
        return {
            "id": expense.id,
            "description": expense.description,
            "amount": format_cents(expense.amount_cents),
            "paid_by": expense.paid_by_id,
            "split_type": expense.split_type,
            "date": expense.date.isoformat(),
            "shares": [
                {"member": s.member_id, "amount": format_cents(s.amount_cents), "value": s.input_value}
                for s in expense.shares.all()
            ],
        }


class PaymentSerializer(serializers.ModelSerializer):
    amount = AmountField(source="amount_cents")
    from_member = MemberField()
    to_member = MemberField()
    date = serializers.DateField(required=False)

    class Meta:
        model = Payment
        fields = ["id", "from_member", "to_member", "amount", "date"]

    def to_representation(self, payment):
        return {
            "id": payment.id,
            "from_member": payment.from_member_id,
            "to_member": payment.to_member_id,
            "amount": format_cents(payment.amount_cents),
            "date": payment.date.isoformat(),
        }

    def validate(self, data):
        if data["from_member"] == data["to_member"]:
            raise serializers.ValidationError("Payer and receiver must be different people.")
        return data
