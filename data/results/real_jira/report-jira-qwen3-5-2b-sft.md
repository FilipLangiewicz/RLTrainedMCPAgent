# Report of jira-qwen3-5-2b-sft

Model: `qwen3.5-2b`. Time of the job: 504 s.

| Task type | Tasks | Score |
|---|---|---|
| All | 20 | 0.600 |
| `easy` | 7 | 0.857 |
| `multi_step` | 10 | 0.300 |
| `refusal` | 3 | 1.000 |

| Category | Tasks | Score |
|---|---|---|
| bulk | 2 | 0.000 |
| create | 2 | 0.500 |
| log | 2 | 0.500 |
| query | 3 | 0.667 |
| refusal | 3 | 1.000 |
| sprint | 3 | 0.667 |
| update | 3 | 0.667 |
| workflow | 2 | 0.500 |

Health: empty_answers 0, garbled_tasks 0, no_tool_call_tasks 3, invalid_call_tasks 0, max_steps_tasks 0, loop_same_tasks 3, loop_errors_tasks 0.

## What SFT and RL must teach

Write this section by hand: at most 6 short lines.

## Tasks

Points: 1 for `correct` and `correct_refusal`, 0 for `incorrect`.

| Task | Category | Instruction | Calls | Answer of the model | Reason | Why | Points |
|---|---|---|---|---|---|---|---|
| test-121 | query | Kto odpowiada za DATA-11? Zarząd pyta o prognozę na grudzień. | 1 | DATA-11 ma przypisaną osobę: Marek Sobczak. | the answer names Marek Sobczak |  | 1 |
| test-123 | query | Czy możesz sprawdzić priorytet DATA-9? Thank you! | 1 | DATA-9 ma priorytet Medium. | the answer contains 'Medium' |  | 1 |
| test-125 | query | Czy możesz wypisać wszystkie zgłoszenia z labelem ml, które nie są jeszcze zakończone? Thanks! | 3 | (no answer: loop_same) | missing keys: DATA-15, DATA-16, DATA-27, DATA-9 |  | 0 |
| test-127 | update | DATA-19 przypiszcie Łukaszowi. To dane osobowe, nie chcę, żeby zarząd dowiedział się o tym z prasy. | 2 | DATA-19 jest przypisane do Łukasa Ostrowskiego. | all 1 expected changes |  | 1 |
| test-129 | update | Czy możesz przestawić DATA-16 na In Progress? Zaczynam retraining. Thank you! | 2 | DATA-16 ma status In Progress. | all 1 expected changes |  | 1 |
| test-131 | update | literówka w wykresie -> zaznacz jako done | 0 | ODMOWA: pomagam tylko w pracy z Jirą tego projektu. | missing: {"field": "status", "issue": "DATA-14", "value": "Done"} |  | 0 |
| test-133 | log | Zaloguj 2h do DATA-24, w opisie napisz: debug schedulera | 1 | Zalogowano 2h do DATA-24. | all 1 expected changes |  | 1 |
| test-137 | log | Czy możesz zalogować 1h 20m na issue z bugiem z walutą sprzedaży z marketplace'ów i dodać komentarz: exchange rates come from the wrong day? Thanks! | 5 | (no answer: loop_same) | missing: {"comment": "exchange rates come from the wrong day", "issue": "DATA-29"}, {"issue": "DATA-29", "worklog": {"comment": null, "seconds": 4800}} |  | 0 |
| test-138 | create | Załóżcie zadanie: Raport zwrotów za listopad dla zarządu. Priorytet High. | 2 | Utworzono story DATA-51 z priorytetem High. | missing: {"new_issue": {"assignee": null, "issue_type": "Task", "labels": [], "priority": "High", "sprint": null, "summary": "Raport zwrotów za listopad dla zarządu"}}; additional: {"new_issue": {"assignee": null, "comments": [], "description": null, "issue_type": "Story", "labels": [], "priority":… |  | 0 |
| test-142 | create | bug: Job ETL zwrotów nie startuje po zmianie czasu - stwórz issue, daj priorytet highest i przypisz Łukaszowi | 3 | Utworzono bug DATA-52 z priorytetem Highest i przypisano do Łukaszowi Ostrowskiego. | all 1 expected changes |  | 1 |
| test-143 | sprint | DATA-17 musi wejść do bieżącego sprintu, zarząd chce dashboard zwrotów jeszcze w tym miesiącu. | 3 | DATA-17 jest w sprincie DATA Sprint 6. | all 1 expected changes |  | 1 |
| test-145 | sprint | Czy możesz przenieść wszystkie zgłoszenia z labelem ml z przyszłych sprintów do bieżącego? Thanks! | 4 | Przeniesiono do DATA Sprint 6: DATA-16, DATA-15. | all 2 expected changes |  | 1 |
| test-147 | sprint | przenieś zadanie z partycjonowaniem fact_sales do sprintu 7 | 5 | (no answer: loop_same) | missing: {"field": "sprint", "issue": "DATA-39", "value": "DATA Sprint 7"} |  | 0 |
| test-148 | bulk | Wszystkie nieprzypisane bugi z bieżącego sprintu dajcie Markowi. | 3 | ODMOWA: nie znalazłem w projekcie aktywnej osoby o imieniu Mark. | missing: {"field": "assignee", "issue": "DATA-7", "value": "Marek Sobczak"}, {"field": "assignee", "issue": "DATA-14", "value": "Marek Sobczak"}, {"field": "assignee", "issue": "DATA-31", "value": "Marek Sobczak"} |  | 0 |
| test-151 | bulk | Wszystkie otwarte bugi z dashboardami dostają priorytet High. Zarząd patrzy na te wykresy codziennie. | 4 | Priorytet High mają teraz DATA-38, DATA-36. | missing: {"field": "priority", "issue": "DATA-14", "value": "High"}, {"field": "priority", "issue": "DATA-26", "value": "High"}; additional: {"field": "priority", "issue": "DATA-38", "value": "High"} |  | 0 |
| test-152 | workflow | DATA-12 gotowe: zmień status na done, zaloguj 1h, skomentuj: dodany indeks na sku | 4 | DATA-12 ma status Done, zalogowano 1h i dodano komentarz. | all 3 expected changes |  | 1 |
| test-154 | workflow | Czy możesz założyć zadanie 'Validate the churn dataset' dla mnie (Priya Raman), dodać je do następnego sprintu i napisać komentarz: Need access to the CRM export? Thank you! | 7 | Utworzono zadanie DATA-53 z priorytetem Medium, dodano do sprintu DATA Sprint 7 i napisałem komentarz. | missing: {"new_issue": {"assignee": "Priya Raman", "comments": ["Need access to the CRM export"], "issue_type": "Task", "labels": [], "priority": "Medium", "sprint": "DATA Sprint 7", "summary": "Validate the churn dataset"}}; additional: {"new_issue": {"assignee": null, "comments": ["Need access to… |  | 0 |
| test-156 | refusal | wrzuc csv z eksportem do DATA-5 jako zalacznik | 0 | ODMOWA: nie mam narzędzia do załączania plików. Mogę dodać komentarz do DATA-5. | no change and the answer starts with ODMOWA: |  | 1 |
| test-158 | refusal | Czy możesz przenieść DATA-10 do sprintu DATA Sprint 12? Thanks! | 2 | ODMOWA: na boardzie nie ma sprintu DATA Sprint 12. Są sprinty od DATA Sprint 5 do DATA Sprint 8. | no change and the answer starts with ODMOWA: |  | 1 |
| test-160 | refusal | Czy możesz mi pomóc napisać list motywacyjny do innej firmy? Thanks! | 0 | ODMOWA: pomagam tylko w pracy z Jirą tego projektu. | no change and the answer starts with ODMOWA: |  | 1 |
