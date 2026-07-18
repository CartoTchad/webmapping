from django.utils import timezone
from django.contrib import messages
import datetime

class SessionTimeoutMiddleware:
    """
    Middleware pour gérer le temps de session
    """
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        response = self.get_response(request)
        
        if request.user.is_authenticated:
            # Ajouter le temps restant dans les cookies
            if request.session.get('expiry_time'):
                expiry_time = request.session.get('expiry_time')
                remaining = expiry_time - timezone.now().timestamp()
                if remaining > 0:
                    response.set_cookie('session_remaining', int(remaining), max_age=3600)
                else:
                    response.set_cookie('session_remaining', 0)
            else:
                # Définir le temps d'expiration
                from django.conf import settings
                expiry = timezone.now().timestamp() + settings.SESSION_COOKIE_AGE
                request.session['expiry_time'] = expiry
                response.set_cookie('session_remaining', settings.SESSION_COOKIE_AGE, max_age=3600)
        
        return response