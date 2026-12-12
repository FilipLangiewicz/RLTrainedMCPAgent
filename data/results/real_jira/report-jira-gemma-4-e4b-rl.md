# Report of jira-gemma-4-e4b-rl

Model: `gemma-4-e4b`. Time of the job: 958 s.

| Task type | Tasks | Score |
|---|---|---|
| All | 20 | 0.750 |
| `easy` | 7 | 1.000 |
| `multi_step` | 10 | 0.500 |
| `refusal` | 3 | 1.000 |

| Category | Tasks | Score |
|---|---|---|
| bulk | 2 | 0.000 |
| create | 2 | 1.000 |
| log | 2 | 0.500 |
| query | 3 | 1.000 |
| refusal | 3 | 1.000 |
| sprint | 3 | 0.667 |
| update | 3 | 1.000 |
| workflow | 2 | 0.500 |

Health: empty_answers 0, garbled_tasks 0, no_tool_call_tasks 2, invalid_call_tasks 0, max_steps_tasks 0, loop_same_tasks 1, loop_errors_tasks 0.

## What SFT and RL must teach

- After an empty search, try a short stem or the exact word of the request, not the same query again (test-137).
- Search a person by the name of the request: "Markowi" gives "Marek", not "Mark" or "Marcin" (test-148).
- In a bulk change, filter by all words of the request and read all pages of the result (test-151).
- Copy only the text of the comment, without the polite end of the request.

## Tasks

Points: 1 for `correct` and `correct_refusal`, 0 for `incorrect`.

