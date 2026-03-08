from django.db import models

class Category(models.Model):
    id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=200)

    def __str__(self):
        return self.name
    
class Product(models.Model):
    id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=150, verbose_name="Nome da Peça")
    category = models.ForeignKey(Category, on_delete=models.PROTECT, verbose_name='Categoria')
    description = models.TextField(verbose_name="Descrição")
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Valor")
    image = models.ImageField(upload_to='produtos/', null=True, blank=True, verbose_name="Foto")

    def __str__(self):
        return self.name