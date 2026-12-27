from django.views.generic import ListView, TemplateView, DetailView
from products.models import Product, Section


class GalleryView(ListView):
    queryset = Section.objects.visible().prefetch_related('images__product')
    template_name = 'galeria.html'
    context_object_name = 'sections'
    # Called by the template only when there are no sections
    extra_context = {'has_products': Product.objects.exists}


class AboutView(TemplateView):
    template_name = 'sobre.html'

class HomeView(TemplateView):
    template_name = 'home.html'
    extra_context = {'titulo': 'Home'}

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        selected_category = self.request.GET.get('categoria', '')
        context['selected_category'] = selected_category
        context['products'] = Product.objects.order_by('-pk')
        return context

class ProductDetailView(DetailView):
    model= Product
    template_name = 'produto_detalhe.html'
    context_object_name = 'produto'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['whatsapp_message'] = (
            'Saudações! Vi esta peça no portfólio e quero algo nesse estilo: '
            f'{self.object.name}'
        )
        return context
