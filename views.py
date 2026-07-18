from django.db import models
import pandas as pd
import io
from io import BytesIO
from django.contrib.gis.geos import Point
from .forms import BoutiqueForm, ImportBoutiqueForm
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.contrib import messages
import json
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse, HttpResponse
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.gis.geos import Point
from .models import Arrondissement, Boutique, ProfilUtilisateur
from django.utils import timezone
from datetime import timedelta
from django.contrib.auth.decorators import user_passes_test

def index(request):
    """Page d'accueil avec la carte"""
    arrondissement = Arrondissement.objects.first()
    
    # Préparer les données de l'arrondissement
    arrondissement_data = None
    arrondissement_geojson = None
    
    if arrondissement and arrondissement.geometrie:
        try:
            geojson_str = arrondissement.geometrie.geojson
            arrondissement_geojson = json.loads(geojson_str)
            arrondissement_data = {'nom': arrondissement.nom}
        except Exception as e:
            print(f"❌ Erreur GeoJSON : {e}")
    
    # Récupérer les boutiques selon le rôle
    if request.user.is_authenticated:
        # Vérifier le rôle de l'utilisateur
        try:
            role = request.user.profil.role if hasattr(request.user, 'profil') else 'agent'
        except:
            role = 'agent'
        
        if role == 'admin' or role == 'superviseur':
            # Admin et Superviseur voient TOUTES les boutiques
            toutes_boutiques = Boutique.objects.filter(arrondissement=arrondissement)
            print(f"👑 {role.capitalize()}: toutes les boutiques ({toutes_boutiques.count()})")
        else:
            # Agent : voit seulement ses propres boutiques
            toutes_boutiques = Boutique.objects.filter(
                arrondissement=arrondissement,
                collecte_par=request.user
            )
            print(f"👤 Agent {request.user.username}: {toutes_boutiques.count()} boutiques")
        
        boutiques_affichees = True
        user_role = role
    else:
        toutes_boutiques = Boutique.objects.none()
        boutiques_affichees = False
        user_role = 'invite'
    
    # Filtrer les boutiques hors zone
    boutiques_data = []
    boutiques_hors_zone = 0
    
    for boutique in toutes_boutiques:
        if not boutique.est_dans_arrondissement():
            boutiques_hors_zone += 1
            continue
        
        boutiques_data.append({
            'id': boutique.id,
            'nom': boutique.nom_boutique,
            'proprietaire': boutique.proprietaire,
            'telephone': boutique.telephone,
            'latitude': boutique.latitude,
            'longitude': boutique.longitude,
            'image': boutique.image.url if boutique.image else None,
        })
    
    context = {
        'arrondissement': arrondissement,
        'boutiques': boutiques_data,
        'boutiques_json': boutiques_data,
        'arrondissement_data': arrondissement_data,
        'arrondissement_geojson': arrondissement_geojson,
        'boutiques_affichees': boutiques_affichees,
        'user_is_authenticated': request.user.is_authenticated,
        'user_role': user_role,  # NOUVEAU
        'boutiques_hors_zone': boutiques_hors_zone,
        'user_is_staff': request.user.is_staff if request.user.is_authenticated else False,
        'user_is_superviseur': user_role == 'superviseur' if request.user.is_authenticated else False,  # NOUVEAU
    }
    
    return render(request, 'marche_app/carte.html', context)

def boutiques_json(request):
    """API pour récupérer les boutiques en JSON (pour Leaflet)"""
    boutiques = Boutique.objects.all()
    data = []
    for boutique in boutiques:
        data.append({
            'id': boutique.id,
            'nom': boutique.nom_boutique,
            'proprietaire': boutique.proprietaire,
            'telephone': boutique.telephone,
            'lat': boutique.latitude,
            'lng': boutique.longitude,
            'image': boutique.image.url if boutique.image else None,
        })
    return JsonResponse(data, safe=False)

