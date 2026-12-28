from django.urls import path

from .views import (
    BatchDetailView,
    BatchListCreateView,
    ProductListCreateView,
    ProductDetailView,
    MarkSoldView,
    UndoView
)

urlpatterns = [
    path('products/', ProductListCreateView.as_view(), name='product-list'),
    path('products/<int:pk>/', ProductDetailView.as_view(), name='products-detail'),
    path('batches/', BatchListCreateView.as_view(), name='batch-list'),
    path('batches/<int:pk>/', BatchDetailView.as_view(), name='batches-list'),
    path("sold/", MarkSoldView.as_view(), name="mark-sold"),
    path("sold/<uuid:action_id>/", UndoView.as_view(), name="undo")
]
