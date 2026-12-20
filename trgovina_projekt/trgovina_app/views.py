from django.shortcuts import redirect, render, get_object_or_404
from django.core.paginator import Paginator
from django.db import transaction
from django.http import HttpResponseNotAllowed
from django.db.models import F, Q
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.decorators import login_required
from .models import Oglas, Kategorija, Transakcija
from .forms import OglasForm, OglasUrediForm


def priljubljeni_ids(uporabnik):
    """
    ID-ji oglasov, ki so uporabniku všeč, kot množica.

    Pomembno za učinkovitost: to je ENA poizvedba za celoten seznam oglasov.
    Prej je predloga za vsak oglas posebej vprašala bazo, ali je priljubljen,
    kar pri 50 oglasih pomeni 50 poizvedb (problem N+1).
    """
    if not uporabnik.is_authenticated:
        return set()
    return set(uporabnik.priljubljeni_oglasi.values_list('id', flat=True))


def index(request):
    return render(request, 'trgovina_app/index.html', {})


def oglas_podrobnosti(request, oglas_id):
    oglas = get_object_or_404(Oglas, id=oglas_id)

    # Ogled šteje samo, kadar oglas odpre nekdo drug: lastnikovo in skrbnikovo
    # brskanje ni zanimanje kupca. F() prebere in poveča vrednost v enem samem
    # stavku SQL, zato tu ni potrebe po transaction.atomic.
    if request.user != oglas.lastnik and not request.user.is_staff:
        Oglas.objects.filter(id=oglas_id).update(ogledi=F('ogledi') + 1)
        oglas.refresh_from_db()
    kontekst = {'oglas': oglas, 'priljubljeni': priljubljeni_ids(request.user)}
    return render(request, 'trgovina_app/oglas_podrobnosti.html', kontekst)


@login_required
def moji_oglasi(request):
    # Najprej aktivni oglasi (aktiven=True), znotraj vsake skupine najnovejsi najprej.
    oglasi = (Oglas.objects
              .filter(lastnik=request.user)
              .order_by('-aktiven', '-datum_cas'))
    # Priljubljenih tu ne beremo: vsi oglasi so uporabnikovi lastni,
    # zato se gumb "Všeč mi je" na tej strani nikoli ne prikaže.
    kontekst = {'seznam': oglasi}
    return render(request, 'trgovina_app/moji_oglasi.html', kontekst)


def oglas_najnovejsi(request, stevilo):
    najnovejsi = Oglas.objects.filter(aktiven=True).order_by('-datum_cas')[:stevilo]
    kontekst = {
        'seznam': najnovejsi,
        'stevilo': stevilo,
        'priljubljeni': priljubljeni_ids(request.user),
    }
    return render(request, 'trgovina_app/oglas_najnovejsi.html', kontekst)


def oglas_poisci(request):
    poizvedba = request.GET.get('zacetek', '')
    tip = request.GET.get('tip', '')
    # getlist, ker je lahko odkljukanih vec kategorij hkrati
    izbrane_kategorije = request.GET.getlist('kategorija')
    rezultat = Oglas.objects.none()
    iskano = bool(poizvedba or tip or izbrane_kategorije)
    if iskano:
        rezultat = Oglas.objects.filter(aktiven=True)
        if poizvedba:
            rezultat = rezultat.filter(naslov__icontains=poizvedba)
        if tip:
            rezultat = rezultat.filter(tip=tip)
        if izbrane_kategorije:
            # JOIN preko vmesne tabele povezave M:N; "__in" pomeni "v katerikoli
            # od izbranih kategorij". distinct() odstrani podvojene vrstice, ki
            # jih JOIN vrne, kadar oglas ustreza vec izbranim kategorijam hkrati.
            rezultat = rezultat.filter(kategorije__id__in=izbrane_kategorije).distinct()
        rezultat = rezultat.prefetch_related('kategorije')

    # Paginator poskrbi, da se iz baze prebere samo ena stran rezultatov.
    stran = Paginator(rezultat, 10).get_page(request.GET.get('page')) if iskano else None

    # Parametri iskanja brez "page" - da se pri menjavi strani ohranijo filtri.
    parametri = request.GET.copy()
    parametri.pop('page', None)

    kontekst = {
        'poizvedba': poizvedba,
        'tip': tip,
        'tipi': Oglas.TIPI_OGLASOV,
        'izbrane_kategorije': izbrane_kategorije,
        'kategorije': Kategorija.objects.all(),
        'iskano': iskano,
        'stran': stran,
        'parametri': parametri.urlencode(),
        'priljubljeni': priljubljeni_ids(request.user),
    }
    return render(request, 'trgovina_app/oglas_poisci.html', kontekst)