@login_required
def ajouter_boutique(request):
    """Vue pour ajouter une nouvelle boutique"""
    arrondissement = Arrondissement.objects.first()
    
    if not arrondissement:
        messages.error(request, '❌ Aucun arrondissement trouvé.')
        return redirect('marche_app:index')
    
    if request.method == 'POST':
        # DEBUG : Afficher toutes les données POST
        print("=" * 50)
        print("🔍 DONNÉES POST REÇUES :")
        for key, value in request.POST.items():
            print(f"   {key}: {value}")
        print("=" * 50)
        
        # Récupérer les données manuellement
        nom = request.POST.get('nom_boutique', '').strip()
        proprietaire = request.POST.get('proprietaire', '').strip() or 'Non renseigné'
        telephone = request.POST.get('telephone', '').strip() or 'Non renseigné'
        latitude_str = request.POST.get('latitude', '').strip()
        longitude_str = request.POST.get('longitude', '').strip()
        image = request.FILES.get('image')
        
        # Validation
        errors = []
        
        if not nom:
            errors.append("Le nom de la boutique est obligatoire.")
        
        if not latitude_str:
            errors.append("La latitude est obligatoire.")
        else:
            try:
                latitude = float(latitude_str)
                if not (-90 <= latitude <= 90):
                    errors.append(f"Latitude invalide : {latitude}. Doit être entre -90 et 90.")
            except ValueError:
                errors.append(f"Latitude invalide : {latitude_str}. Doit être un nombre.")
        
        if not longitude_str:
            errors.append("La longitude est obligatoire.")
        else:
            try:
                longitude = float(longitude_str)
                if not (-180 <= longitude <= 180):
                    errors.append(f"Longitude invalide : {longitude}. Doit être entre -180 et 180.")
            except ValueError:
                errors.append(f"Longitude invalide : {longitude_str}. Doit être un nombre.")
        
        # Si des erreurs, afficher
        if errors:
            for error in errors:
                messages.error(request, f'❌ {error}')
            form = BoutiqueForm(initial={'arrondissement': arrondissement})
            context = {
                'form': form,
                'arrondissement': arrondissement,
                'boutiques': Boutique.objects.filter(arrondissement=arrondissement).order_by('-collecte_le')[:10],
                'total_boutiques': Boutique.objects.filter(arrondissement=arrondissement).count(),
            }
            return render(request, 'marche_app/ajouter_boutique.html', context)
        
        try:
            # Créer le point
            point = Point(longitude, latitude, srid=4326)
            
            # Vérifier si la boutique est dans l'arrondissement
            if arrondissement.geometrie and not arrondissement.geometrie.contains(point):
                messages.error(request, f'❌ Les coordonnées ({latitude}, {longitude}) sont en dehors de l\'arrondissement {arrondissement.nom}.')
                form = BoutiqueForm(initial={'arrondissement': arrondissement})
                context = {
                    'form': form,
                    'arrondissement': arrondissement,
                    'boutiques': Boutique.objects.filter(arrondissement=arrondissement).order_by('-collecte_le')[:10],
                    'total_boutiques': Boutique.objects.filter(arrondissement=arrondissement).count(),
                }
                return render(request, 'marche_app/ajouter_boutique.html', context)
            
            # Créer la boutique
            boutique = Boutique(
                nom_boutique=nom,
                proprietaire=proprietaire,
                telephone=telephone,
                point_geom=point,
                arrondissement=arrondissement,
                collecte_par=request.user
            )
            
            if image:
                boutique.image = image
            
            boutique.save()
            messages.success(request, f'✅ Boutique "{nom}" ajoutée avec succès !')
            return redirect('marche_app:ajouter_boutique')
            
        except Exception as e:
            messages.error(request, f'❌ Erreur lors de l\'ajout : {str(e)}')
            form = BoutiqueForm(initial={'arrondissement': arrondissement})
            context = {
                'form': form,
                'arrondissement': arrondissement,
                'boutiques': Boutique.objects.filter(arrondissement=arrondissement).order_by('-collecte_le')[:10],
                'total_boutiques': Boutique.objects.filter(arrondissement=arrondissement).count(),
            }
            return render(request, 'marche_app/ajouter_boutique.html', context)
    
    else:
        form = BoutiqueForm(initial={'arrondissement': arrondissement})
    
    context = {
        'form': form,
        'arrondissement': arrondissement,
        'boutiques': Boutique.objects.filter(arrondissement=arrondissement).order_by('-collecte_le')[:10],
        'total_boutiques': Boutique.objects.filter(arrondissement=arrondissement).count(),
    }
    
    return render(request, 'marche_app/ajouter_boutique.html', context)

