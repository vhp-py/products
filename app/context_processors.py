from products.models import Product, Category

def categorias_unicas(request):
    # Busca os valores únicos no banco de dados sem forçar filtros SQL que causam erro
    valores_brutos = Product.objects.values_list('category_id', flat=True).distinct()
    
    # O Python limpa a lista automaticamente, removendo tudo que for nulo (None) ou vazio ('')
    categorias = [cat for cat in valores_brutos if cat]
    
    return {'categorias_dinamicas': Category.objects.all()}