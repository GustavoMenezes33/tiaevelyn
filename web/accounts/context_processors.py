from .models import is_teacher


def roles(request):
    user = getattr(request, "user", None)
    if not user or not user.is_authenticated:
        return {"is_teacher": False, "student": None}
    return {"is_teacher": is_teacher(user), "student": getattr(user, "student", None)}
