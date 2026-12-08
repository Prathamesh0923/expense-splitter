from django.urls import path

from . import views

urlpatterns = [
    path("groups", views.groups),
    path("groups/<uuid:group_id>", views.group_detail),
    path("groups/<uuid:group_id>/members", views.members),
    path("groups/<uuid:group_id>/members/<int:pk>", views.member_detail),
    path("groups/<uuid:group_id>/expenses", views.expenses),
    path("groups/<uuid:group_id>/expenses/<int:pk>", views.expense_detail),
    path("groups/<uuid:group_id>/payments", views.payments),
    path("groups/<uuid:group_id>/payments/<int:pk>", views.payment_detail),
    path("groups/<uuid:group_id>/export.csv", views.export_csv),
]
