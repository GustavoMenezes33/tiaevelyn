"""Autenticação da API: só o bot do Telegram, com um token de serviço compartilhado."""
import hmac

from django.conf import settings
from rest_framework import authentication, exceptions, permissions


class BotPrincipal:
    is_authenticated = True
    username = "telegram-bot"


class BotTokenAuthentication(authentication.BaseAuthentication):
    keyword = "Bearer"

    def authenticate(self, request):
        header = request.headers.get("Authorization", "")
        if not header.startswith(f"{self.keyword} "):
            return None
        token = header[len(self.keyword) + 1:].strip()
        expected = settings.BOT_API_TOKEN
        if not expected or not hmac.compare_digest(token, expected):
            raise exceptions.AuthenticationFailed("Token inválido.")
        return BotPrincipal(), token

    def authenticate_header(self, request):
        return self.keyword


class IsBot(permissions.BasePermission):
    def has_permission(self, request, view):
        return isinstance(request.user, BotPrincipal)