@login_required
@transaction.atomic
def oglas_skleni_posel(request):
    if request.method == 'POST':
        oglas_id = request.POST.get('oglas_id', -1)
        oglas = get_object_or_404(Oglas, id=oglas_id)
        user = request.user

        if oglas.lastnik == user:
            messages.error(request, f"Svojega oglasa ne moreš {oglas.glagol()}.")
            return redirect('trgovina_app:oglas_podrobnosti', oglas_id)

        if not oglas.aktiven:
            messages.error(request, "Oglas ni več aktiven.")
        else:
            Transakcija.objects.create(oglas=oglas, stranka=user, cena=oglas.cena)
            oglas.aktiven = False
            oglas.save()
            messages.success(request, "Transakcija je bila uspešno zabeležena!")
            return redirect('trgovina_app:moje_transakcije')

        return redirect('trgovina_app:oglas_podrobnosti', oglas_id)
    return HttpResponseNotAllowed(['POST'])


@login_required
def moje_transakcije(request):
    # Najprej uspešne ("A"), nato preklicane ("P"), znotraj vsake skupine najnovejše.
    # select_related naloži oglas, njegovega lastnika in stranko v isti poizvedbi
    # (sicer bi se za vsako transakcijo sprožile dodatne poizvedbe - problem N+1).
    # Skrbnik s pravico "view_transakcija" lahko pogleda transakcije vseh
    # uporabnikov, navaden uporabnik pa samo tiste, v katerih je udeležen.
    sme_vse = request.user.has_perm("trgovina_app.view_transakcija")
    vse = sme_vse and request.GET.get('vse') == '1'

    transakcije = Transakcija.objects.select_related(
        'oglas', 'oglas__lastnik', 'stranka'
    )
    if not vse:
        transakcije = transakcije.filter(
            Q(stranka=request.user) | Q(oglas__lastnik=request.user)
        )
    transakcije = transakcije.order_by('status', '-datum_cas')

    kontekst = {'seznam': transakcije, 'sme_vse': sme_vse, 'vse': vse}
    return render(request, 'trgovina_app/moje_transakcije.html', kontekst)


@login_required
@transaction.atomic
def transakcija_preklici(request):
    if request.method == 'POST':
        transakcija_id = request.POST.get('transakcija_id', -1)
        transakcija = get_object_or_404(Transakcija, id=transakcija_id)
        user = request.user

        if user != transakcija.stranka and user != transakcija.oglas.lastnik:
            messages.error(request, "Prekličeš lahko samo svoje transakcije.")
        elif transakcija.status == "P":
            messages.error(request, "Transakcija je že preklicana.")
        else:
            transakcija.status = "P"
            transakcija.save()
            transakcija.oglas.aktiven = True
            transakcija.oglas.save()
            messages.success(request, "Transakcija je bila preklicana, oglas je spet aktiven.")

        return redirect('trgovina_app:moje_transakcije')
    return HttpResponseNotAllowed(['POST'])


@login_required
@transaction.atomic
def oglas_priljubljen(request):
    if request.method == 'POST':
        oglas_id = request.POST.get('oglas_id', -1)
        oglas = get_object_or_404(Oglas, id=oglas_id)
        next_url = request.POST.get('next', '')
        user = request.user

        if oglas.lastnik == user:
            messages.error(request, "Svojega oglasa ne moreš dati med priljubljene.")
        elif oglas.priljubljen_pri.filter(id=user.id).exists():
            oglas.priljubljen_pri.remove(user)
            messages.success(request, "Oglas odstranjen iz priljubljenih.")
        else:
            oglas.priljubljen_pri.add(user)
            messages.success(request, "Oglas dodan med priljubljene.")

        if next_url and next_url.startswith('/'):
            return redirect(next_url)
        return redirect('trgovina_app:oglas_podrobnosti', oglas_id)
    return HttpResponseNotAllowed(['POST'])


