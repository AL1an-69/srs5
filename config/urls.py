from django.urls import path

from retail import views

urlpatterns = [
    path('', views.overview, name='overview'),
    path('invoices/', views.invoices, name='invoices'),
    path('saved/', views.invoices, {'saved_only': True}, name='saved'),
    path('api/invoices/<int:pk>/', views.invoice_detail, name='invoice-detail'),
    path('api/invoices/<int:pk>/saved/', views.save_invoice, name='invoice-save'),
]
