"""Telas do aluno: painel, trilha, histórico, revisão de vocabulário e quiz."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.models import LEVELS, StudentProfile, is_teacher
from curriculum.models import Area, CanDo, Channel

from . import services
from .models import ActivityAttempt, CanDoStatus


def current_student(request) -> StudentProfile:
    student = getattr(request.user, "student", None)
    if student is None:
        raise Http404("Esta conta não tem perfil de aluno.")
    return student


@login_required
def home(request):
    if is_teacher(request.user) and not hasattr(request.user, "student"):
        return redirect("teacher_students")
    return redirect("dashboard")


def dashboard_context(student: StudentProfile) -> dict:
    p = services.level_progress(student)
    return {
        "s": student,
        "progress": p,
        "recent": student.attempts.select_related("can_do")[:6],
        "due_count": services.due_vocabulary(student).count(),
        "vocab_count": student.vocabulary.count(),
        "done_total": student.can_do_statuses.filter(status=CanDoStatus.Status.DONE).count(),
        "attempt_total": student.attempts.count(),
        "level_changes": student.level_changes.select_related("changed_by")[:5],
        "levels": LEVELS,
    }


@login_required
def dashboard(request):
    return render(request, "progress/dashboard.html", dashboard_context(current_student(request)))


def track_context(student: StudentProfile, level: str) -> dict:
    statuses = {s.can_do_id: s for s in student.can_do_statuses.filter(can_do__level=level)}
    groups = []
    for area_value, area_label in Area.choices:
        rows = []
        for cd in CanDo.objects.filter(level=level, area=area_value).prefetch_related("tasks", "quiz_questions"):
            st = statuses.get(cd.id)
            rows.append({
                "can_do": cd,
                "status": st.status if st else CanDoStatus.Status.PENDING,
                "evidences": st.evidences if st else 0,
                "best_score": st.best_score if st else 0,
                "has_quiz": cd.quiz_questions.exists(),
            })
        if rows:
            groups.append({"area": area_label, "rows": rows})
    return {"s": student, "groups": groups, "level": level, "levels": LEVELS,
            "current_level": services.track_level(student)}


@login_required
def track(request):
    student = current_student(request)
    level = request.GET.get("nivel") or services.track_level(student)
    if level not in LEVELS:
        raise Http404
    ctx = track_context(student, level)
    ctx["progress"] = services.level_progress(student)
    return render(request, "progress/track.html", ctx)


def history_context(request, student: StudentProfile) -> dict:
    qs = student.attempts.select_related("can_do")
    channel = request.GET.get("canal") or ""
    skill = request.GET.get("skill") or ""
    if channel:
        qs = qs.filter(channel=channel)
    if skill:
        qs = qs.filter(skill=skill)
    page = Paginator(qs, 20).get_page(request.GET.get("page"))
    skills = student.attempts.order_by().values_list("skill", flat=True).distinct()
    return {"s": student, "page": page, "channel": channel, "skill": skill,
            "channels": Channel.choices, "skills": sorted(set(skills))}


@login_required
def history(request):
    return render(request, "progress/history.html", history_context(request, current_student(request)))


# ------------------------------------------------------------- revisão espaçada

GRADE_BUTTONS = [("errei", "Errei"), ("dificil", "Difícil"), ("bom", "Bom"), ("facil", "Fácil")]

@login_required
def review(request):
    student = current_student(request)
    item = services.due_vocabulary(student).first()
    ctx = {"item": item, "due_count": services.due_vocabulary(student).count(),
           "vocab_count": student.vocabulary.count(), "grades": GRADE_BUTTONS}
    template = "progress/_review_card.html" if request.headers.get("HX-Request") else "progress/review.html"
    return render(request, template, ctx)


@login_required
@require_POST
def review_grade(request, item_id: int):
    student = current_student(request)
    item = get_object_or_404(student.vocabulary, pk=item_id)
    grade = request.POST.get("grade")
    if grade not in services.REVIEW_GRADES:
        raise Http404
    services.sm2_review(item, services.REVIEW_GRADES[grade])
    nxt = services.due_vocabulary(student).first()
    return render(request, "progress/_review_card.html", {
        "item": nxt, "due_count": services.due_vocabulary(student).count(),
        "vocab_count": student.vocabulary.count(), "last": item, "grades": GRADE_BUTTONS,
    })


@login_required
def vocabulary(request):
    student = current_student(request)
    page = Paginator(student.vocabulary.all(), 50).get_page(request.GET.get("page"))
    return render(request, "progress/vocabulary.html", {"page": page, "now": timezone.now()})


# ------------------------------------------------------------- quiz web

@login_required
def quiz(request, code: str):
    student = current_student(request)
    can_do = get_object_or_404(CanDo, code=code)
    questions = list(can_do.quiz_questions.all())
    if not questions:
        raise Http404("Este can-do não tem quiz.")

    if request.method == "POST":
        answers, correct = [], 0
        for q in questions:
            raw = request.POST.get(f"q{q.id}")
            chosen = int(raw) if raw is not None and raw.isdigit() else None
            ok = chosen == q.correct_index
            correct += ok
            answers.append({"q": q, "chosen": chosen, "ok": ok})
        score = round(100 * correct / len(questions))
        task = can_do.tasks.filter(channel=Channel.WEB).first()
        result = services.record_attempt(
            student, skill="quiz", channel=Channel.WEB, score=score, can_do=can_do, task=task,
            summary=f"Quiz {can_do.code}: {correct}/{len(questions)} certas.",
            details={"answers": {str(a["q"].id): a["chosen"] for a in answers}},
        )
        passing = services._rules()["PASSING_SCORE"]
        if score >= passing:
            messages.success(request, f"Você acertou {correct} de {len(questions)} ({score}). Conta como evidência!")
        else:
            messages.warning(request, f"Você acertou {correct} de {len(questions)} ({score}). Precisa de {passing} para contar.")
        return render(request, "progress/quiz_result.html", {
            "can_do": can_do, "answers": answers, "score": score, "status": result.can_do_status,
        })

    return render(request, "progress/quiz.html", {"can_do": can_do, "questions": questions})
