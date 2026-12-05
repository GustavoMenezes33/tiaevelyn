from django.core.management.base import BaseCommand
from django.db import transaction

from curriculum.models import CanDo, QuizQuestion, TaskTemplate
from curriculum.seed_data import AREA_BY_LETTER, CURRICULUM, QUIZZES


class Command(BaseCommand):
    help = "Carrega (ou atualiza) os can-dos, tarefas e quizzes do currículo. Pode rodar várias vezes."

    @transaction.atomic
    def handle(self, *args, **options):
        n_can, n_task, n_quiz = 0, 0, 0
        for level, items in CURRICULUM.items():
            for order, (code, description, required, tasks) in enumerate(items):
                area = AREA_BY_LETTER[code.split("-")[1]]
                can_do, _ = CanDo.objects.update_or_create(
                    code=code,
                    defaults={"level": level, "area": area, "description": description,
                              "required": required, "order": order},
                )
                n_can += 1
                for title, skill, prompt in tasks:
                    TaskTemplate.objects.update_or_create(
                        can_do=can_do, title=title, defaults={"skill": skill, "prompt": prompt, "channel": "telegram"},
                    )
                    n_task += 1
                if code in QUIZZES:
                    TaskTemplate.objects.update_or_create(
                        can_do=can_do, title="Quiz no portal",
                        defaults={"skill": "quiz", "channel": "web", "prompt": "Responda o quiz deste can-do no portal."},
                    )
                    n_task += 1
        for code, questions in QUIZZES.items():
            can_do = CanDo.objects.get(code=code)
            for statement, choices, correct, explanation in questions:
                QuizQuestion.objects.update_or_create(
                    can_do=can_do, statement=statement,
                    defaults={"options": choices, "correct_index": correct, "explanation": explanation},
                )
                n_quiz += 1
        if options["verbosity"] > 0:
            self.stdout.write(self.style.SUCCESS(f"Currículo pronto: {n_can} can-dos, {n_task} tarefas, {n_quiz} questões."))