def connexion(request):
    """Page de connexion"""
    if request.user.is_authenticated:
        messages.info(request, f'👋 Vous êtes déjà connecté en tant que {request.user.username}.')
        return redirect('marche_app:index')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            # Vérifier que l'utilisateur a un profil
            try:
                profil = user.profil
            except ProfilUtilisateur.DoesNotExist:
                # Créer le profil si inexistant
                ProfilUtilisateur.objects.create(
                    user=user,
                    role='admin' if user.is_staff else 'agent'
                )
                print(f"✅ Profil créé automatiquement pour {user.username}")
            
            # Vérifier les sessions actives
            from django.contrib.sessions.models import Session
            sessions = Session.objects.filter(
                session_key__in=[s.session_key for s in Session.objects.all() if s.get_decoded().get('_auth_user_id') == str(user.id)]
            )
            
            if sessions.exists():
                sessions.delete()
                messages.warning(request, '⚠️ Ancienne session fermée.')
            
            login(request, user)
            
            # Définir le temps d'expiration
            from django.conf import settings
            request.session['expiry_time'] = timezone.now().timestamp() + settings.SESSION_COOKIE_AGE
            
            messages.success(request, f'✅ Bienvenue {user.username} !')
            return redirect('marche_app:index')
        else:
            messages.error(request, '❌ Nom d\'utilisateur ou mot de passe incorrect.')
    
    return render(request, 'marche_app/connexion.html')

def deconnexion(request):
    """Déconnexion"""
    logout(request)
    messages.info(request, '👋 Vous avez été déconnecté.')
    return redirect('marche_app:index')

@login_required
def dashboard(request):
    """Dashboard avec statistiques"""
    arrondissement = Arrondissement.objects.first()
    
    # Vérifier le rôle
    try:
        role = request.user.profil.role if hasattr(request.user, 'profil') else 'agent'
    except:
        role = 'agent'
    
    # Récupérer les boutiques selon le rôle
    if role == 'admin' or role == 'superviseur':
        # Superviseur et Admin voient toutes les boutiques
        toutes_boutiques = Boutique.objects.filter(arrondissement=arrondissement)
        est_superviseur = True
    else:
        # Agent voit seulement ses propres boutiques
        toutes_boutiques = Boutique.objects.filter(
            arrondissement=arrondissement,
            collecte_par=request.user
        )
        est_superviseur = False
    
    # Statistiques
    total_boutiques = toutes_boutiques.count()
    total_collecteurs = User.objects.count()
    
    # Boutiques par collecteur
    boutiques_par_collecteur = []
    for user in User.objects.all():
        # CORRECTION : Ne pas répéter collecte_par
        if role == 'admin' or role == 'superviseur':
            count = Boutique.objects.filter(collecte_par=user).count()
        else:
            # L'agent ne voit que ses propres boutiques
            if user == request.user:
                count = Boutique.objects.filter(collecte_par=user).count()
            else:
                count = 0
        
        if count > 0:
            boutiques_par_collecteur.append({
                'username': user.username,
                'count': count,
                'role': user.profil.get_role_display() if hasattr(user, 'profil') else 'Agent'
            })
    
    # Trier par nombre de boutiques (décroissant)
    boutiques_par_collecteur.sort(key=lambda x: x['count'], reverse=True)
    
    # Dernières boutiques
    dernieres_boutiques = toutes_boutiques.order_by('-collecte_le')[:10]
    
    # Statistiques supplémentaires pour le superviseur
    if role == 'admin' or role == 'superviseur':
        # Nombre total de boutiques par agent
        stats_par_agent = []
        for user in User.objects.all():
            nb = Boutique.objects.filter(collecte_par=user).count()
            if nb > 0:
                stats_par_agent.append({
                    'username': user.username,
                    'count': nb
                })
        stats_par_agent.sort(key=lambda x: x['count'], reverse=True)
        top_agent = stats_par_agent[0] if stats_par_agent else None
    else:
        stats_par_agent = []
        top_agent = None
    
    context = {
        'arrondissement': arrondissement,
        'total_boutiques': total_boutiques,
        'total_collecteurs': total_collecteurs,
        'boutiques_par_collecteur': boutiques_par_collecteur,
        'dernieres_boutiques': dernieres_boutiques,
        'est_superviseur': est_superviseur,
        'user_role': role,
        'user_is_staff': request.user.is_staff,
        'top_agent': top_agent,  # NOUVEAU
        'stats_par_agent': stats_par_agent,  # NOUVEAU
    }
    
    return render(request, 'marche_app/dashboard.html', context)

