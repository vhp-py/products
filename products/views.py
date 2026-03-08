from django.views.generic import ListView, TemplateView, DetailView
from products.models import Product

class ProductsListView(ListView):
    model = Product
    template_name = 'galeria.html'
    context_object_name = 'pecas'

    def get_queryset(self):
        queryset = super().get_queryset()
        categoria_id = self.request.GET.get('categoria')
        if categoria_id:
            queryset = queryset.filter(category_id=categoria_id)
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categoria_atual'] = self.request.GET.get('categoria')
        return context
    
class AboutView(TemplateView):
    template_name = 'sobre.html'

class HomeView(TemplateView):
    template_name = 'home.html'
    extra_context = {'titulo': 'Home'}

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        selected_category = self.request.GET.get('categoria', '')
        context['selected_category'] = selected_category
        return context 

class ProductDetailView(DetailView):
    model= Product
    template_name = 'produto_detalhe.html'
    context_object_name = 'produto'