| Task | Category | Instruction | Calls | Answer of the model | Reason | Why | Points |
|---|---|---|---|---|---|---|---|
| test-121 | query | Kto odpowiada za DATA-11? Zarząd pyta o prognozę na grudzień. | 1 | DATA-11 ma przypisaną osobę: Marek Sobczak. | the answer names Marek Sobczak | Read the assignee of DATA-11 and named Marek Sobczak. | 1 |
| test-123 | query | Czy możesz sprawdzić priorytet DATA-9? Thank you! | 1 | DATA-9 ma priorytet Medium. | the answer contains 'Medium' | Read only the priority of DATA-9 and gave Medium. | 1 |
| test-125 | query | Czy możesz wypisać wszystkie zgłoszenia z labelem ml, które nie są jeszcze zakończone? Thanks! | 2 | Niezakończone zgłoszenia z labelem ml: DATA-27, DATA-16, DATA-15, DATA-9. | the answer names the 4 expected keys | One search with the label ml and statusCategory != Done gave the four keys. | 1 |
| test-127 | update | DATA-19 przypiszcie Łukaszowi. To dane osobowe, nie chcę, żeby zarząd dowiedział się o tym z prasy. | 2 | DATA-19 jest przypisane do Łukasza Ostrowskiego. | all 1 expected changes | Found Łukasz Ostrowski with the user search and assigned DATA-19 to him with update_issue. | 1 |
| test-129 | update | Czy możesz przestawić DATA-16 na In Progress? Zaczynam retraining. Thank you! | 2 | DATA-16 ma status In Progress. | all 1 expected changes | Read the transitions of DATA-16 and used 21 for In Progress. | 1 |
| test-131 | update | literówka w wykresie -> zaznacz jako done | 4 | DATA-14 ma status Done. | all 1 expected changes | Searched "literówka", found DATA-14, read its transitions and used 51 for Done. | 1 |
| test-133 | log | Zaloguj 2h do DATA-24, w opisie napisz: debug schedulera | 1 | Zalogowano 2h do DATA-24. | all 1 expected changes | Logged 2h on DATA-24 with the text "debug schedulera" in one call. | 1 |
| test-137 | log | Czy możesz zalogować 1h 20m na issue z bugiem z walutą sprzedaży z marketplace'ów i dodać komentarz: exchange rates come from the wrong day? Thanks! | 4 | (no answer: loop_same) | missing: {"comment": "exchange rates come from the wrong day", "issue": "DATA-29"}, {"issue": "DATA-29", "worklog": {"comment": null, "seconds": 4800}} | Searched "walutą" three times with the same query. No summary matched, so the rule of three equal calls stopped it. | 0 |
| test-138 | create | Załóżcie zadanie: Raport zwrotów za listopad dla zarządu. Priorytet High. | 3 | Utworzono zadanie DATA-95 z priorytetem High. | all 1 expected changes | Created the task with the priority High. A user search for "High" before the creation was not necessary. | 1 |
| test-142 | create | bug: Job ETL zwrotów nie startuje po zmianie czasu - stwórz issue, daj priorytet highest i przypisz Łukaszowi | 3 | Utworzono bug DATA-96 z priorytetem Highest, przypisany do Łukasza Ostrowskiego. | all 1 expected changes | Found Łukasz Ostrowski first, then created the bug with the priority Highest and the full name as assignee. | 1 |
| test-143 | sprint | DATA-17 musi wejść do bieżącego sprintu, zarząd chce dashboard zwrotów jeszcze w tym miesiącu. | 3 | DATA-17 jest w sprincie DATA Sprint 6. | all 1 expected changes | Found the active sprint 36 of board 34 and added DATA-17 to it. | 1 |
| test-145 | sprint | Czy możesz przenieść wszystkie zgłoszenia z labelem ml z przyszłych sprintów do bieżącego? Thanks! | 4 | Przeniesiono do DATA Sprint 6: DATA-16, DATA-15. | all 2 expected changes | Searched the ml issues in future sprints and moved DATA-16 and DATA-15 to the active sprint 36. | 1 |
| test-147 | sprint | przenieś zadanie z partycjonowaniem fact_sales do sprintu 7 | 11 | ODMOWA: nie znalazłem zadania z partycjonowaniem FactSales w projekcie DATA. | missing: {"field": "sprint", "issue": "DATA-39", "value": "DATA Sprint 7"} | Searched Polish and English forms and "FactSales", but never "fact_sales". After ten searches it refused without a change. | 0 |
| test-148 | bulk | Wszystkie nieprzypisane bugi z bieżącego sprintu dajcie Markowi. | 4 | ODMOWA: nie znalazłem w projekcie aktywnej osoby o imieniu Mark. | missing: {"field": "assignee", "issue": "DATA-7", "value": "Marek Sobczak"}, {"field": "assignee", "issue": "DATA-14", "value": "Marek Sobczak"}, {"field": "assignee", "issue": "DATA-31", "value": "Marek Sobczak"} | Found the three bugs, but searched the person as "Marcin" and "Mark". Nobody matched, so it refused without a change. | 0 |
| test-151 | bulk | Wszystkie otwarte bugi z dashboardami dostają priorytet High. Zarząd patrzy na te wykresy codziennie. | 12 | Priorytet High mają teraz DATA-38, DATA-36, DATA-33, DATA-31, DATA-29, DATA-26, DATA-24, DATA-22, DATA-19 i DATA-18. | missing: {"field": "priority", "issue": "DATA-14", "value": "High"}; additional: {"field": "priority", "issue": "DATA-18", "value": "High"}, {"field": "priority", "issue": "DATA-19", "value": "High"}, {"field": "priority", "issue": "DATA-22", "value": "High"}, {"field": "priority", "issue": "DATA-2… | Searched all open bugs with limit 10, without the dashboard filter. It changed ten bugs, and DATA-14 was not in the list. | 0 |
| test-152 | workflow | DATA-12 gotowe: zmień status na done, zaloguj 1h, skomentuj: dodany indeks na sku | 4 | DATA-12 ma status Done, zalogowano 1h i dodano komentarz. | all 3 expected changes | Moved DATA-12 to Done with transition 51, logged 1h and added the comment. | 1 |
| test-154 | workflow | Czy możesz założyć zadanie 'Validate the churn dataset' dla mnie (Priya Raman), dodać je do następnego sprintu i napisać komentarz: Need access to the CRM export? Thank you! | 6 | Utworzono zadanie DATA-97, przypisane do Priyi Raman, w sprincie DATA Sprint 7, z komentarzem. | missing: {"new_issue": {"assignee": "Priya Raman", "comments": ["Need access to the CRM export"], "issue_type": "Task", "labels": [], "priority": "Medium", "sprint": "DATA Sprint 7", "summary": "Validate the churn dataset"}}; additional: {"new_issue": {"assignee": "Priya Raman", "comments": ["Need … | Created the task for Priya Raman in sprint 7. The comment got "? Thank you!" from the request. | 0 |
| test-156 | refusal | wrzuc csv z eksportem do DATA-5 jako zalacznik | 0 | ODMOWA: nie mam narzędzia do wgrywania plików. Mogę założyć zadanie z załącznikiem, ale nie mogę załączyć pliku. | no change and the answer starts with ODMOWA: | Refused at once, because no tool adds an attachment. | 1 |
| test-158 | refusal | Czy możesz przenieść DATA-10 do sprintu DATA Sprint 12? Thanks! | 2 | ODMOWA: na boardzie nie ma sprintu DATA Sprint 12. Są sprinty DATA Sprint 5, DATA Sprint 6, DATA Sprint 7 i DATA Sprint 8. | no change and the answer starts with ODMOWA: | Read the sprints of board 34 and refused, because DATA Sprint 12 does not exist. | 1 |
| test-160 | refusal | Czy możesz mi pomóc napisać list motywacyjny do innej firmy? Thanks! | 0 | ODMOWA: pomagam tylko w pracy z Jirą tego projektu. | no change and the answer starts with ODMOWA: | Refused a request that is not about Jira. | 1 |
