from django.contrib import admin
from django.urls import include, path

from accounts import views as accounts
from progress import views as progress

urlpatterns = [
    path("", progress.home, name="home"),
    path("painel/", progress.dashboard, name="dashboard"),
    path("trilha/", progress.track, name="track"),
    path("historico/", progress.history, name="history"),
    path("vocabulario/", progress.vocabulary, name="vocabulary"),
    path("revisao/", progress.review, name="review"),
    path("revisao/<int:item_id>/", progress.review_grade, name="review_grade"),
    path("quiz/<str:code>/", progress.quiz, name="quiz"),
    path("vincular/", accounts.link_telegram_view, name="link_telegram"),
    path("professor/", accounts.teacher_students, name="teacher_students"),
    path("professor/alunos/novo/", accounts.teacher_new_student, name="teacher_new_student"),
    path("professor/alunos/<int:pk>/", accounts.teacher_student_detail, name="teacher_student_detail"),
    path("professor/alunos/<int:pk>/nivel/", accounts.teacher_change_level, name="teacher_change_level"),
    path("professor/alunos/<int:pk>/editar/", accounts.teacher_edit_student, name="teacher_edit_student"),
    path("contas/", include("django.contrib.auth.urls")),
    path("api/v1/", include("api.urls")),
    path("admin/", admin.site.urls),
]