@login_required
def importer_boutiques(request):
    """
    Vue pour importer des boutiques depuis un fichier CSV/Excel
    """
    arrondissement = Arrondissement.objects.first()
    
    if not arrondissement:
        messages.error(request, '❌ Aucun arrondissement trouvé. Veuillez d\'abord créer un arrondissement.')
        return redirect('marche_app:index')
    
    # Statistiques pour le template
    total_boutiques = Boutique.objects.filter(arrondissement=arrondissement).count()
    dernieres_boutiques = Boutique.objects.filter(arrondissement=arrondissement).order_by('-collecte_le')[:10]
    
    # Initialiser le formulaire (pour GET et POST)
    form = ImportBoutiqueForm()
    
    if request.method == 'POST':
        form = ImportBoutiqueForm(request.POST, request.FILES)
        
        if form.is_valid():
            fichier = request.FILES['fichier']
            extension = fichier.name.split('.')[-1].lower()
            
            try:
                # Lire le fichier selon son extension
                if extension == 'csv':
                    df = pd.read_csv(fichier)
                else:  # Excel
                    df = pd.read_excel(fichier)
                
                # Vérifier les colonnes requises
                colonnes_requises = ['nom_boutique', 'proprietaire', 'telephone', 'latitude', 'longitude']
                colonnes_manquantes = [col for col in colonnes_requises if col not in df.columns]
                
                if colonnes_manquantes:
                    messages.error(
                        request,
                        f'❌ Colonnes manquantes : {", ".join(colonnes_manquantes)}. '
                        f'Colonnes trouvées : {", ".join(df.columns)}'
                    )
                    return render(request, 'marche_app/importer.html', {
                        'form': form,
                        'arrondissement': arrondissement,
                        'total_boutiques': total_boutiques,
                        'dernieres_boutiques': dernieres_boutiques,
                        'confirmation_requise': False,
                    })
                
                # Nettoyer les données
                df = df.dropna(subset=['nom_boutique', 'latitude', 'longitude'])
                df = df[df['latitude'].notna() & df['longitude'].notna()]
                
                if len(df) == 0:
                    messages.error(request, '❌ Aucune ligne valide à importer après nettoyage.')
                    return render(request, 'marche_app/importer.html', {
                        'form': form,
                        'arrondissement': arrondissement,
                        'total_boutiques': total_boutiques,
                        'dernieres_boutiques': dernieres_boutiques,
                        'confirmation_requise': False,
                    })
                
                # Préparer l'aperçu pour confirmation
                apercu = df.head(10).to_dict('records')
                
                # Stocker les données en session pour la confirmation
                request.session['import_data'] = df.to_dict('records')
                request.session['import_total'] = len(df)
                
                context = {
                    'form': form,
                    'arrondissement': arrondissement,
                    'apercu': apercu,
                    'total_a_importer': len(df),
                    'total_boutiques': total_boutiques,
                    'dernieres_boutiques': dernieres_boutiques,
                    'colonnes': list(df.columns),
                    'confirmation_requise': True,
                }
                
                return render(request, 'marche_app/importer.html', context)
                
            except Exception as e:
                messages.error(request, f'❌ Erreur lors de la lecture du fichier : {str(e)}')
                return render(request, 'marche_app/importer.html', {
                    'form': form,
                    'arrondissement': arrondissement,
                    'total_boutiques': total_boutiques,
                    'dernieres_boutiques': dernieres_boutiques,
                    'confirmation_requise': False,
                })
        else:
            messages.error(request, '❌ Formulaire invalide. Vérifiez le fichier.')
    
    # GET request ou formulaire invalide
    context = {
        'form': form,
        'arrondissement': arrondissement,
        'total_boutiques': total_boutiques,
        'dernieres_boutiques': dernieres_boutiques,
        'confirmation_requise': False,
    }
    
    return render(request, 'marche_app/importer.html', context)

