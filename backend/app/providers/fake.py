"""Фейковый провайдер — детерминированный, без сетевых вызовов и ключей.

Умеет две вещи:
1. Возвращать правдоподобный валидный результат на основе входного текста.
2. По запросу эмулировать сбойные сценарии (для тестов путей ошибок):
   некорректный JSON, неверный severity, отсутствие поля, падение провайдера.
"""
from __future__ import annotations

import json
import re
from typing import Literal

from ..errors import ProviderFailure

FakeMode = Literal[
    "valid", "malformed_json", "invalid_severity", "missing_field", "raise"
]


class FakeProvider:
    name = "fake"

    def __init__(self, mode: FakeMode = "valid"):
        self.mode = mode

    async def generate(self, brief_text: str) -> str:
        if self.mode == "raise":
            raise ProviderFailure(detail="Fake provider forced failure")

        if self.mode == "malformed_json":
            # Обрезанный / битый JSON.
            return '{"summary": "oops", "goals": ['

        if self.mode == "invalid_severity":
            payload = self._build_payload(brief_text)
            payload["risks"] = [
                {"risk": "Сжатые сроки", "severity": "critical", "reason": "2 недели"}
            ]
            return json.dumps(payload, ensure_ascii=False)

        if self.mode == "missing_field":
            payload = self._build_payload(brief_text)
            payload.pop("recommended_next_action", None)
            return json.dumps(payload, ensure_ascii=False)

        return json.dumps(self._build_payload(brief_text), ensure_ascii=False)

    # -- эвристика для правдоподобного валидного ответа --------------------

    @staticmethod
    def _build_payload(brief_text: str) -> dict:
        text = brief_text.strip()
        first_sentence = re.split(r"(?<=[.!?])\s+", text)[0] if text else ""
        lowered = text.lower()

        goals: list[str] = []
        if any(w in lowered for w in ("landing", "page", "website", "site")):
            goals.append("Запустить целевую страницу / сайт")
        if any(w in lowered for w in ("email", "lead", "capture", "signup")):
            goals.append("Собирать email-адреса / лиды")
        if "seo" in lowered:
            goals.append("Обеспечить базовую SEO-оптимизацию")
        if not goals:
            goals.append("Уточнить и формализовать цель клиента")

        deliverables: list[str] = []
        if "copy" in lowered or "text" in lowered:
            deliverables.append("Тексты / копирайтинг")
        if "pricing" in lowered:
            deliverables.append("Блок с тизером цен")
        if "seo" in lowered:
            deliverables.append("Базовая SEO-настройка")
        if not deliverables:
            deliverables.append("Основной запрошенный артефакт")

        constraints: list[str] = []
        weeks = re.search(r"(\d+)\s*(week|weeks|нед)", lowered)
        if weeks:
            constraints.append(f"Срок: около {weeks.group(1)} недель")
        if any(w in lowered for w in ("budget", "limited", "cheap", "бюджет")):
            constraints.append("Ограниченный бюджет")

        risks = []
        if weeks and int(weeks.group(1)) <= 2:
            risks.append(
                {
                    "risk": "Сжатые сроки могут не позволить выполнить весь объём",
                    "severity": "high",
                    "reason": "Заявлен короткий дедлайн при широком объёме работ",
                }
            )
        if any(w in lowered for w in ("budget", "limited", "бюджет")):
            risks.append(
                {
                    "risk": "Ограниченный бюджет против объёма задач",
                    "severity": "medium",
                    "reason": "Клиент упомянул ограниченный бюджет",
                }
            )
        if not risks:
            risks.append(
                {
                    "risk": "Недостаточно деталей в брифе",
                    "severity": "low",
                    "reason": "Бриф краткий, требуется уточнение",
                }
            )

        return {
            "summary": (
                f"Клиент просит: {first_sentence}" if first_sentence
                else "Краткий бриф без явных деталей"
            ),
            "goals": goals,
            "deliverables": deliverables,
            "constraints": constraints or ["Явных ограничений не указано"],
            "risks": risks,
            "clarifying_questions": [
                "Какой у проекта итоговый бюджет?",
                "Есть ли жёсткая дата запуска?",
                "Есть ли готовый брендбук / гайдлайны?",
            ],
            "recommended_next_action": (
                "Согласовать объём работ и приоритеты, затем подготовить смету и план."
            ),
        }
