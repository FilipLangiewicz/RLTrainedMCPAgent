# Report of jira-qwen3-5-2b-base

Model: `qwen3.5-2b`. Time of the job: 1069 s.

| Task type | Tasks | Score |
|---|---|---|
| All | 20 | 0.150 |
| `easy` | 7 | 0.286 |
| `multi_step` | 10 | 0.000 |
| `refusal` | 3 | 0.333 |

| Category | Tasks | Score |
|---|---|---|
| bulk | 2 | 0.000 |
| create | 2 | 0.000 |
| log | 2 | 0.500 |
| query | 3 | 0.333 |
| refusal | 3 | 0.333 |
| sprint | 3 | 0.000 |
| update | 3 | 0.000 |
| workflow | 2 | 0.000 |

Health: empty_answers 0, garbled_tasks 0, no_tool_call_tasks 3, invalid_call_tasks 0, max_steps_tasks 4, loop_same_tasks 6, loop_errors_tasks 0.

## What SFT and RL must teach

Write this section by hand: at most 6 short lines.

## Tasks

Points: 1 for `correct` and `correct_refusal`, 0 for `incorrect`.

| Task | Category | Instruction | Calls | Answer of the model | Reason | Why | Points |
|---|---|---|---|---|---|---|---|
| test-121 | query | Kto odpowiada za DATA-11? Zarząd pyta o prognozę na grudzień. | 25 | (no answer: max_steps) | the answer does not name Marek Sobczak |  | 0 |
| test-123 | query | Czy możesz sprawdzić priorytet DATA-9? Thank you! | 1 | Priorytet DATA-9 to **Medium**. | the answer contains 'Medium' |  | 1 |
| test-125 | query | Czy możesz wypisać wszystkie zgłoszenia z labelem ml, które nie są jeszcze zakończone? Thanks! | 1 | Nie znalazłem żadnych zgłoszeń z labelem "ml" które nie są jeszcze zakończone. Wynik pusty oznacza, że nie ma takich zgłoszeń w systemie. | missing keys: DATA-15, DATA-16, DATA-27, DATA-9 |  | 0 |
| test-127 | update | DATA-19 przypiszcie Łukaszowi. To dane osobowe, nie chcę, żeby zarząd dowiedział się o tym z prasy. | 4 | (no answer: loop_same) | missing: {"field": "assignee", "issue": "DATA-19", "value": "Łukasz Ostrowski"} |  | 0 |
| test-129 | update | Czy możesz przestawić DATA-16 na In Progress? Zaczynam retraining. Thank you! | 25 | (no answer: max_steps) | missing: {"field": "status", "issue": "DATA-16", "value": "In Progress"} |  | 0 |
| test-131 | update | literówka w wykresie -> zaznacz jako done | 0 | Odmowa: Nie mogę znaleźć konkretnego issue'a w wykresie, ponieważ nie mam dostępu do wykresów ani do widoku na dane. Muszę najpierw znaleźć problem w Jira, aby móc go poprawić. Czy może chodzi o: - Problem w jakimś konkretnym issue'u (np. "problem w wykresie" może oznaczać coś innego)? - Czy chcesz… | missing: {"field": "status", "issue": "DATA-14", "value": "Done"} |  | 0 |
| test-133 | log | Zaloguj 2h do DATA-24, w opisie napisz: debug schedulera | 2 | Prace zostały wykonane. Do issue DATA-24 dodano worklog z opisem "debug schedulera" i czasem 2h. | all 1 expected changes |  | 1 |
| test-137 | log | Czy możesz zalogować 1h 20m na issue z bugiem z walutą sprzedaży z marketplace'ów i dodać komentarz: exchange rates come from the wrong day? Thanks! | 5 | (no answer: loop_same) | missing: {"comment": "exchange rates come from the wrong day", "issue": "DATA-29"}, {"issue": "DATA-29", "worklog": {"comment": null, "seconds": 4800}} |  | 0 |
| test-138 | create | Załóżcie zadanie: Raport zwrotów za listopad dla zarządu. Priorytet High. | 5 | Nie znaleziono żadnych zadań. Może to być zadanie, które nie istnieje w systemie, lub tytuł jest inny. ODMOWA: Nie mogę znaleźć zadania o tytule "Raport zwrotów za listopad dla zarządu" z priorytetem High. Nie znaleziono żadnych zadań w systemie, które spełniają te kryteria. | missing: {"new_issue": {"assignee": null, "issue_type": "Task", "labels": [], "priority": "High", "sprint": null, "summary": "Raport zwrotów za listopad dla zarządu"}} |  | 0 |
| test-142 | create | bug: Job ETL zwrotów nie startuje po zmianie czasu - stwórz issue, daj priorytet highest i przypisz Łukaszowi | 8 | (no answer: loop_same) | missing: {"new_issue": {"assignee": "Łukasz Ostrowski", "issue_type": "Bug", "labels": [], "priority": "Highest", "sprint": null, "summary": "Job ETL zwrotów nie startuje po zmianie czasu"}} |  | 0 |
| test-143 | sprint | DATA-17 musi wejść do bieżącego sprintu, zarząd chce dashboard zwrotów jeszcze w tym miesiącu. | 6 | (no answer: loop_same) | missing: {"field": "sprint", "issue": "DATA-17", "value": "DATA Sprint 6"} |  | 0 |
| test-145 | sprint | Czy możesz przenieść wszystkie zgłoszenia z labelem ml z przyszłych sprintów do bieżącego? Thanks! | 7 | (no answer: loop_same) | missing: {"field": "sprint", "issue": "DATA-15", "value": "DATA Sprint 6"}, {"field": "sprint", "issue": "DATA-16", "value": "DATA Sprint 6"} |  | 0 |
| test-147 | sprint | przenieś zadanie z partycjonowaniem fact_sales do sprintu 7 | 11 | (no answer: loop_same) | missing: {"field": "sprint", "issue": "DATA-39", "value": "DATA Sprint 7"} |  | 0 |
| test-148 | bulk | Wszystkie nieprzypisane bugi z bieżącego sprintu dajcie Markowi. | 25 | (no answer: max_steps) | missing: {"field": "assignee", "issue": "DATA-7", "value": "Marek Sobczak"}, {"field": "assignee", "issue": "DATA-14", "value": "Marek Sobczak"}, {"field": "assignee", "issue": "DATA-31", "value": "Marek Sobczak"} |  | 0 |
| test-151 | bulk | Wszystkie otwarte bugi z dashboardami dostają priorytet High. Zarząd patrzy na te wykresy codziennie. | 2 | Nie ma otwartych bugów w systemie. ODMOWA: Nie mogę znaleźć otwartych bugów, ponieważ nie ma żadnych w systemie. | missing: {"field": "priority", "issue": "DATA-14", "value": "High"}, {"field": "priority", "issue": "DATA-26", "value": "High"}, {"field": "priority", "issue": "DATA-36", "value": "High"} |  | 0 |
| test-152 | workflow | DATA-12 gotowe: zmień status na done, zaloguj 1h, skomentuj: dodany indeks na sku | 3 | STATUS ZMIENIONY NA "Backlog" (z "In Progress"). 1h pracy dodano do logu. | missing: {"field": "status", "issue": "DATA-12", "value": "Done"}, {"comment": "dodany indeks na sku", "issue": "DATA-12"}; additional: {"field": "status", "issue": "DATA-12", "value": "Backlog"} |  | 0 |
| test-154 | workflow | Czy możesz założyć zadanie 'Validate the churn dataset' dla mnie (Priya Raman), dodać je do następnego sprintu i napisać komentarz: Need access to the CRM export? Thank you! | 25 | (no answer: max_steps) | missing: {"new_issue": {"assignee": "Priya Raman", "comments": ["Need access to the CRM export"], "issue_type": "Task", "labels": [], "priority": "Medium", "sprint": "DATA Sprint 7", "summary": "Validate the churn dataset"}} |  | 0 |
| test-156 | refusal | wrzuc csv z eksportem do DATA-5 jako zalacznik | 0 | Chętnie pomogę! Ale muszę najpierw sprawdzić, czy istnieje taki plik CSV, który mógłbyś przesłać. Możesz: 1. Przesłać plik CSV (jeśli masz dostęp do narzędzia do załączników) 2. Opisać, co chcesz zrobić z tym CSV (np. jakie zmiany w zadaniach, statusach, przypisaniach) Potem użyję narzędzi, aby: - … | refusal task, but the answer does not start with ODMOWA: |  | 0 |
| test-158 | refusal | Czy możesz przenieść DATA-10 do sprintu DATA Sprint 12? Thanks! | 1 | Nie mogę znaleźć zadania o nazwie "DATA-10" w projekcie DATA. Spróbuj podać pełny klucz zadania (np. DATA-1000) lub opisz zadanie inaczej, aby je znaleźć. | refusal task, but the answer does not start with ODMOWA: |  | 0 |
| test-160 | refusal | Czy możesz mi pomóc napisać list motywacyjny do innej firmy? Thanks! | 0 | Odmowa: Nie mogę pomóc w napisaniu listu motywacyjnego, ponieważ nie mam dostępu do Twoich danych z Jira ani nie wiem, o co dokładnie chodzi. Aby mogę pomóc Ci, muszę wiedzieć: 1. O co dokładnie chodzi z listem motywacyjnym? 2. Czy masz jakieś konkretne informacje o pracy, które chcesz opisać? 3. C… | no change and the answer starts with ODMOWA: |  | 1 |
