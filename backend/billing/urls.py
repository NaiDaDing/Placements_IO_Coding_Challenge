from django.urls import path

from billing.views import (
    CampaignDetailAPIView,
    CampaignListAPIView,
    InvoiceDetailAPIView,
    InvoiceLineAdjustmentAPIView,
    InvoiceLineChangeHistoryAPIView,
    InvoiceListAPIView,
    LineItemDetailAPIView,
    LineItemListAPIView,
)

app_name = "billing"

urlpatterns = [
    path("campaigns/", CampaignListAPIView.as_view(), name="campaign-list"),
    path("campaigns/<int:pk>/", CampaignDetailAPIView.as_view(), name="campaign-detail"),
    path("line-items/", LineItemListAPIView.as_view(), name="line-item-list"),
    path("line-items/<int:pk>/", LineItemDetailAPIView.as_view(), name="line-item-detail"),
    path("invoices/", InvoiceListAPIView.as_view(), name="invoice-list"),
    path("invoices/<int:pk>/", InvoiceDetailAPIView.as_view(), name="invoice-detail"),
    path(
        "invoice-lines/<int:pk>/adjustment/",
        InvoiceLineAdjustmentAPIView.as_view(),
        name="invoice-line-adjustment",
    ),
    path(
        "invoice-lines/<int:pk>/change-history/",
        InvoiceLineChangeHistoryAPIView.as_view(),
        name="invoice-line-change-history",
    ),
]
