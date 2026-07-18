# 🗺️ Webmapping - Gestion des Marchés par Arrondissement

Application web de localisation et gestion des marchés/boutiques par arrondissement, développée avec Django, PostGIS et Leaflet par CartoTchad sous l'assistance d'un agent IA.

---

## 📋 Table des matières

- [Prérequis](#prérequis)
- [Installation](#installation)
- [Configuration de la base de données](#configuration-de-la-base-de-données)
- [Configuration du projet](#configuration-du-projet)
- [Lancer le serveur](#lancer-le-serveur)
- [Importer les données](#importer-les-données)
- [Structure du projet](#structure-du-projet)
- [Fonctionnalités](#fonctionnalités)
- [Résolution des problèmes](#résolution-des-problèmes)
- [Migration vers Windows](#migration-vers-windows)
- [Support](#support)

---

## 🔧 Prérequis

### Système d'exploitation

- **Windows** 10/11 (64-bit) ou **Linux** (Ubuntu/Debian/ZorinOS)
- Minimum 4GB RAM, 2GB espace disque

### Logiciels nécessaires

| Logiciel | Version | Téléchargement |
|----------|---------|----------------|
| Python | 3.12+ | [python.org](https://www.python.org/downloads/) |
| PostgreSQL | 16+ | [postgresql.org](https://www.postgresql.org/download/) |
| PostGIS | 3.4+ | Installé avec PostgreSQL |
| Git | (optionnel) | [git-scm.com](https://git-scm.com/downloads) |
| VS Code | (optionnel) | [code.visualstudio.com](https://code.visualstudio.com/download) |

---

## 🚀 Installation

### 1. Cloner ou extraire le projet

```bash
# Extraire l'archive du projet
# Ou cloner depuis Git (si disponible)
git clone <url_du_projet>
cd webmapping_arrondissement
```

### 2. Créer un environnement virtuel

**Windows :**
```cmd
python -m venv venv
venv\Scripts\activate
```

**Linux (ZorinOS/Ubuntu) :**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Installer les dépendances

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Créer les dossiers nécessaires

```bash
mkdir -p static media media/boutiques media/logos media/shapefiles
```

---

## 🗄️ Configuration de la base de données

### Windows

1. Ouvrez **SQL Shell (psql)** ou **Command Prompt**
2. Exécutez les commandes suivantes :

```sql
-- Se connecter
psql -U postgres

-- Créer la base de données
CREATE DATABASE arrondissement_1;

-- Se connecter à la base
\c arrondissement_1;

-- Activer PostGIS
CREATE EXTENSION postgis;
CREATE EXTENSION postgis_topology;

-- Vérifier l'installation
SELECT PostGIS_Version();

-- Quitter
\q
```

### Linux (ZorinOS/Ubuntu)

```bash
sudo -u postgres psql
```

```sql
CREATE DATABASE arrondissement_1;
\c arrondissement_1;
CREATE EXTENSION postgis;
CREATE EXTENSION postgis_topology;
SELECT PostGIS_Version();
\q
```

---

## ⚙️ Configuration du projet

### 1. Modifier les paramètres de la base de données

Ouvrez `config/settings.py` et modifiez la section `DATABASES` :

```python
DATABASES = {
    'default': {
        'ENGINE': 'django.contrib.gis.db.backends.postgis',
        'NAME': 'arrondissement_1',
        'USER': 'postgres',
        'PASSWORD': 'admin123',  # 🔑 À modifier !
        'HOST': 'localhost',
        'PORT': '5432',
    }
}
```

### 2. Appliquer les migrations

```bash
python manage.py makemigrations
python manage.py migrate
```

### 3. Créer un superutilisateur (admin)

```bash
python manage.py createsuperuser
```

Suivez les instructions pour créer un compte administrateur.

---

## 🚀 Lancer le serveur

```bash
python manage.py runserver
```

### Accès aux pages

| Page | URL | Description |
|------|-----|-------------|
| Carte | http://localhost:8000/ | Accueil avec carte interactive |
| Admin | http://localhost:8000/admin/ | Interface d'administration Django |
| Connexion | http://localhost:8000/connexion/ | Login des agents collecteurs |
| Dashboard | http://localhost:8000/dashboard/ | Statistiques et graphiques |
| Ajouter | http://localhost:8000/ajouter/ | Ajouter une boutique |
| Rechercher | http://localhost:8000/rechercher/ | Recherche avancée |
| Import | http://localhost:8000/importer/ | Import CSV/Excel |

---

## 📊 Importer les données

### Importer le shapefile de l'arrondissement

```bash
# Ouvrir la console Django
python manage.py shell
```

```python
import geopandas as gpd
from django.contrib.gis.geos import GEOSGeometry, MultiPolygon
from marche_app.models import Arrondissement

# Modifier le chemin vers votre shapefile
chemin = "/chemin/vers/votre/fichier.shp"

# Lire le shapefile
gdf = gpd.read_file(chemin)

# Convertir en WGS84 si nécessaire
if gdf.crs and gdf.crs.to_epsg() != 4326:
    gdf = gdf.to_crs(epsg=4326)

# Récupérer la géométrie
geometrie = gdf.geometry.iloc[0]
geos_geom = GEOSGeometry(geometrie.wkt, srid=4326)

# Convertir en MultiPolygon si nécessaire
if geos_geom.geom_type == 'Polygon':
    geos_geom = MultiPolygon(geos_geom)

# Sauvegarder
arrond = Arrondissement.objects.first()
arrond.geometrie = geos_geom
arrond.save()

print("✅ Shapefile importé avec succès !")
exit()
```

---

## 📁 Structure du projet

```
webmapping_arrondissement/
├── config/
│   ├── settings.py          # Configuration Django
│   └── urls.py              # URLs principales
├── marche_app/
│   ├── models.py            # Modèles (Arrondissement, Boutique, ProfilUtilisateur)
│   ├── views.py             # Toutes les vues
│   ├── forms.py             # Formulaires
│   ├── urls.py              # URLs de l'application
│   ├── middleware.py        # Session timeout
│   ├── admin.py             # Interface admin
│   ├── templatetags/        # Filtres personnalisés
│   └── templates/marche_app/
│       ├── components/      # Composants réutilisables
│       │   ├── base.html    # Template de base
│       │   ├── navbar.html  # Barre de navigation
│       │   └── footer.html  # Pied de page
│       ├── carte.html       # Page principale
│       ├── connexion.html   # Login
│       ├── dashboard.html   # Dashboard avec graphiques
│       ├── ajouter_boutique.html
│       ├── importer.html    # Import CSV/Excel
│       ├── rechercher.html  # Recherche avancée
│       ├── vue_agents.html  # Superviseur
│       ├── gestion_utilisateurs.html
│       ├── creer_utilisateur.html
│       ├── modifier_utilisateur.html
│       └── supprimer_*.html
├── media/                   # Images uploadées
├── static/                  # Fichiers statiques
├── venv/                    # Environnement virtuel
├── manage.py
├── requirements.txt
├── README.md
├── start.bat                # Script de démarrage Windows
└── setup.bat                # Script d'installation Windows
```

---

## ✨ Fonctionnalités

### 👤 Rôles et permissions

| Fonctionnalité | Agent | Superviseur | Admin |
|----------------|-------|-------------|-------|
| Voir la carte | ✅ | ✅ | ✅ |
| Voir ses boutiques | ✅ | ✅ | ✅ |
| Voir toutes les boutiques | ❌ | ✅ | ✅ |
| Ajouter une boutique | ✅ | ✅ | ✅ |
| Modifier ses boutiques | ✅ | ✅ | ✅ |
| Supprimer ses boutiques | ✅ | ✅ | ✅ |
| Dashboard (stats perso) | ✅ | ✅ | ✅ |
| Dashboard (stats globales) | ❌ | ✅ | ✅ |
| Voir l'équipe | ❌ | ✅ | ✅ |
| Gérer les utilisateurs | ❌ | ❌ | ✅ |
| Admin Django | ❌ | ❌ | ✅ |

### 🗺️ Carte interactive

- Affichage du shapefile de l'arrondissement
- Fonds de carte : OSM, Satellite, Hybride, Claire
- Restrictions de zoom sur la zone
- Mode invité (carte sans boutiques)
- Popups avec toutes les informations
- Boutons Modifier/Supprimer sur les popups

### 📝 Gestion des boutiques

- Ajout individuel avec formulaire
- Import CSV/Excel en masse
- Modification d'une boutique
- Suppression avec confirmation
- Recherche avancée (nom, propriétaire, dates)
- Export Excel des données

### 🔐 Authentification

- Connexion / Déconnexion
- Session d'expiration (30 min)
- Timer de session visible
- Message de session active

### 📊 Dashboard

- Statistiques globales
- Graphique des collecteurs (Chart.js)
- Graphique d'évolution (Chart.js)
- Liste des dernières boutiques
- Top collecteurs

---

## 🛠️ Résolution des problèmes courants

### Problème : ModuleNotFoundError

```bash
pip install -r requirements.txt
```

### Problème : PostgreSQL - FATAL: password authentication failed

- Vérifiez le mot de passe dans `settings.py`
- Vérifiez que PostgreSQL est en cours d'exécution

### Problème : GDAL_LIBRARY_PATH

**Windows :**
```cmd
set GDAL_LIBRARY_PATH=C:\Program Files\PostgreSQL\16\bin\gdal.dll
set GDAL_DATA=C:\Program Files\PostgreSQL\16\share\gdal
```

**Linux :**
```bash
export GDAL_LIBRARY_PATH=/usr/lib/libgdal.so
```

### Problème : Port 8000 déjà utilisé

```bash
python manage.py runserver 8001
```

### Problème : TemplateDoesNotExist

- Vérifiez que le template existe dans `marche_app/templates/marche_app/`
- Redémarrez le serveur

---

## 🔄 Migration vers Windows

### Scripts automatiques

Pour faciliter l'installation sur Windows, deux scripts sont fournis :

#### setup.bat - Installation complète

```batch
@echo off
echo ========================================
echo   Installation du projet
echo ========================================

:: Créer l'environnement virtuel
python -m venv venv

:: Activer l'environnement
call venv\Scripts\activate

:: Installer les dépendances
pip install --upgrade pip
pip install -r requirements.txt

:: Créer les dossiers
mkdir static media media\boutiques media\logos media\shapefiles 2>nul

:: Appliquer les migrations
python manage.py makemigrations
python manage.py migrate

:: Créer le superutilisateur
python manage.py createsuperuser

echo ========================================
echo   Installation terminee !
echo ========================================
pause
```

#### start.bat - Démarrer le serveur

```batch
@echo off
echo ========================================
echo   Webmapping Arrondissement
echo ========================================

call venv\Scripts\activate
python manage.py runserver

pause
```

### Étapes manuelles pour Windows

1. **Installer Python** : [python.org](https://www.python.org/downloads/)
   - Cochez "Add Python to PATH"

2. **Installer PostgreSQL** : [postgresql.org](https://www.postgresql.org/download/windows/)
   - Notez le mot de passe administrateur

3. **Installer PostGIS** via Stack Builder

4. **Créer la base de données** (SQL Shell) :
   ```sql
   CREATE DATABASE arrondissement_1;
   \c arrondissement_1;
   CREATE EXTENSION postgis;
   ```

5. **Configurer le projet** comme décrit ci-dessus

---

## 📝 Fichier requirements.txt

```
Django>=6.0,<7.0
djangorestframework>=3.15.0
psycopg2-binary>=2.9.0
geopandas>=1.0.0
pandas>=2.2.0
openpyxl>=3.1.0
xlrd>=2.0.0
Pillow>=10.4.0
django-cors-headers>=4.4.0
python-dotenv>=1.0.0
```

---

## 📚 Commandes utiles

| Commande | Description |
|----------|-------------|
| `python manage.py runserver` | Lancer le serveur de développement |
| `python manage.py makemigrations` | Créer les fichiers de migration |
| `python manage.py migrate` | Appliquer les migrations |
| `python manage.py createsuperuser` | Créer un compte admin |
| `python manage.py shell` | Ouvrir la console Django |
| `python manage.py check` | Vérifier la syntaxe du projet |
| `python manage.py show_urls` | Voir toutes les URLs |

---

## 👥 Comptes de test

| Rôle | Username | Password |
|------|----------|----------|
| Admin | `whizgeek` | `Whiz1234` |
| Superviseur | `superviseur_test` | `super1234` |
| Agent | `agent_test` | `agent1234` |

---

## 📞 Support

En cas de problème :

1. Vérifiez les messages d'erreur dans la console
2. Consultez la section [Résolution des problèmes](#résolution-des-problèmes)
3. Assurez-vous que toutes les dépendances sont installées
4. Vérifiez que PostgreSQL et PostGIS sont actifs

### Contact

- **Email** : [à renseigner]
- **GitHub** : [à renseigner]

---

## 📄 Licence

Ce projet est développé pour la gestion des marchés par arrondissement.

---

**Bon développement ! 🚀**