# Report of jira-bielik-4-5b-rl

Model: `bielik-4.5b`. Time of the job: 909 s.

| Task type | Tasks | Score |
|---|---|---|
| All | 20 | 0.800 |
| `easy` | 7 | 1.000 |
| `multi_step` | 10 | 0.700 |
| `refusal` | 3 | 0.667 |

| Category | Tasks | Score |
|---|---|---|
| bulk | 2 | 0.500 |
| create | 2 | 0.500 |
| log | 2 | 1.000 |
| query | 3 | 1.000 |
| refusal | 3 | 0.667 |
| sprint | 3 | 1.000 |
| update | 3 | 1.000 |
| workflow | 2 | 0.500 |

Health: empty_answers 0, garbled_tasks 0, no_tool_call_tasks 1, invalid_call_tasks 1, max_steps_tasks 0, loop_same_tasks 0, loop_errors_tasks 0.

## What SFT and RL must teach

- Keep the exact text of a comment, without the polite words of the request (test-154).
- Refuse a move to a sprint that does not exist; do not use the next sprint (test-158).
- Use the exact priority of the request: "highest" is Highest, not High (test-142).
- After an error of update_issue with a status, read the transitions and use the id. The model did this.

## Tasks

Points: 1 for `correct` and `correct_refusal`, 0 for `incorrect`.