@login_required
def confirmer_import(request):
    """Confirme et exécute l'import des boutiques"""
    if request.method != 'POST':
        return redirect('marche_app:importer')
    
    arrondissement = Arrondissement.objects.first()
    
    if not arrondissement:
        messages.error(request, '❌ Aucun arrondissement trouvé.')
        return redirect('marche_app:index')
    
    import_data = request.session.get('import_data', [])
    
    if not import_data:
        messages.error(request, '❌ Aucune donnée à importer.')
        return redirect('marche_app:importer')
    
    success_count = 0
    error_count = 0
    errors = []
    doublons = 0
    
    for idx, row in enumerate(import_data, 1):
        try:
            nom = row.get('nom_boutique')
            proprietaire = row.get('proprietaire', 'Inconnu')
            telephone = row.get('telephone', 'Non renseigné')
            latitude = float(row.get('latitude', 0))
            longitude = float(row.get('longitude', 0))
            
            if not nom or not latitude or not longitude:
                error_count += 1
                errors.append(f"Ligne {idx}: Données manquantes")
                continue
            
            # Créer le point
            point = Point(longitude, latitude, srid=4326)
            
            # Vérifier les doublons
            existing = Boutique.objects.filter(
                arrondissement=arrondissement,
                point_geom__within=point.buffer(0.00001)
            )
            
            if existing.exists():
                doublons += 1
                errors.append(f"Ligne {idx}: Coordonnées en doublon (tolérance 1m)")
                continue
            
            # Créer la boutique
            boutique = Boutique(
                nom_boutique=str(nom),
                proprietaire=str(proprietaire),
                telephone=str(telephone),
                point_geom=point,
                arrondissement=arrondissement,
                collecte_par=request.user
            )
            boutique.save()
            success_count += 1
            
        except Exception as e:
            error_count += 1
            errors.append(f"Ligne {idx}: {str(e)}")
    
    request.session.pop('import_data', None)
    request.session.pop('import_total', None)
    
    # Messages de résultat
    if success_count > 0:
        messages.success(request, f'✅ {success_count} boutiques importées avec succès !')
    
    if doublons > 0:
        messages.warning(request, f'⚠️ {doublons} doublons ignorés (coordonnées déjà existantes)')
    
    if error_count > 0:
        messages.error(request, f'❌ {error_count} erreurs rencontrées.')
    
    return redirect('marche_app:importer')

@login_required
def modifier_boutique(request, boutique_id):
    """Modifier une boutique existante"""
    boutique = get_object_or_404(Boutique, id=boutique_id)
    arrondissement = Arrondissement.objects.first()
    
    # Vérifier que l'utilisateur a le droit de modifier
    if not request.user.is_staff and boutique.collecte_par != request.user:
        messages.error(request, '❌ Vous n\'avez pas le droit de modifier cette boutique.')
        return redirect('marche_app:index')
    
    if request.method == 'POST':
        form = BoutiqueForm(request.POST, request.FILES, instance=boutique)
        if form.is_valid():
            form.save()
            messages.success(request, f'✅ Boutique "{boutique.nom_boutique}" modifiée avec succès !')
            return redirect('marche_app:index')
    else:
        # Pré-remplir le formulaire avec les coordonnées
        form = BoutiqueForm(instance=boutique, initial={
            'latitude': boutique.latitude,
            'longitude': boutique.longitude,
        })
    
    context = {
        'form': form,
        'boutique': boutique,
        'arrondissement': arrondissement,
        'is_modification': True,
    }
    
    return render(request, 'marche_app/ajouter_boutique.html', context)

@login_required
def supprimer_boutique(request, boutique_id):
    """Supprimer une boutique"""
    boutique = get_object_or_404(Boutique, id=boutique_id)
    
    # Vérifier que l'utilisateur a le droit de supprimer
    if not request.user.is_staff and boutique.collecte_par != request.user:
        messages.error(request, '❌ Vous n\'avez pas le droit de supprimer cette boutique.')
        return redirect('marche_app:index')
    
    if request.method == 'POST':
        nom = boutique.nom_boutique
        boutique.delete()
        messages.success(request, f'✅ Boutique "{nom}" supprimée avec succès !')
        return redirect('marche_app:index')
    
    context = {
        'boutique': boutique,
        'arrondissement': Arrondissement.objects.first(),
    }
    
    return render(request, 'marche_app/supprimer_boutique.html', context)

def evolution_api(request):
    """
    API pour les données d'évolution des boutiques
    """
    arrondissement = Arrondissement.objects.first()
    
    if not arrondissement:
        return JsonResponse([], safe=False)
    
    # Derniers 30 jours
    end_date = timezone.now()
    start_date = end_date - timedelta(days=30)
    
    # Récupérer les données groupées par jour
    from django.db.models import Count
    from django.db.models.functions import TruncDate
    
    evolution_data = (
        Boutique.objects
        .filter(
            arrondissement=arrondissement,
            collecte_le__gte=start_date
        )
        .annotate(date=TruncDate('collecte_le'))
        .values('date')
        .annotate(count=Count('id'))
        .order_by('date')
    )
    
    # Si pas de données, générer des données fictives pour démonstration
    if not evolution_data:
        # Créer des données de démonstration
        data = []
        current = start_date
        while current <= end_date:
            data.append({
                'date': current.strftime('%d/%m'),
                'count': 0
            })
            current += timedelta(days=1)
        return JsonResponse(data, safe=False)
    
    # Formater les données
    result = []
    for item in evolution_data:
        result.append({
            'date': item['date'].strftime('%d/%m'),
            'count': item['count']
        })
    
    return JsonResponse(result, safe=False)

