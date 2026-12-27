from io import BytesIO
from tempfile import TemporaryDirectory
from urllib.parse import quote

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from django.utils.text import slugify
from PIL import ExifTags, Image

from products.models import Category, Product, Section
from products.photos import MAX_UPLOAD_BYTES, optimize_photo

WHATSAPP_NUMBER = '5511999998888'


@override_settings(WHATSAPP_NUMBER=WHATSAPP_NUMBER)
class PublicPagesTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        category = Category.objects.create(name='Roupas')
        cls.product = Product.objects.create(
            name='Jaqueta & Capa',
            category=category,
            description='Jaqueta pintada à mão',
            price='1234.56',
            image='produtos/jacket.jpg',
        )
        cls.detail_url = f'/produto/{cls.product.pk}/'
        cls.urls = [
            '/',
            '/galeria/',
            f'/galeria/?categoria={category.pk}',
            '/sobre/',
            cls.detail_url,
        ]

    def test_current_urls_still_work(self):
        for url in self.urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)
        self.assertEqual(
            reverse('detalhe_produto', args=[self.product.pk]), self.detail_url
        )

    def test_no_public_page_shows_price(self):
        for url in self.urls:
            with self.subTest(url=url):
                response = self.client.get(url)
                for text in ('R$', '1234', '1.234'):
                    self.assertNotContains(response, text)

    def test_home_and_detail_say_made_to_order(self):
        for url in ('/', self.detail_url):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertContains(response, 'sob encomenda')
                self.assertContains(response, 'Quero uma peça assim')

    def test_every_whatsapp_link_uses_configured_number(self):
        for url in self.urls:
            with self.subTest(url=url):
                html = self.client.get(url).content.decode()
                links = html.count('https://wa.me/')
                self.assertGreater(links, 0)
                self.assertEqual(links, html.count(f'https://wa.me/{WHATSAPP_NUMBER}'))

    def test_detail_whatsapp_message_is_encoded(self):
        message = (
            'Saudações! Vi esta peça no portfólio e quero algo nesse estilo: '
            'Jaqueta & Capa'
        )
        self.assertContains(
            self.client.get(self.detail_url),
            f'https://wa.me/{WHATSAPP_NUMBER}?text={quote(message)}"',
        )

    def test_old_category_links_still_open_gallery(self):
        for category in ('1', 'abc'):
            with self.subTest(category=category):
                response = self.client.get(f'/galeria/?categoria={category}')
                self.assertEqual(response.status_code, 200)

    def test_admin_searches_by_name_and_category(self):
        self.client.force_login(
            get_user_model().objects.create_superuser('admin-test')
        )
        for term in ('Jaqueta', 'Roupas'):
            with self.subTest(term=term):
                response = self.client.get(
                    reverse('admin:products_product_changelist'), {'q': term}
                )
                self.assertContains(response, 'Jaqueta &amp; Capa')

    def test_price_is_optional(self):
        product = Product(
            name='Vestido', category=self.product.category, description='Preto'
        )
        product.full_clean()
        product.save()
        self.assertIsNone(product.price)


def make_photo(name='photo.jpg', size=(60, 40), image_format='JPEG', **save_options):
    buffer = BytesIO()
    Image.new('RGB', size, 'red').save(buffer, image_format, **save_options)
    return SimpleUploadedFile(name, buffer.getvalue())


