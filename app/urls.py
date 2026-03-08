from django.contrib import admin
from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from products.views import ProductsListView, AboutView, HomeView, ProductDetailView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', HomeView.as_view(), name='home'),
    path('galeria/', ProductsListView.as_view(), name='galeria'),
    path('sobre/', AboutView.as_view(), name='sobre'),
    path('produto/<int:pk>/', ProductDetailView.as_view(), name='detalhe_produto'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)