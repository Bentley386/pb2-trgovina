from django.forms import (ModelForm, TextInput, NumberInput, Select, Textarea,
                          CheckboxSelectMultiple)
from .models import Oglas


class BulmaFormMixin:
    template_name = "forms/form_snippet.html"

    def __init__(self, /, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if isinstance(field.widget, (TextInput, NumberInput)):
                field.widget.attrs.update({'class': 'input'})
            elif isinstance(field.widget, Textarea):
                field.widget.attrs.update({'class': 'textarea'})
            elif isinstance(field.widget, CheckboxSelectMultiple):
                field.widget.template_name = "forms/checkbox_snippet.html"
            elif isinstance(field.widget, Select):
                field.widget.template_name = "forms/select_snippet.html"


class OglasForm(BulmaFormMixin, ModelForm):
    """Obrazec za dodajanje novega oglasa - oglas je ob objavi vedno aktiven."""
    class Meta:
        model = Oglas
        exclude = ['lastnik', 'ogledi', 'aktiven', 'priljubljen_pri']
        widgets = {
            "opis": Textarea(),
            "kategorije": CheckboxSelectMultiple(),
        }


class OglasUrediForm(OglasForm):
    """
    Obrazec za urejanje. Polja "aktiven" tu namenoma ni: ali je oglas še na voljo,
    določa izključno obstoj uspešne transakcije (nakup oziroma preklic nakupa).
    Tako je ta podatek zapisan samo na enem mestu in ne more postati neskladen.
    Oglas brez kupca lastnik umakne tako, da ga izbriše.
    """
    pass
