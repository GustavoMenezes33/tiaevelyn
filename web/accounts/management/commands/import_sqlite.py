import json
import sqlite3
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from accounts.services import student_for_telegram
from progress.models import LevelChange
from progress.services import add_vocabulary, change_level

DEFAULT_DB = settings.BASE_DIR.parent / "data" / "tiaevelyn.db"
REASON_BY_SOURCE = {"nivelamento": LevelChange.Reason.NIVELAMENTO, "observacao": LevelChange.Reason.OBSERVACAO,
                    "manual": LevelChange.Reason.MANUAL}


def _list(raw) -> list:
    try:
        value = json.loads(raw or "[]")
        return [v for v in value if isinstance(v, str)] if isinstance(value, list) else []
    except json.JSONDecodeError:
        return []


class Command(BaseCommand):
    help = "Importa perfis e vocabulário do SQLite antigo do bot (data/tiaevelyn.db). Pode rodar mais de uma vez."

    def add_arguments(self, parser):
        parser.add_argument("--db", default=str(DEFAULT_DB), help="Caminho do SQLite do bot")

    @transaction.atomic
    def handle(self, *args, **opts):
        path = Path(opts["db"])
        if not path.exists():
            raise CommandError(f"Arquivo não encontrado: {path}")
        con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        con.row_factory = sqlite3.Row
        cols = {r["name"] for r in con.execute("PRAGMA table_info(student_profiles)")}
        profiles = vocab = 0

        for row in con.execute("SELECT * FROM student_profiles"):
            student = student_for_telegram(row["user_id"])
            for field in ("frequent_errors", "studied_topics", "goals", "interests"):
                if field in cols:
                    merged = list(dict.fromkeys(getattr(student, field) + _list(row[field])))
                    setattr(student, field, merged)
            student.save()
            if row["level"] and row["level"] != student.level:
                reason = REASON_BY_SOURCE.get(row["level_source"], LevelChange.Reason.OBSERVACAO)
                change_level(student, row["level"], reason, note="Importado do SQLite do bot")
            profiles += 1

        users = {r["user_id"] for r in con.execute("SELECT DISTINCT user_id FROM vocabulary")}
        for user_id in users:
            student = student_for_telegram(user_id)
            items = [dict(r) for r in con.execute(
                "SELECT term, meaning, COALESCE(example, '') AS example, COALESCE(source, '') AS source "
                "FROM vocabulary WHERE user_id = ? ORDER BY id", (user_id,))]
            for it in items:
                vocab += add_vocabulary(student, [it], it["source"])
        con.close()
        self.stdout.write(self.style.SUCCESS(f"Importados: {profiles} perfis, {vocab} termos novos de vocabulário."))