class OptimizePhotoTests(SimpleTestCase):
    def test_accepts_supported_formats(self):
        for image_format in ('JPEG', 'PNG', 'WEBP'):
            with self.subTest(image_format=image_format):
                result = optimize_photo(make_photo(image_format=image_format))
                with Image.open(result) as image:
                    self.assertEqual(image.format, 'WEBP')
                    self.assertEqual(image.size, (60, 40))

    def test_rejects_invalid_content(self):
        truncated = make_photo(size=(800, 800)).read()[:2000]
        uploads = {
            'text': SimpleUploadedFile('photo.jpg', b'not an image'),
            'gif': make_photo('photo.jpg', image_format='GIF'),
            'truncated': SimpleUploadedFile('photo.jpg', truncated),
        }
        for label, upload in uploads.items():
            with self.subTest(label), self.assertRaisesMessage(ValidationError, 'photo.jpg'):
                optimize_photo(upload)

    def test_rejects_photo_over_limit(self):
        upload = make_photo()
        upload.size = MAX_UPLOAD_BYTES + 1
        with self.assertRaisesMessage(ValidationError, 'O limite é 10 MB'):
            optimize_photo(upload)

    def test_removes_metadata_and_keeps_orientation(self):
        exif = Image.Exif()
        exif[ExifTags.Base.Orientation] = 6
        exif[ExifTags.Base.Make] = 'SecretCamera'
        exif.get_ifd(ExifTags.IFD.GPSInfo)[ExifTags.GPS.GPSLatitudeRef] = 'S'
        upload = make_photo(exif=exif)
        self.assertIn(b'SecretCamera', upload.read())

        result = optimize_photo(upload)
        self.assertNotIn(b'SecretCamera', result.read())
        with Image.open(result) as image:
            self.assertEqual(image.size, (40, 60))
            self.assertFalse(image.getexif())

    def test_shrinks_large_photo_without_distortion(self):
        with Image.open(optimize_photo(make_photo(size=(4000, 2000)))) as image:
            self.assertEqual(image.size, (1920, 960))


class TemporaryMediaTestCase(TestCase):
    def setUp(self):
        media = TemporaryDirectory()
        self.addCleanup(media.cleanup)
        media_settings = override_settings(MEDIA_ROOT=media.name)
        media_settings.enable()
        self.addCleanup(media_settings.disable)


class SectionTests(TemporaryMediaTestCase):
    def create_section(self, title, photos=1, **fields):
        section = Section.objects.create(
            title=title, slug=slugify(title), **{'is_published': True, **fields}
        )
        for order in range(1, photos + 1):
            section.images.create(
                image=make_photo(), caption=f'{title} {order}', order=order
            )
        return section

    def test_hidden_or_empty_sections_do_not_appear(self):
        self.create_section('Visible')
        self.create_section('Hidden', is_published=False)
        self.create_section('Empty', photos=0)
        for url in ('/', '/galeria/', '/sobre/'):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertContains(response, 'href="/galeria/#visible"')
                self.assertNotContains(response, 'Hidden')
                self.assertNotContains(response, 'Empty')

    def test_sections_and_photos_follow_admin_order(self):
        self.create_section('Second', order=2)
        first = self.create_section('First', photos=2, order=1)
        first.images.filter(caption='First 1').update(order=9)
        html = self.client.get('/galeria/').content.decode()
        positions = [html.index(f'<p>{text}</p>') for text in ('First 2', 'First 1', 'Second 1')]
        self.assertEqual(positions, sorted(positions))

    def test_controls_only_with_more_than_one_photo(self):
        section = self.create_section('Jackets')
        self.assertNotContains(self.client.get('/galeria/'), 'Próxima foto')
        section.images.create(image=make_photo(), order=2)
        response = self.client.get('/galeria/')
        self.assertContains(response, 'Próxima foto')
        self.assertContains(response, '1 de 2')

    def test_photo_links_to_product(self):
        product = Product.objects.create(
            name='Capa', category=Category.objects.create(name='Roupas'), description='Preta'
        )
        section = self.create_section('Capes')
        section.images.update(product=product)
        self.assertContains(self.client.get('/galeria/'), f'href="/produto/{product.pk}/"')
        product.delete()
        self.assertEqual(section.images.count(), 1)

    def test_gallery_query_count_does_not_grow(self):
        self.create_section('One', photos=3)
        self.create_section('Two', photos=3)
        with self.assertNumQueries(2):
            self.client.get('/galeria/')


