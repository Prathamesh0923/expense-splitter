from django.db import transaction
from django.db.models import Sum

from .models import Expense, ExpenseShare


def net_balances(group):
    """{member_id: cents}. Positive means the group owes this member money."""
    balances = {member.id: 0 for member in group.members.all()}
    sources = (
        (group.expenses, "paid_by", 1),
        (ExpenseShare.objects.filter(expense__group=group), "member", -1),
        (group.payments, "from_member", 1),
        (group.payments, "to_member", -1),
    )
    for queryset, field, sign in sources:
        # order_by() clears default ordering, which would otherwise break GROUP BY.
        for row in queryset.values(field).order_by().annotate(total=Sum("amount_cents")):
            balances[row[field]] += sign * row["total"]
    return balances


@transaction.atomic
def save_expense(group, data, expense=None):
    """Create or replace an expense and its shares from validated serializer data."""
    expense = expense or Expense(group=group)
    for field in ("description", "amount_cents", "paid_by", "split_type", "date"):
        if field in data:
            setattr(expense, field, data[field])
    expense.save()
    expense.shares.all().delete()
    ExpenseShare.objects.bulk_create(
        ExpenseShare(expense=expense, member=member, amount_cents=cents, input_value=value)
        for member, cents, value in data["computed_shares"]
    )
    return expense
