import uuid

from django.db import models
from django.utils import timezone


class Group(models.Model):
    # UUIDs keep group URLs from being guessable by counting.
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=80)
    currency = models.CharField(max_length=3, default="USD")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class Member(models.Model):
    group = models.ForeignKey(Group, on_delete=models.CASCADE, related_name="members")
    name = models.CharField(max_length=60)

    class Meta:
        ordering = ["id"]
        constraints = [
            models.UniqueConstraint(fields=["group", "name"], name="unique_member_name")
        ]


class Expense(models.Model):
    group = models.ForeignKey(Group, on_delete=models.CASCADE, related_name="expenses")
    description = models.CharField(max_length=140)
    amount_cents = models.BigIntegerField()
    # RESTRICT: a member with history cannot be removed, but deleting the group works.
    paid_by = models.ForeignKey(Member, on_delete=models.RESTRICT, related_name="expenses_paid")
    split_type = models.CharField(max_length=10)
    date = models.DateField(default=timezone.localdate)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date", "-id"]


class ExpenseShare(models.Model):
    expense = models.ForeignKey(Expense, on_delete=models.CASCADE, related_name="shares")
    member = models.ForeignKey(Member, on_delete=models.RESTRICT, related_name="shares")
    amount_cents = models.BigIntegerField()
    # What the user typed (percent, share count...), kept so the expense can be edited.
    input_value = models.CharField(max_length=20, blank=True)

    class Meta:
        ordering = ["member_id"]


class Payment(models.Model):
    group = models.ForeignKey(Group, on_delete=models.CASCADE, related_name="payments")
    from_member = models.ForeignKey(
        Member, on_delete=models.RESTRICT, related_name="payments_sent"
    )
    to_member = models.ForeignKey(
        Member, on_delete=models.RESTRICT, related_name="payments_received"
    )
    amount_cents = models.BigIntegerField()
    date = models.DateField(default=timezone.localdate)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date", "-id"]