class SectionAdminTests(TemporaryMediaTestCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(get_user_model().objects.create_superuser('admin-test'))

    def post_section(self, photos, url=None, **data):
        return self.client.post(url or reverse('admin:products_section_add'), {
            'title': 'Jaquetas', 'slug': 'jaquetas', 'order': 1, 'is_published': 'on',
            'images-TOTAL_FORMS': 0, 'images-INITIAL_FORMS': 0,
            'new_photos': photos, **data,
        })

    def test_creates_section_with_five_photos_at_once(self):
        photos = [make_photo(size=(10 * n, 10)) for n in range(1, 6)]
        response = self.post_section(photos)
        self.assertRedirects(response, reverse('admin:products_section_changelist'))
        images = Section.objects.get().images.all()
        self.assertEqual([image.width for image in images], [10, 20, 30, 40, 50])
        self.assertEqual([image.order for image in images], [1, 2, 3, 4, 5])
        self.assertContains(self.client.get('/galeria/'), '1 de 5')

    def test_new_photos_go_after_existing_ones(self):
        self.post_section([make_photo()])
        section = Section.objects.get()
        url = reverse('admin:products_section_change', args=[section.pk])
        image = section.images.get()
        self.post_section([make_photo()], url=url, **{
            'images-TOTAL_FORMS': 1, 'images-INITIAL_FORMS': 1,
            'images-0-id': image.pk, 'images-0-section': section.pk, 'images-0-order': 4,
        })
        self.assertEqual([image.order for image in section.images.all()], [4, 5])

    def test_bad_file_is_named_and_nothing_is_saved(self):
        bad = SimpleUploadedFile('notes.png', b'not an image')
        response = self.post_section([make_photo(), bad])
        self.assertContains(response, 'O arquivo “notes.png” não é uma foto')
        self.assertFalse(Section.objects.exists())

    def test_product_photo_is_optimized_too(self):
        category = Category.objects.create(name='Roupas')
        self.client.post(reverse('admin:products_product_add'), {
            'name': 'Capa', 'category': category.pk, 'description': 'Preta',
            'image': make_photo('capa.jpg'),
        })
        self.assertEqual(Product.objects.get().image.name, 'produtos/capa.webp')


class HomeProductsTests(TestCase):
    def setUp(self):
        media = TemporaryDirectory()
        self.addCleanup(media.cleanup)
        settings = self.settings(MEDIA_ROOT=media.name)
        settings.enable()
        self.addCleanup(settings.disable)
        self.category = Category.objects.create(name='Roupas')

    def create_product(self, name, image=''):
        return Product.objects.create(
            name=name, category=self.category, description='Preta', image=image,
        )

    def test_every_product_appears_newest_first(self):
        first = self.create_product('Capa')
        last = self.create_product('Jaqueta')
        response = self.client.get('/')
        self.assertEqual(list(response.context['products']), [last, first])
        for product in (first, last):
            self.assertContains(response, f'href="{reverse("detalhe_produto", args=[product.pk])}"')

    def test_gallery_without_sections_points_to_the_products(self):
        link = 'href="/#titulo-pecas"'
        self.assertNotContains(self.client.get('/galeria/'), link)
        self.create_product('Capa')
        self.assertContains(self.client.get('/galeria/'), link)

    def test_photo_is_shown_only_when_its_file_exists(self):
        saved = self.create_product('Capa', make_photo('capa.png'))
        lost = self.create_product('Colete', 'produtos/lost.jpg')
        self.create_product('Jaqueta')
        response = self.client.get('/')
        self.assertContains(response, saved.image.url)
        self.assertNotContains(response, 'lost.jpg')
        self.assertContains(response, 'Foto em breve', count=2)
        detail = self.client.get(reverse('detalhe_produto', args=[lost.pk]))
        self.assertNotContains(detail, 'lost.jpg')
