from django.db import models

# Create your models here.
from django.contrib.gis.db import models
from django.contrib.auth.models import User
from django.dispatch import receiver
from django.db.models.signals import post_save

class Arrondissement(models.Model):
    nom = models.CharField(max_length=100, unique=True)
    code_postal = models.CharField(max_length=10, blank=True, null=True)
    shapefile = models.FileField(
        upload_to='shapefiles/',
        blank=True,
        null=True,
        help_text="Téléchargez le fichier .shp"
    )
    geometrie = models.MultiPolygonField(srid=4326, null=True, blank=True)  # CE CHAMP
    cree_le = models.DateTimeField(auto_now_add=True)
    mis_a_jour_le = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return self.nom
    
    class Meta:
        verbose_name = "Arrondissement"
        verbose_name_plural = "Arrondissements"

class Boutique(models.Model):
    """
    Modèle pour les boutiques/marchés
    """
    nom_boutique = models.CharField(max_length=200)
    proprietaire = models.CharField(max_length=200)
    telephone = models.CharField(max_length=20)
    
    image = models.ImageField(
        upload_to='boutiques/',
        null=True,
        blank=True,
        help_text="Photo de la boutique"
    )
    
    point_geom = models.PointField(srid=4326)
    
    arrondissement = models.ForeignKey(
        Arrondissement,
        on_delete=models.CASCADE,
        related_name='boutiques'
    )
    
    collecte_le = models.DateTimeField(auto_now_add=True)
    collecte_par = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='boutiques_collectees'
    )
    
    @property
    def longitude(self):
        return self.point_geom.x if self.point_geom else None
    
    @property
    def latitude(self):
        return self.point_geom.y if self.point_geom else None
    
    def __str__(self):
        return f"{self.nom_boutique} - {self.arrondissement.nom}"
    
    class Meta:
        verbose_name = "Boutique"
        verbose_name_plural = "Boutiques"
    
    def est_dans_arrondissement(self):
        """
        Vérifie si la boutique est dans les limites de l'arrondissement
        Retourne True si dans la zone, False sinon
        """
        try:
            # Vérifier que tout existe
            if not self.arrondissement:
                return False
            if not self.arrondissement.geometrie:
                return False
            if not self.point_geom:
                return False
            
            # Vérifier si le point est dans le polygone
            # Utiliser contains qui est plus fiable que within
            return self.arrondissement.geometrie.contains(self.point_geom)
            
        except Exception as e:
            # En cas d'erreur, on considère que la boutique n'est pas dans la zone
            print(f"⚠️ Erreur lors de la vérification de la boutique {self.id}: {e}")
            return False
    
    def clean(self):
        """Validation avant sauvegarde"""
        from django.core.exceptions import ValidationError
        
        if self.arrondissement and self.arrondissement.geometrie:
            if not self.est_dans_arrondissement():
                raise ValidationError(
                    f'Les coordonnées ({self.latitude}, {self.longitude}) '
                    f'sont en dehors de l\'arrondissement {self.arrondissement.nom}'
                )
class ProfilUtilisateur(models.Model):
    """
    Profil utilisateur pour stocker des informations supplémentaires
    """
    ROLE_CHOICES = [
        ('admin', 'Administrateur'),
        ('superviseur', 'Superviseur'),
        ('agent', 'Agent collecteur'),
        ('invite', 'Invité'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profil')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='agent')
    telephone = models.CharField(max_length=20, blank=True, null=True)
    arrondissement = models.ForeignKey(
        Arrondissement,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='agents'
    )
    est_actif = models.BooleanField(default=True)
    date_creation = models.DateTimeField(auto_now_add=True)
    derniere_connexion = models.DateTimeField(null=True, blank=True)
    
    def __str__(self):
        return f"{self.user.username} ({self.get_role_display()})"
    
    class Meta:
        verbose_name = "Profil utilisateur"
        verbose_name_plural = "Profils utilisateurs"

@receiver(post_save, sender=User)
def creer_profil_utilisateur(sender, instance, created, **kwargs):
    """Créer automatiquement un profil pour chaque nouvel utilisateur"""
    if created:
        ProfilUtilisateur.objects.get_or_create(
            user=instance,
            defaults={'role': 'agent'}
        )
        print(f"✅ Profil créé pour {instance.username}")

@receiver(post_save, sender=User)
def sauvegarder_profil_utilisateur(sender, instance, **kwargs):
    """Sauvegarder le profil à chaque sauvegarde de l'utilisateur"""
    try:
        instance.profil.save()
    except ProfilUtilisateur.DoesNotExist:
        # Si le profil n'existe pas, le créer
        ProfilUtilisateur.objects.create(user=instance, role='agent')