from django.db import models
from django.urls import reverse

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
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name="Valor",
        help_text="Uso interno. Não aparece no site.",
    )
    image = models.ImageField(upload_to='produtos/', null=True, blank=True, verbose_name="Foto")

    def __str__(self):
        return self.name

    @property
    def has_photo(self):
        """Whether the photo was informed and its file is really there."""
        return bool(self.image) and self.image.storage.exists(self.image.name)


class SectionQuerySet(models.QuerySet):
    def visible(self):
        return self.filter(is_published=True, images__isnull=False).distinct()


class Section(models.Model):
    title = models.CharField(max_length=100, verbose_name="Título")
    slug = models.SlugField(
        max_length=100,
        unique=True,
        verbose_name="Endereço",
        help_text="Preenchido a partir do título. Aparece no link da seção.",
    )
    description = models.TextField(blank=True, verbose_name="Descrição")
    order = models.PositiveSmallIntegerField(
        default=0, verbose_name="Ordem", help_text="Números menores aparecem primeiro."
    )
    is_published = models.BooleanField(default=False, verbose_name="Publicada")

    objects = SectionQuerySet.as_manager()

    class Meta:
        ordering = ['order', 'title']
        verbose_name = "Seção"
        verbose_name_plural = "Seções"

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return f"{reverse('galeria')}#{self.slug}"


class SectionImage(models.Model):
    section = models.ForeignKey(
        Section, on_delete=models.CASCADE, related_name='images', verbose_name="Seção"
    )
    image = models.ImageField(
        upload_to='secoes/', width_field='width', height_field='height', verbose_name="Foto"
    )
    width = models.PositiveIntegerField(editable=False)
    height = models.PositiveIntegerField(editable=False)
    caption = models.CharField(max_length=200, blank=True, verbose_name="Legenda")
    alt_text = models.CharField(
        max_length=200,
        blank=True,
        verbose_name="Texto alternativo",
        help_text="Descreve a foto para quem não pode vê-la.",
    )
    order = models.PositiveSmallIntegerField(default=0, verbose_name="Ordem")
    product = models.ForeignKey(
        Product, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Peça"
    )

    class Meta:
        ordering = ['order', 'pk']
        verbose_name = "Foto"
        verbose_name_plural = "Fotos"

    def __str__(self):
        return self.alternative_text

    @property
    def alternative_text(self):
        return self.alt_text or self.caption or f'Trabalho da seção {self.section.title}'
