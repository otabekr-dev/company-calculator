from django.contrib import admin
from .models import Product, Batch, SoldRecord

admin.site.register([Product, Batch, SoldRecord])
# Register your models here.
