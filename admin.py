from django.contrib import admin

# Register your models here.
from django.contrib import admin
from .models import Arrondissement, Boutique
from django.contrib.gis.admin import GISModelAdmin

@admin.register(Arrondissement)
class ArrondissementAdmin(GISModelAdmin):
    list_display = ('nom', 'code_postal', 'cree_le')
    search_fields = ('nom',)
    list_filter = ('cree_le',)

@admin.register(Boutique)
class BoutiqueAdmin(GISModelAdmin):
    list_display = ('nom_boutique', 'proprietaire', 'telephone', 'arrondissement', 'collecte_le')
    search_fields = ('nom_boutique', 'proprietaire', 'telephone')
    list_filter = ('arrondissement', 'collecte_le')
    # Le champ point_geom sera affiché avec OpenStreetMap