import csv

from django.db.models import RestrictedError
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .models import Group
from .money import format_cents
from .serializers import (
    ExpenseSerializer,
    GroupSerializer,
    MemberSerializer,
    PaymentSerializer,
)
from .services import net_balances, save_expense
from .settlement import simplify_debts


def _validated(serializer_class, request, **context):
    serializer = serializer_class(data=request.data, context=context)
    serializer.is_valid(raise_exception=True)
    return serializer


def _deleted():
    return Response(status=status.HTTP_204_NO_CONTENT)


def _group_state(group):
    """Everything the group page needs, so the client can refresh with one request."""
    balances = net_balances(group)
    return {
        **GroupSerializer(group).data,
        "members": [
            {"id": m.id, "name": m.name, "balance": format_cents(balances[m.id])}
            for m in group.members.all()
        ],
        "expenses": ExpenseSerializer(group.expenses.prefetch_related("shares"), many=True).data,
        "payments": PaymentSerializer(group.payments.all(), many=True).data,
        "settlements": [
            {"from_member": debtor, "to_member": creditor, "amount": format_cents(cents)}
            for debtor, creditor, cents in simplify_debts(balances)
        ],
    }


@api_view(["GET", "POST"])
def groups(request):
    if request.method == "GET":
        return Response(GroupSerializer(Group.objects.all(), many=True).data)
    group = _validated(GroupSerializer, request).save()
    return Response(_group_state(group), status=status.HTTP_201_CREATED)


@api_view(["GET", "DELETE"])
def group_detail(request, group_id):
    group = get_object_or_404(Group, pk=group_id)
    if request.method == "DELETE":
        group.delete()
        return _deleted()
    return Response(_group_state(group))


@api_view(["POST"])
def members(request, group_id):
    group = get_object_or_404(Group, pk=group_id)
    member = _validated(MemberSerializer, request, group=group).save(group=group)
    return Response(MemberSerializer(member).data, status=status.HTTP_201_CREATED)


@api_view(["DELETE"])
def member_detail(request, group_id, pk):
    member = get_object_or_404(Group, pk=group_id).members.filter(pk=pk)
    try:
        get_object_or_404(member).delete()
    except RestrictedError:
        return Response(
            {"detail": "This person has expenses or payments, so they cannot be removed."},
            status=status.HTTP_409_CONFLICT,
        )
    return _deleted()


@api_view(["POST"])
def expenses(request, group_id):
    group = get_object_or_404(Group, pk=group_id)
    data = _validated(ExpenseSerializer, request, group=group).validated_data
    expense = save_expense(group, data)
    return Response(ExpenseSerializer(expense).data, status=status.HTTP_201_CREATED)


@api_view(["PUT", "DELETE"])
def expense_detail(request, group_id, pk):
    group = get_object_or_404(Group, pk=group_id)
    expense = get_object_or_404(group.expenses, pk=pk)
    if request.method == "DELETE":
        expense.delete()
        return _deleted()
    data = _validated(ExpenseSerializer, request, group=group).validated_data
    return Response(ExpenseSerializer(save_expense(group, data, expense)).data)


@api_view(["POST"])
def payments(request, group_id):
    group = get_object_or_404(Group, pk=group_id)
    payment = _validated(PaymentSerializer, request, group=group).save(group=group)
    return Response(PaymentSerializer(payment).data, status=status.HTTP_201_CREATED)


@api_view(["DELETE"])
def payment_detail(request, group_id, pk):
    group = get_object_or_404(Group, pk=group_id)
    get_object_or_404(group.payments, pk=pk).delete()
    return _deleted()


def _safe_cell(text):
    """Stop spreadsheet apps from running user text as a formula."""
    return "'" + text if text.startswith(("=", "+", "-", "@", "\t", "\r")) else text


def export_csv(request, group_id):
    group = get_object_or_404(Group, pk=group_id)
    people = list(group.members.all())
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="expenses.csv"'
    writer = csv.writer(response)
    writer.writerow(
        ["date", "description", "paid_by", "amount"] + [_safe_cell(m.name) for m in people]
    )
    names = {m.id: m.name for m in people}
    for expense in group.expenses.prefetch_related("shares").order_by("date", "id"):
        owed = {s.member_id: s.amount_cents for s in expense.shares.all()}
        writer.writerow(
            [
                expense.date.isoformat(),
                _safe_cell(expense.description),
                _safe_cell(names[expense.paid_by_id]),
                format_cents(expense.amount_cents),
            ]
            + [format_cents(owed.get(m.id, 0)) for m in people]
        )
    return response
