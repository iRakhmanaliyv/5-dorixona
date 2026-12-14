from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import (
    StockInViewSet, StockOutViewSet,
    StockSummaryView, StockBatchesView, ExpiringBatchesView,
    ExpiredBatchesView, LowStockView, MovementsView, ReportsSummaryView,
)

router = DefaultRouter()
router.register('stock-in', StockInViewSet, basename='stock-in')
router.register('stock-out', StockOutViewSet, basename='stock-out')

urlpatterns = [
    path('stock/', StockSummaryView.as_view(), name='stock-summary'),
    path('stock/batches/', StockBatchesView.as_view(), name='stock-batches'),
    path('stock/expiring/', ExpiringBatchesView.as_view(), name='stock-expiring'),
    path('stock/expired/', ExpiredBatchesView.as_view(), name='stock-expired'),
    path('stock/low/', LowStockView.as_view(), name='stock-low'),
    path('stock/movements/', MovementsView.as_view(), name='stock-movements'),
    path('reports/summary/', ReportsSummaryView.as_view(), name='reports-summary'),
] + router.urls