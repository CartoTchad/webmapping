from django.contrib.gis.db import models
from django.contrib.auth.models import User

class Arrondissement(models.Model):
    nom = models.CharField(max_length=100)
    code = models.CharField(max_length=10, unique=True)
    # MultiPolygon pour stocker les frontières complexes de l'arrondissement
    geometrie = models.MultiPolygonField(srid=4326)

    def __str__(self):
        return self.nom

class Boutique(models.Model):
    TYPE_CHOICES = [
        ('Alimentation', 'Alimentation Générale'),
        ('Habillement', 'Habillement / Textile'),
        ('Électronique', 'Électronique / Téléphonie'),
        ('Divers', 'Autre / Divers'),
    ]
    
    STATUT_CHOICES = [
        ('Actif', 'En activité'),
        ('Inactif', 'Fermé / Suspendu'),
    ]

    nom = models.CharField(max_length=200)
    proprietaire = models.CharField(max_length=200)
    type_boutique = models.CharField(max_length=50, choices=TYPE_CHOICES, default='Divers')
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default='Actif')
    capacite = models.IntegerField(default=1, help_text="Nombre de places ou d'étals")
    
    # Géolocalisation par Point (Latitude / Longitude)
    emplacement = models.PointField(srid=4326)
    
    # Relations
    arrondissement = models.ForeignKey(Arrondissement, on_delete=models.CASCADE, related_name='boutiques')
    collecteur = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    
    date_recensement = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.nom} - {self.proprietaire}"