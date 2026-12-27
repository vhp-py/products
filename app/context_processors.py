from django.conf import settings

from products.models import Section


def gallery_sections(request):
    return {'sections': Section.objects.visible()}


def whatsapp(request):
    return {'whatsapp_url': f'https://wa.me/{settings.WHATSAPP_NUMBER}'}
