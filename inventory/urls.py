from django.urls import path
from . import views

urlpatterns = [
    path("", views.inventory_view, name="inventory"),
    path("billing/", views.billing_form, name="billing_form"),
    path("generate/", views.generate_bill, name="generate_bill"),
    path("edit-inline/<int:item_id>/", views.edit_item_inline, name="edit_item_inline"),
    path("delete-inline/<int:item_id>/", views.delete_item, name="delete_item"),
]