@login_required
def exporter_excel(request):
    """
    Exporte toutes les boutiques en Excel
    """
    arrondissement = Arrondissement.objects.first()
    
    if not arrondissement:
        messages.error(request, '❌ Aucun arrondissement trouvé.')
        return redirect('marche_app:dashboard')
    
    # Récupérer les boutiques (admin voit tout, agent voit ses propres boutiques)
    if request.user.is_staff:
        boutiques = Boutique.objects.filter(arrondissement=arrondissement)
    else:
        boutiques = Boutique.objects.filter(
            arrondissement=arrondissement,
            collecte_par=request.user
        )
    
    # Créer un DataFrame
    data = []
    for b in boutiques:
        data.append({
            'Nom boutique': b.nom_boutique,
            'Propriétaire': b.proprietaire,
            'Téléphone': b.telephone,
            'Latitude': b.latitude,
            'Longitude': b.longitude,
            'Collecté par': b.collecte_par.username if b.collecte_par else '-',
            'Date collecte': b.collecte_le.strftime('%d/%m/%Y %H:%M'),
            'Dans arrondissement': 'Oui' if b.est_dans_arrondissement() else 'Non'
        })
    
    df = pd.DataFrame(data)
    
    # Créer le fichier Excel
    output = BytesIO()
    with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
        df.to_excel(writer, sheet_name='Boutiques', index=False)
        
        # Ajuster les colonnes
        workbook = writer.book
        worksheet = writer.sheets['Boutiques']
        
        for i, col in enumerate(df.columns):
            column_width = max(df[col].astype(str).map(len).max(), len(col)) + 2
            worksheet.set_column(i, i, min(column_width, 30))
    
    # Préparer la réponse
    output.seek(0)
    response = HttpResponse(
        output.read(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename=boutiques_{arrondissement.nom}_{timezone.now().strftime("%Y%m%d")}.xlsx'
    
    return response
@login_required
def rechercher_boutiques(request):
    """Recherche avancée de boutiques"""
    arrondissement = Arrondissement.objects.first()
    query = request.GET.get('q', '')
    proprietaire = request.GET.get('proprietaire', '')
    date_debut = request.GET.get('date_debut', '')
    date_fin = request.GET.get('date_fin', '')
    
    # Vérifier le rôle
    try:
        role = request.user.profil.role if hasattr(request.user, 'profil') else 'agent'
    except:
        role = 'agent'
    
    # Base de la requête selon le rôle
    if role == 'admin' or role == 'superviseur':
        # Superviseur et Admin voient toutes les boutiques
        boutiques = Boutique.objects.filter(arrondissement=arrondissement)
        est_superviseur = True
    else:
        # Agent voit seulement ses propres boutiques
        boutiques = Boutique.objects.filter(
            arrondissement=arrondissement,
            collecte_par=request.user
        )
        est_superviseur = False
    
    # Appliquer les filtres
    if query:
        boutiques = boutiques.filter(
            models.Q(nom_boutique__icontains=query) |
            models.Q(telephone__icontains=query)
        )
    
    if proprietaire:
        boutiques = boutiques.filter(proprietaire__icontains=proprietaire)
    
    if date_debut:
        boutiques = boutiques.filter(collecte_le__gte=date_debut)
    
    if date_fin:
        boutiques = boutiques.filter(collecte_le__lte=date_fin)
    
    # Préparer les données pour l'affichage
    results = []
    for b in boutiques[:50]:  # Limiter à 50 résultats
        results.append({
            'id': b.id,
            'nom': b.nom_boutique,
            'proprietaire': b.proprietaire,
            'telephone': b.telephone,
            'latitude': b.latitude,
            'longitude': b.longitude,
            'collecte_le': b.collecte_le.strftime('%d/%m/%Y %H:%M'),
            'collecte_par': b.collecte_par.username if b.collecte_par else '-',
        })
    
    context = {
        'arrondissement': arrondissement,
        'results': results,
        'query': query,
        'proprietaire': proprietaire,
        'date_debut': date_debut,
        'date_fin': date_fin,
        'total': len(results),
        'is_authenticated': request.user.is_authenticated,
        'is_staff': request.user.is_staff,
        'est_superviseur': est_superviseur,
        'user_role': role,
    }
    
    return render(request, 'marche_app/rechercher.html', context)


def est_admin(user):
    """Vérifier si l'utilisateur est administrateur"""
    return user.is_authenticated and (user.is_staff or user.is_superuser)

@login_required
def gestion_utilisateurs(request):
    """Gestion des utilisateurs (admin uniquement)"""
    # Vérifier que l'utilisateur est admin
    try:
        role = request.user.profil.role if hasattr(request.user, 'profil') else 'agent'
    except:
        role = 'agent'
    
    # Seul l'admin peut accéder à cette page
    if role != 'admin' and not request.user.is_staff:
        messages.error(request, '❌ Accès non autorisé. Vous devez être administrateur.')
        return redirect('marche_app:index')
    
    utilisateurs = User.objects.all().order_by('username')
    arrondissements = Arrondissement.objects.all()
    
    # Statistiques
    total_utilisateurs = utilisateurs.count()
    total_agents = User.objects.filter(profil__role='agent').count()
    total_superviseurs = User.objects.filter(profil__role='superviseur').count()
    total_admins = User.objects.filter(profil__role='admin').count()
    
    context = {
        'utilisateurs': utilisateurs,
        'arrondissements': arrondissements,
        'total_utilisateurs': total_utilisateurs,
        'total_agents': total_agents,
        'total_superviseurs': total_superviseurs,
        'total_admins': total_admins,
        'user_role': role,
    }
    
    return render(request, 'marche_app/gestion_utilisateurs.html', context)
@login_required
def modifier_utilisateur(request, user_id):
    """Modifier un utilisateur (admin uniquement)"""
    # Vérifier que l'utilisateur est admin
    try:
        role = request.user.profil.role if hasattr(request.user, 'profil') else 'agent'
    except:
        role = 'agent'
    
    if role != 'admin' and not request.user.is_staff:
        messages.error(request, '❌ Accès non autorisé.')
        return redirect('marche_app:index')
    
    user = get_object_or_404(User, id=user_id)
    
    if request.method == 'POST':
        # Mettre à jour les informations
        user.username = request.POST.get('username', user.username)
        user.email = request.POST.get('email', user.email)
        user.is_staff = request.POST.get('is_staff') == 'on'
        user.is_active = request.POST.get('is_active') == 'on'
        
        # Mettre à jour le profil
        user.profil.role = request.POST.get('role', user.profil.role)
        user.profil.telephone = request.POST.get('telephone', user.profil.telephone)
        
        arrondissement_id = request.POST.get('arrondissement')
        if arrondissement_id:
            user.profil.arrondissement_id = arrondissement_id
        
        user.save()
        user.profil.save()
        
        messages.success(request, f'✅ Utilisateur "{user.username}" modifié avec succès !')
        return redirect('marche_app:gestion_utilisateurs')
    
    context = {
        'user_edit': user,
        'arrondissements': Arrondissement.objects.all(),
        'user_role': role,
    }
    
    return render(request, 'marche_app/modifier_utilisateur.html', context)

@login_required
def supprimer_utilisateur(request, user_id):
    """Supprimer un utilisateur (admin uniquement)"""
    # Vérifier que l'utilisateur est admin
    try:
        role = request.user.profil.role if hasattr(request.user, 'profil') else 'agent'
    except:
        role = 'agent'
    
    if role != 'admin' and not request.user.is_staff:
        messages.error(request, '❌ Accès non autorisé.')
        return redirect('marche_app:index')
    
    user = get_object_or_404(User, id=user_id)
    
    if user == request.user:
        messages.error(request, '❌ Vous ne pouvez pas supprimer votre propre compte.')
        return redirect('marche_app:gestion_utilisateurs')
    
    if request.method == 'POST':
        username = user.username
        user.delete()
        messages.success(request, f'✅ Utilisateur "{username}" supprimé avec succès !')
        return redirect('marche_app:gestion_utilisateurs')
    
    context = {
        'user_delete': user,
        'user_role': role,
    }
    
    return render(request, 'marche_app/supprimer_utilisateur.html', context)

@login_required
def creer_utilisateur(request):
    """Créer un nouvel utilisateur (admin uniquement)"""
    # Vérifier que l'utilisateur est admin
    try:
        role = request.user.profil.role if hasattr(request.user, 'profil') else 'agent'
    except:
        role = 'agent'
    
    if role != 'admin' and not request.user.is_staff:
        messages.error(request, '❌ Accès non autorisé.')
        return redirect('marche_app:index')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        email = request.POST.get('email')
        role = request.POST.get('role', 'agent')
        telephone = request.POST.get('telephone', '')
        
        # Vérifier si l'utilisateur existe déjà
        if User.objects.filter(username=username).exists():
            messages.error(request, '❌ Ce nom d\'utilisateur existe déjà.')
            return redirect('marche_app:creer_utilisateur')
        
        # Créer l'utilisateur
        user = User.objects.create_user(
            username=username,
            password=password,
            email=email,
            is_staff=(role == 'admin' or role == 'superviseur')
        )
        
        # Mettre à jour le profil
        user.profil.role = role
        user.profil.telephone = telephone
        
        arrondissement_id = request.POST.get('arrondissement')
        if arrondissement_id:
            user.profil.arrondissement_id = arrondissement_id
        
        user.profil.save()
        
        messages.success(request, f'✅ Utilisateur "{username}" créé avec succès !')
        return redirect('marche_app:gestion_utilisateurs')
    
    context = {
        'arrondissements': Arrondissement.objects.all(),
        'user_role': role,
    }
    
    return render(request, 'marche_app/creer_utilisateur.html', context)

@login_required
@user_passes_test(est_admin)
def supprimer_utilisateur(request, user_id):
    """Supprimer un utilisateur (admin uniquement)"""
    user = get_object_or_404(User, id=user_id)
    
    if user == request.user:
        messages.error(request, '❌ Vous ne pouvez pas supprimer votre propre compte.')
        return redirect('marche_app:gestion_utilisateurs')
    
    if request.method == 'POST':
        username = user.username
        user.delete()
        messages.success(request, f'✅ Utilisateur "{username}" supprimé avec succès !')
        return redirect('marche_app:gestion_utilisateurs')
    
    context = {
        'user_delete': user,
    }
    
    return render(request, 'marche_app/supprimer_utilisateur.html', context)

@login_required
@user_passes_test(est_admin)
def creer_utilisateur(request):
    """Créer un nouvel utilisateur (admin uniquement)"""
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        email = request.POST.get('email')
        role = request.POST.get('role', 'agent')
        telephone = request.POST.get('telephone', '')
        
        # Vérifier si l'utilisateur existe déjà
        if User.objects.filter(username=username).exists():
            messages.error(request, '❌ Ce nom d\'utilisateur existe déjà.')
            return redirect('marche_app:creer_utilisateur')
        
        # Créer l'utilisateur
        user = User.objects.create_user(
            username=username,
            password=password,
            email=email,
            is_staff=(role == 'admin' or role == 'superviseur')
        )
        
        # Mettre à jour le profil
        user.profil.role = role
        user.profil.telephone = telephone
        
        arrondissement_id = request.POST.get('arrondissement')
        if arrondissement_id:
            user.profil.arrondissement_id = arrondissement_id
        
        user.profil.save()
        
        messages.success(request, f'✅ Utilisateur "{username}" créé avec succès !')
        return redirect('marche_app:gestion_utilisateurs')
    
    context = {
        'arrondissements': Arrondissement.objects.all(),
    }
    
    return render(request, 'marche_app/creer_utilisateur.html', context)

@login_required
def vues_agents(request):
    """Vue superviseur : voir tous les agents et leurs statistiques"""
    # Vérifier que l'utilisateur est superviseur ou admin
    try:
        role = request.user.profil.role if hasattr(request.user, 'profil') else 'agent'
    except:
        role = 'agent'
    
    if role not in ['admin', 'superviseur']:
        messages.error(request, '❌ Accès non autorisé.')
        return redirect('marche_app:index')
    
    arrondissement = Arrondissement.objects.first()
    
    # Récupérer tous les agents
    agents = User.objects.filter(is_active=True).order_by('username')
    
    # Statistiques par agent
    agents_stats = []
    for agent in agents:
        try:
            role_agent = agent.profil.get_role_display() if hasattr(agent, 'profil') else 'Agent'
        except:
            role_agent = 'Agent'
        
        nb_boutiques = Boutique.objects.filter(
            arrondissement=arrondissement,
            collecte_par=agent
        ).count()
        
        derniere_activite = Boutique.objects.filter(
            collecte_par=agent
        ).order_by('-collecte_le').first()
        
        agents_stats.append({
            'username': agent.username,
            'email': agent.email,
            'role': role_agent,
            'nb_boutiques': nb_boutiques,
            'derniere_activite': derniere_activite.collecte_le if derniere_activite else None,
            'est_actif': agent.is_active,
            'is_staff': agent.is_staff,
        })
    
    context = {
        'arrondissement': arrondissement,
        'agents_stats': agents_stats,
        'total_agents': len(agents_stats),
        'total_boutiques': Boutique.objects.filter(arrondissement=arrondissement).count(),
    }
    
    return render(request, 'marche_app/vue_agents.html', context)