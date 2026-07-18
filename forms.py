from django import forms
from django.contrib.gis.geos import Point
from .models import Boutique, Arrondissement

class BoutiqueForm(forms.ModelForm):
    """Formulaire pour ajouter/modifier une boutique"""
    
    # Champs pour les coordonnées
    latitude = forms.FloatField(
        label="Latitude (Y)",
        help_text="Exemple: 48.8600",
        required=True,  # IMPORTANT : required=True
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': '0.000001',
            'placeholder': '48.8600',
            'id': 'id_latitude'  # ID explicite
        })
    )
    longitude = forms.FloatField(
        label="Longitude (X)",
        help_text="Exemple: 2.3500",
        required=True,  # IMPORTANT : required=True
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': '0.000001',
            'placeholder': '2.3500',
            'id': 'id_longitude'  # ID explicite
        })
    )
    
    class Meta:
        model = Boutique
        fields = [
            'nom_boutique',
            'proprietaire',
            'telephone',
            'image',
            'arrondissement',
        ]
        widgets = {
            'nom_boutique': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nom de la boutique',
                'required': True
            }),
            'proprietaire': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nom du propriétaire'
            }),
            'telephone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '77 123 45 67'
            }),
            'image': forms.FileInput(attrs={'class': 'form-control'}),
            'arrondissement': forms.Select(attrs={'class': 'form-control'}),
        }
    
    def clean(self):
        cleaned_data = super().clean()
        latitude = cleaned_data.get('latitude')
        longitude = cleaned_data.get('longitude')
        arrondissement = cleaned_data.get('arrondissement')
        
        print(f"🔍 Latitude: {latitude}, Longitude: {longitude}")  # DEBUG
        
        # Vérifier que les coordonnées sont fournies
        if latitude is None or longitude is None:
            raise forms.ValidationError("⚠️ Les coordonnées (latitude et longitude) sont obligatoires.")
        
        # Vérifier que les coordonnées sont dans l'arrondissement
        if arrondissement and arrondissement.geometrie:
            point = Point(longitude, latitude, srid=4326)
            if not arrondissement.geometrie.contains(point):
                raise forms.ValidationError(
                    f"❌ Les coordonnées ({latitude}, {longitude}) sont en dehors de l'arrondissement {arrondissement.nom}."
                )
        
        return cleaned_data
    
    def save(self, commit=True):
        """Surcharge de save pour créer le point géométrique"""
        instance = super().save(commit=False)
        
        latitude = self.cleaned_data.get('latitude')
        longitude = self.cleaned_data.get('longitude')
        
        if latitude and longitude:
            instance.point_geom = Point(longitude, latitude, srid=4326)
        
        if commit:
            instance.save()
        
        return instance
    
class ImportBoutiqueForm(forms.Form):
    """
    Formulaire pour importer des boutiques depuis un fichier CSV ou Excel
    """
    fichier = forms.FileField(
        label="Fichier CSV/Excel",
        help_text="Format: .csv, .xlsx, .xls",
        widget=forms.FileInput(attrs={'accept': '.csv,.xlsx,.xls', 'class': 'form-control'})
    )
    
    def clean_fichier(self):
        fichier = self.cleaned_data.get('fichier')
        
        if fichier:
            # Vérifier l'extension
            extension = fichier.name.split('.')[-1].lower()
            if extension not in ['csv', 'xlsx', 'xls']:
                raise forms.ValidationError("Format non supporté. Utilisez .csv, .xlsx ou .xls")
            
            # Vérifier la taille (max 10MB)
            if fichier.size > 10 * 1024 * 1024:
                raise forms.ValidationError("Fichier trop volumineux (max 10MB)")
        
        return fichier