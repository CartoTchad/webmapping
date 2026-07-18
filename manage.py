#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import os
import sys


def main():
    """Run administrative tasks."""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    execute_from_command_line(sys.argv)

# Script automatique de création de l'admin pour Render
import os
from django.contrib.auth import get_user_model

try:
    User = get_user_model()
    # On vérifie si l'admin existe déjà pour éviter les doublons
    if not User.objects.filter(username='whizgeek').exists():
        User.objects.create_superuser('whizgeek', 'admin@cartotchad.com', 'Whiz1234')
        print("✅ Superutilisateur créé avec succès !")
except Exception as e:
    print(f"Note: {e}")
if __name__ == '__main__':
    main()
