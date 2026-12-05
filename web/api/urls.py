from django.urls import path

from . import views

urlpatterns = [
    path("students/<str:tg_id>/profile", views.ProfileView.as_view()),
    path("students/<str:tg_id>/vocabulary", views.VocabularyView.as_view()),
    path("students/<str:tg_id>/attempts", views.AttemptView.as_view()),
    path("students/<str:tg_id>/progress", views.ProgressView.as_view()),
    path("link", views.LinkView.as_view()),
]
