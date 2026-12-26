from django.urls import path

from .views import (
    BatchDetailView,
    BatchListCreateView,
    ProductListCreateView,
    ProductDetailView
)

urlpatterns = [
    path('products/', ProductListCreateView.as_view(), name='product-list'),
    path('products/<int:pk>/', ProductDetailView.as_view(), name='products-detail'),
    path('batches/', BatchListCreateView.as_view(), name='batch-list'),
    path('batches/<int:pk>/', BatchDetailView.as_view(), name='batches-list')
]