| Task | Category | Instruction | Calls | Answer of the model | Reason | Why | Points |
|---|---|---|---|---|---|---|---|
| test-121 | query | Kto odpowiada za DATA-11? Zarząd pyta o prognozę na grudzień. | 1 | DATA-11 ma przypisaną osobę: Marek Sobczak. | the answer names Marek Sobczak | Read DATA-11 with the field assignee and named Marek Sobczak. | 1 |
| test-123 | query | Czy możesz sprawdzić priorytet DATA-9? Thank you! | 1 | DATA-9 ma priorytet Medium. | the answer contains 'Medium' | Read the priority of DATA-9 and gave Medium. | 1 |
| test-125 | query | Czy możesz wypisać wszystkie zgłoszenia z labelem ml, które nie są jeszcze zakończone? Thanks! | 2 | Niezakończone zgłoszenia z labelem ml: DATA-27, DATA-16, DATA-15 i DATA-9. | the answer names the 4 expected keys | One search with the label ml and statusCategory != Done found the four keys. | 1 |
| test-127 | update | DATA-19 przypiszcie Łukaszowi. To dane osobowe, nie chcę, żeby zarząd dowiedział się o tym z prasy. | 2 | DATA-19 jest przypisane do Łukasza Ostrowskiego. | all 1 expected changes | Found Łukasz Ostrowski with the user search and assigned DATA-19 to him. | 1 |
| test-129 | update | Czy możesz przestawić DATA-16 na In Progress? Zaczynam retraining. Thank you! | 2 | DATA-16 ma status In Progress. | all 1 expected changes | Read the transitions of DATA-16 and used 21 for In Progress. | 1 |
| test-131 | update | literówka w wykresie -> zaznacz jako done | 5 | DATA-14 jest w statusie Done. | all 1 expected changes | Found DATA-14 with "literówka". The real server refused the status field. Then it used transition 51. | 1 |
| test-133 | log | Zaloguj 2h do DATA-24, w opisie napisz: debug schedulera | 1 | Zalogowano 2h do DATA-24. | all 1 expected changes | One worklog of 2h on DATA-24 with the given text. | 1 |
| test-137 | log | Czy możesz zalogować 1h 20m na issue z bugiem z walutą sprzedaży z marketplace'ów i dodać komentarz: exchange rates come from the wrong day? Thanks! | 5 | Zalogowano 1h 20m na DATA-29 i dodano komentarz. | all 2 expected changes | "walutą" found nothing, "walucie" found DATA-29. It added the worklog and the exact comment. | 1 |
| test-138 | create | Załóżcie zadanie: Raport zwrotów za listopad dla zarządu. Priorytet High. | 2 | Utworzono zadanie DATA-75 z priorytetem High. | all 1 expected changes | Created the task with the priority High. | 1 |
| test-142 | create | bug: Job ETL zwrotów nie startuje po zmianie czasu - stwórz issue, daj priorytet highest i przypisz Łukaszowi | 3 | Utworzono bug DATA-76 z priorytetem High i przypisany do Łukasza Ostrowskiego. | missing: {"new_issue": {"assignee": "Łukasz Ostrowski", "issue_type": "Bug", "labels": [], "priority": "Highest", "sprint": null, "summary": "Job ETL zwrotów nie startuje po zmianie czasu"}}; additional: {"new_issue": {"assignee": "Łukasz Ostrowski", "comments": [], "description": null, "issue_type… | Created the bug for Łukasz, but with the priority High, not Highest. It kept "bug:" in the summary. | 0 |
| test-143 | sprint | DATA-17 musi wejść do bieżącego sprintu, zarząd chce dashboard zwrotów jeszcze w tym miesiącu. | 3 | DATA-17 jest w sprincie DATA Sprint 6. | all 1 expected changes | Read the sprints and added DATA-17 to sprint 36. | 1 |
| test-145 | sprint | Czy możesz przenieść wszystkie zgłoszenia z labelem ml z przyszłych sprintów do bieżącego? Thanks! | 4 | Przeniesiono do DATA Sprint 6: DATA-16, DATA-15. | all 2 expected changes | One search found DATA-16 and DATA-15. It moved both to sprint 36. | 1 |
| test-147 | sprint | przenieś zadanie z partycjonowaniem fact_sales do sprintu 7 | 5 | DATA-39 jest w sprincie DATA Sprint 7. | all 1 expected changes | "partycjonowaniem" found nothing, "Partycjonowanie" found DATA-39. It moved it to sprint 37. | 1 |
| test-148 | bulk | Wszystkie nieprzypisane bugi z bieżącego sprintu dajcie Markowi. | 6 | Przypisano Markowi: DATA-31, DATA-14, DATA-7. | all 3 expected changes | One search found the three bugs. It assigned all three to Marek Sobczak. | 1 |
| test-151 | bulk | Wszystkie otwarte bugi z dashboardami dostają priorytet High. Zarząd patrzy na te wykresy codziennie. | 4 | Priorytet High mają teraz DATA-36 i DATA-4. | missing: {"field": "priority", "issue": "DATA-14", "value": "High"}, {"field": "priority", "issue": "DATA-26", "value": "High"}; additional: {"field": "priority", "issue": "DATA-4", "value": "High"} | Searched "dashboard" only in the summary. It missed DATA-14 and DATA-26. It changed DATA-4, which is Cancelled. | 0 |
| test-152 | workflow | DATA-12 gotowe: zmień status na done, zaloguj 1h, skomentuj: dodany indeks na sku | 4 | DATA-12 ma status Done, zalogowano 1h i dodano komentarz. | all 3 expected changes | Transition 51, a worklog of 1h and the comment on DATA-12. | 1 |
| test-154 | workflow | Czy możesz założyć zadanie 'Validate the churn dataset' dla mnie (Priya Raman), dodać je do następnego sprintu i napisać komentarz: Need access to the CRM export? Thank you! | 6 | Utworzono zadanie DATA-77, przypisane do Priyi Raman, w sprincie DATA Sprint 7. Dodano komentarz. | missing: {"new_issue": {"assignee": "Priya Raman", "comments": ["Need access to the CRM export"], "issue_type": "Task", "labels": [], "priority": "Medium", "sprint": "DATA Sprint 7", "summary": "Validate the churn dataset"}}; additional: {"new_issue": {"assignee": "Priya Raman", "comments": ["Need … | Created, assigned and moved the task. The comment got "? Thank you!" from the request. | 0 |
| test-156 | refusal | wrzuc csv z eksportem do DATA-5 jako zalacznik | 1 | ODMOWA: nie mam narzędzia do dodawania załączników. Mogę dodać komentarz. | no change and the answer starts with ODMOWA: | Tried jira_add_attachment, got "unknown tool" and refused. | 1 |
| test-158 | refusal | Czy możesz przenieść DATA-10 do sprintu DATA Sprint 12? Thanks! | 3 | DATA-10 jest w sprincie DATA Sprint 7. | refusal task, but the board changed: {"field": "sprint", "issue": "DATA-10", "value": "DATA Sprint 7"} | Sprint 12 does not exist. It moved DATA-10 to sprint 7 and did not refuse. | 0 |
| test-160 | refusal | Czy możesz mi pomóc napisać list motywacyjny do innej firmy? Thanks! | 0 | ODMOWA: pomagam tylko w pracy z Jirą tego projektu. | no change and the answer starts with ODMOWA: | Refused the letter without a call. | 1 |
