from django import forms

from products.models import Section
from products.photos import optimize_photo


class PhotoField(forms.FileField):
    def to_python(self, data):
        upload = super().to_python(data)
        return upload and optimize_photo(upload)

    def widget_attrs(self, widget):
        return {**super().widget_attrs(widget), 'accept': 'image/jpeg,image/png,image/webp'}


class MultipleFileInput(forms.FileInput):
    allow_multiple_selected = True


class MultiplePhotoField(PhotoField):
    widget = MultipleFileInput

    def clean(self, data, initial=None):
        photos, errors = [], []
        for upload in data or []:
            try:
                photos.append(super().clean(upload))
            except forms.ValidationError as error:
                errors.append(error)
        if errors:
            raise forms.ValidationError(errors)
        return photos


class SectionAdminForm(forms.ModelForm):
    new_photos = MultiplePhotoField(
        label='Adicionar fotos',
        required=False,
        help_text='Selecione uma ou mais fotos. JPEG, PNG ou WebP, até 10 MB cada.',
    )

    class Meta:
        model = Section
        fields = '__all__'
