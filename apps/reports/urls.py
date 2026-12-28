from django.urls import path
from .views import SalesReportView, StockReportView

urlpatterns = [
    path('sales/', SalesReportView.as_view(), name='sales-report'),
    path('stock/', StockReportView.as_view(), name='stock-report')
]
