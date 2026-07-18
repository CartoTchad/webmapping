from django.shortcuts import render
from django.core.serializers import serialize
from .models import Boutique, Arrondissement  #

def carte_marches(request):
    # 1. Récupérer toutes les boutiques en base de données
    boutiques = Boutique.objects.all()  #
    
    # 2. Sérialiser les données en GeoJSON (on inclut le nom, le type, le statut et la capacité)
    boutiques_geojson = serialize(
        'geojson', 
        boutiques, 
        geometry_field='emplacement',  # Le nom du champ PointField dans votre modèle
        fields=('nom', 'type_boutique', 'statut', 'capacite')
    )
    
    # 3. Récupérer aussi le contour de l'arrondissement si nécessaire
    # (Ici on prend le premier pour l'exemple)
    arrondissement = Arrondissement.objects.first()  #
    arrondissement_geojson = None
    if arrondissement:
        arrondissement_geojson = serialize('geojson', [arrondissement], geometry_field='geometrie')  #

    # 4. Envoyer le tout au template HTML
    context = {
        'boutiques_json': boutiques_geojson,
        'arrondissement_json': arrondissement_geojson
    }
    return render(request, 'marche_app/carte.html', context)  #