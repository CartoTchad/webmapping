from django.urls import path
from . import views

app_name = 'marche_app'

urlpatterns = [
    # Pages principales
    path('', views.index, name='index'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('ajouter/', views.ajouter_boutique, name='ajouter_boutique'),
    path('importer/', views.importer_boutiques, name='importer'),
    path('confirmer-import/', views.confirmer_import, name='confirmer_import'),
    path('rechercher/', views.rechercher_boutiques, name='rechercher'),
    
    # API
    path('api/boutiques/', views.boutiques_json, name='boutiques_json'),
    path('api/evolution/', views.evolution_api, name='evolution_api'),
    
    # CRUD Boutiques
    path('modifier/<int:boutique_id>/', views.modifier_boutique, name='modifier_boutique'),
    path('supprimer/<int:boutique_id>/', views.supprimer_boutique, name='supprimer_boutique'),
    
    # Authentification
    path('connexion/', views.connexion, name='connexion'),
    path('deconnexion/', views.deconnexion, name='deconnexion'),
    
    # Gestion des utilisateurs (admin uniquement)
    path('gestion-utilisateurs/', views.gestion_utilisateurs, name='gestion_utilisateurs'),
    path('creer-utilisateur/', views.creer_utilisateur, name='creer_utilisateur'),
    path('modifier-utilisateur/<int:user_id>/', views.modifier_utilisateur, name='modifier_utilisateur'),
    path('supprimer-utilisateur/<int:user_id>/', views.supprimer_utilisateur, name='supprimer_utilisateur'),
    
    # Superviseur
    path('vues-agents/', views.vues_agents, name='vues_agents'),  # CORRIGÉ
    
    # Export
    path('exporter/', views.exporter_excel, name='exporter_excel'),
]