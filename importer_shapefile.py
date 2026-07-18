#!/usr/bin/env python
"""
Script pour importer un shapefile dans Django
"""

import os
import sys
import django

# Configurer Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

import geopandas as gpd
from django.contrib.gis.geos import GEOSGeometry, MultiPolygon
from marche_app.models import Arrondissement

def importer_shapefile(chemin_shapefile, nom_arrondissement):
    """
    Importe un shapefile et met à jour la géométrie de l'arrondissement
    """
    print(f"📂 Lecture du shapefile : {chemin_shapefile}")
    
    try:
        # Lire le shapefile avec GeoPandas
        gdf = gpd.read_file(chemin_shapefile)
        
        print(f"✅ Shapefile lu avec succès")
        print(f"📊 Nombre de polygones : {len(gdf)}")
        print(f"🔍 Colonnes disponibles : {list(gdf.columns)}")
        
        # Récupérer la géométrie
        geometrie = gdf.geometry[0]  # Premier polygone
        
        # Vérifier le type de géométrie
        print(f"📍 Type de géométrie : {geometrie.geom_type}")
        
        # Convertir en GEOSGeometry pour Django
        # GeoPandas utilise shapely, Django utilise GEOS
        geos_geom = GEOSGeometry(geometrie.wkt, srid=4326)
        
        # Si c'est un Polygon, le convertir en MultiPolygon
        if geos_geom.geom_type == 'Polygon':
            geos_geom = MultiPolygon(geos_geom)
            print("🔄 Converti en MultiPolygon")
        
        # Récupérer l'arrondissement
        try:
            arrondissement = Arrondissement.objects.get(nom=nom_arrondissement)
            print(f"✅ Arrondissement trouvé : {arrondissement.nom}")
        except Arrondissement.DoesNotExist:
            print(f"❌ Arrondissement '{nom_arrondissement}' non trouvé")
            print("💡 Arrondissements disponibles :")
            for a in Arrondissement.objects.all():
                print(f"   - {a.nom}")
            return False
        
        # Mettre à jour la géométrie
        arrondissement.geometrie = geos_geom
        arrondissement.save()
        
        print(f"✅ Géométrie importée avec succès !")
        print(f"📐 Surface approximative : {geos_geom.area:.2f} degrés²")
        
        return True
        
    except Exception as e:
        print(f"❌ Erreur lors de l'import : {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    # Paramètres à modifier
    CHEMIN_SHAPEFILE = "/home/whizgeek/shapefiles/1erArrondissement.shp"  # À MODIFIER
    NOM_ARRONDISSEMENT = "1er Arrondissement"  # Nom exact dans Django
    
    # Exécuter l'import
    importer_shapefile(CHEMIN_SHAPEFILE, NOM_ARRONDISSEMENT)

