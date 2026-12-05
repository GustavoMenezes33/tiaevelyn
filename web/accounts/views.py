"""Vínculo com o Telegram e telas do professor."""
from django import forms
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Count, Max, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from progress import services as progress
from progress.models import CanDoStatus, LevelChange
from progress.views import current_student, dashboard_context, history_context, track_context

from .models import LEVELS, StudentProfile, TelegramLinkCode, is_teacher
from .services import create_student

INACTIVE_DAYS = 7

teacher_required = user_passes_test(is_teacher)


# ------------------------------------------------------------------ aluno

@login_required
def link_telegram_view(request):
    student = current_student(request)
    if request.method == "POST":
        TelegramLinkCode.issue(student)
        return redirect("link_telegram")
    code = student.link_codes.filter(used_at__isnull=True).order_by("-created_at").first()
    if code and not code.is_valid:
        code = None
    return render(request, "accounts/link_telegram.html", {
        "code": code, "bot_url": settings.TELEGRAM_BOT_URL, "linked": bool(student.telegram_user_id),
        "expires_at": code.created_at + TelegramLinkCode.TTL if code else None,
    })


# ------------------------------------------------------------------ professor

@login_required
@teacher_required
def teacher_students(request):
    q = request.GET.get("q", "").strip()
    qs = (StudentProfile.objects.select_related("user")
          .filter(user__is_active=True)
          .annotate(last_activity=Max("attempts__created_at"),
                    attempts_count=Count("attempts", distinct=True),
                    done_count=Count("can_do_statuses", filter=Q(can_do_statuses__status=CanDoStatus.Status.DONE),
                                     distinct=True))
          .order_by("user__first_name", "user__username"))
    if q:
        qs = qs.filter(Q(user__username__icontains=q) | Q(user__first_name__icontains=q) | Q(user__last_name__icontains=q))
    limit = timezone.now() - timezone.timedelta(days=INACTIVE_DAYS)
    rows = []
    for s in qs:
        p = progress.level_progress(s)
        rows.append({"s": s, "p": p, "inactive": s.last_activity is None or s.last_activity < limit})
    return render(request, "accounts/teacher_students.html", {"rows": rows, "q": q, "inactive_days": INACTIVE_DAYS})


class LevelChangeForm(forms.Form):
    to_level = forms.ChoiceField(label="Novo nível", choices=[(lv, lv) for lv in LEVELS])
    note = forms.CharField(label="Motivo", max_length=300)


class StudentEditForm(forms.ModelForm):
    goals_text = forms.CharField(label="Objetivos (um por linha)", widget=forms.Textarea(attrs={"rows": 3}), required=False)
    interests_text = forms.CharField(label="Interesses (um por linha)", widget=forms.Textarea(attrs={"rows": 3}), required=False)

    class Meta:
        model = StudentProfile
        fields = []

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["goals_text"].initial = "\n".join(self.instance.goals)
        self.fields["interests_text"].initial = "\n".join(self.instance.interests)

    def save(self, commit=True):
        split = lambda t: [line.strip() for line in t.splitlines() if line.strip()]  # noqa: E731
        self.instance.goals = split(self.cleaned_data["goals_text"])
        self.instance.interests = split(self.cleaned_data["interests_text"])
        if commit:
            self.instance.save()
        return self.instance


@login_required
@teacher_required
def teacher_student_detail(request, pk: int):
    student = get_object_or_404(StudentProfile.objects.select_related("user"), pk=pk)
    level_form = LevelChangeForm(initial={"to_level": student.level or "A1"})
    edit_form = StudentEditForm(instance=student)
    ctx = dashboard_context(student)
    level = request.GET.get("nivel") or progress.track_level(student)
    if level not in LEVELS:
        level = progress.track_level(student)
    ctx.update(track_context(student, level))
    ctx.update(history_context(request, student))
    ctx.update({"level_form": level_form, "edit_form": edit_form, "teacher_view": True})
    return render(request, "accounts/teacher_student_detail.html", ctx)


@login_required
@teacher_required
@require_POST
def teacher_change_level(request, pk: int):
    student = get_object_or_404(StudentProfile, pk=pk)
    form = LevelChangeForm(request.POST)
    if form.is_valid():
        progress.change_level(student, form.cleaned_data["to_level"], LevelChange.Reason.PROFESSOR,
                              by=request.user, note=form.cleaned_data["note"])
        messages.success(request, f"Nível de {student.display_name} alterado para {form.cleaned_data['to_level']}.")
    else:
        messages.error(request, "Informe o novo nível e o motivo.")
    return redirect("teacher_student_detail", pk=pk)


@login_required
@teacher_required
@require_POST
def teacher_edit_student(request, pk: int):
    student = get_object_or_404(StudentProfile, pk=pk)
    form = StudentEditForm(request.POST, instance=student)
    if form.is_valid():
        form.save()
        messages.success(request, "Objetivos e interesses atualizados.")
    return redirect("teacher_student_detail", pk=pk)


class NewStudentForm(forms.Form):
    first_name = forms.CharField(label="Nome", max_length=150)
    last_name = forms.CharField(label="Sobrenome", max_length=150, required=False)
    username = forms.CharField(label="Usuário", max_length=150)
    email = forms.EmailField(label="E-mail", required=False)
    password = forms.CharField(label="Senha inicial", widget=forms.PasswordInput, min_length=8)

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        if username.startswith("tg_"):
            raise forms.ValidationError("O prefixo tg_ é reservado para alunos do Telegram.")
        if get_user_model().objects.filter(username__iexact=username).exists():
            raise forms.ValidationError("Este usuário já existe.")
        return username


@login_required
@teacher_required
def teacher_new_student(request):
    form = NewStudentForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        student = create_student(d["username"], d["password"], d["first_name"], d["last_name"], d["email"])
        messages.success(request, f"Aluno {student.display_name} criado. Passe o usuário e a senha para ele.")
        return redirect("teacher_student_detail", pk=student.pk)
    return render(request, "accounts/teacher_new_student.html", {"form": form})