@login_required
def moji_priljubljeni(request):
    oglasi = request.user.priljubljeni_oglasi.all().order_by('-datum_cas')
    kontekst = {'seznam': oglasi, 'priljubljeni': priljubljeni_ids(request.user)}
    return render(request, 'trgovina_app/moji_priljubljeni.html', kontekst)


@login_required
@transaction.atomic
def oglas_dodaj(request):
    if request.method == "POST":
        form = OglasForm(request.POST)
        if form.is_valid():
            oglas = form.save(commit=False)
            oglas.lastnik = request.user
            oglas.save()
            form.save_m2m()
            messages.success(request, "Oglas je bil uspešno dodan!")
            return redirect('trgovina_app:oglas_podrobnosti', oglas_id=oglas.pk)
    else:
        form = OglasForm()
    kontekst = {'form': form}
    return render(request, 'trgovina_app/oglas_dodaj.html', kontekst)


@login_required
@transaction.atomic
def oglas_uredi(request, oglas_id):
    oglas = get_object_or_404(Oglas, id=oglas_id)
    # Urejati sme lastnik, poleg njega pa skrbnik s pravico "change_oglas".
    # Pravice add/change/delete/view ustvari Django za vsak model samodejno.
    if oglas.lastnik != request.user and not request.user.has_perm("trgovina_app.change_oglas"):
        messages.error(request, "Urejaš lahko samo svoje oglase.")
        return redirect('trgovina_app:oglas_podrobnosti', oglas_id)
    # Oglas s sklenjenim poslom se ne sme urejati: sicer bi ga lastnik lahko
    # ponovno označil kot aktivnega, transakcija pa bi ostala uspešna.
    # Edina pot nazaj je preklic transakcije, ki uskladi oboje.
    if oglas.ima_sklenjen_posel():
        messages.error(
            request,
            "Oglas ima sklenjen posel, zato ga ni mogoče urejati. "
            "Če si želiš premisliti, transakcijo prekliči v Zgodovini transakcij."
        )
        return redirect('trgovina_app:oglas_podrobnosti', oglas_id)
    if request.method == "POST":
        form = OglasUrediForm(request.POST, instance=oglas)
        if form.is_valid():
            form.save()
            messages.success(request, "Oglas je bil uspešno posodobljen!")
            return redirect('trgovina_app:oglas_podrobnosti', oglas_id=form.instance.pk)
    else:
        form = OglasUrediForm(instance=oglas)
    kontekst = {'form': form}
    return render(request, 'trgovina_app/oglas_uredi.html', kontekst)


@login_required
@transaction.atomic
def oglas_izbrisi(request, oglas_id):
    if request.method != 'POST':
        return HttpResponseNotAllowed(['POST'])

    oglas = get_object_or_404(Oglas, id=oglas_id)
    if oglas.lastnik != request.user and not request.user.has_perm("trgovina_app.delete_oglas"):
        messages.error(request, "Brišeš lahko samo svoje oglase.")
        return redirect('trgovina_app:oglas_podrobnosti', oglas_id)

    # Brisanje oglasa bi zaradi on_delete=CASCADE pobrisalo tudi transakcije.
    # Zato ga prepovemo, dokler posel velja. Preklicane transakcije brisanja ne
    # zadrzujejo - sicer oglasa po prvem preklicu ne bi bilo mogoce vec izbrisati.
    if oglas.transakcije.filter(status="A").exists():
        messages.error(
            request,
            "Oglasa s sklenjenim poslom ni mogoče izbrisati. "
            "Če si želiš premisliti, transakcijo prekliči v Zgodovini transakcij."
        )
        return redirect('trgovina_app:oglas_podrobnosti', oglas_id)

    naslov = oglas.naslov
    oglas.delete()
    messages.success(request, f"Oglas \"{naslov}\" je bil izbrisan.")
    return redirect('trgovina_app:moji_oglasi')


@transaction.atomic
def registracija(request):
    if request.user.is_authenticated:
        return redirect('trgovina_app:index')
    if request.method == "POST":
        form = UserCreationForm(request.POST)
        if form.is_valid():
            form.save()
            login(request, form.instance)
            messages.success(request, f"Uporabnik {form.instance.username} uspešno registriran!")
            return redirect('trgovina_app:index')
    else:
        form = UserCreationForm()
    kontekst = {'form': form}
    return render(request, 'registration/registration.html', kontekst)
