from django.contrib import admin
from django.db import models
from django.db.models import Max
from django.utils.html import format_html

from products.forms import PhotoField, SectionAdminForm
from products.models import Category, Product, Section, SectionImage

PHOTO_OVERRIDES = {models.ImageField: {'form_class': PhotoField}}


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name',)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'description', 'price')
    search_fields = ('name', 'category__name')
    list_filter = ('category',)
    formfield_overrides = PHOTO_OVERRIDES


class SectionImageInline(admin.TabularInline):
    model = SectionImage
    extra = 0
    fields = ('preview', 'image', 'order', 'caption', 'alt_text', 'product')
    readonly_fields = ('preview',)
    autocomplete_fields = ('product',)
    formfield_overrides = PHOTO_OVERRIDES

    @admin.display(description='Prévia')
    def preview(self, photo):
        if not photo.image:
            return '-'
        return format_html('<img src="{}" alt="" style="max-width: 120px; max-height: 80px">', photo.image.url)


@admin.register(Section)
class SectionAdmin(admin.ModelAdmin):
    form = SectionAdminForm
    list_display = ('title', 'order', 'is_published')
    list_editable = ('order', 'is_published')
    search_fields = ('title',)
    prepopulated_fields = {'slug': ('title',)}
    inlines = (SectionImageInline,)

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        section = form.instance
        last_order = section.images.aggregate(last=Max('order'))['last'] or 0
        for order, photo in enumerate(form.cleaned_data['new_photos'], last_order + 1):
            section.images.create(image=photo, order=order)
