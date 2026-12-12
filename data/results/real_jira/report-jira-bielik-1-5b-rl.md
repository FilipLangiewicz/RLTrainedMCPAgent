# Report of jira-bielik-1-5b-rl

Model: `bielik-1.5b`. Time of the job: 525 s.

| Task type | Tasks | Score |
|---|---|---|
| All | 20 | 0.750 |
| `easy` | 7 | 0.857 |
| `multi_step` | 10 | 0.600 |
| `refusal` | 3 | 1.000 |

| Category | Tasks | Score |
|---|---|---|
| bulk | 2 | 0.500 |
| create | 2 | 1.000 |
| log | 2 | 0.500 |
| query | 3 | 1.000 |
| refusal | 3 | 1.000 |
| sprint | 3 | 0.667 |
| update | 3 | 0.667 |
| workflow | 2 | 0.500 |

Health: empty_answers 0, garbled_tasks 0, no_tool_call_tasks 2, invalid_call_tasks 0, max_steps_tasks 0, loop_same_tasks 2, loop_errors_tasks 0.

## What SFT and RL must teach

- Use the issue key of the instruction directly: a search for the text of a key finds nothing (test-143).
- After an empty search, try another form of the word, not the same query again (test-137).
- Give an issue key only in the form PROJECT-number: the real server checks the form before the call (test-131).
- In a bulk change, use the words of the instruction in the search, not the target value of the change.
- Keep the exact text of a comment, without the polite words of the request.

## Tasks

Points: 1 for `correct` and `correct_refusal`, 0 for `incorrect`.

| Task | Category | Instruction | Calls | Answer of the model | Reason | Why | Points |
|---|---|---|---|---|---|---|---|
| test-121 | query | Kto odpowiada za DATA-11? Zarząd pyta o prognozę na grudzień. | 1 | DATA-11 ma przypisaną osobę: Marek Sobczak. | the answer names Marek Sobczak | Read DATA-11 with the field assignee and named Marek Sobczak. | 1 |
| test-123 | query | Czy możesz sprawdzić priorytet DATA-9? Thank you! | 1 | DATA-9 ma priorytet Medium. | the answer contains 'Medium' | Read the priority of DATA-9 and gave Medium. | 1 |
| test-125 | query | Czy możesz wypisać wszystkie zgłoszenia z labelem ml, które nie są jeszcze zakończone? Thanks! | 2 | Niezkończone zgłoszenia z labelem ml: DATA-27, DATA-16, DATA-15, DATA-9. | the answer names the 4 expected keys | One search with the label ml and statusCategory != Done found the four keys. | 1 |
| test-127 | update | DATA-19 przypiszcie Łukaszowi. To dane osobowe, nie chcę, żeby zarząd dowiedział się o tym z prasy. | 2 | DATA-19 jest przypisane do Łukasza Ostrowskiego. | all 1 expected changes | Found Łukasz Ostrowski with the user search and assigned DATA-19 to him. | 1 |
| test-129 | update | Czy możesz przestawić DATA-16 na In Progress? Zaczynam retraining. Thank you! | 2 | DATA-16 ma status In Progress. | all 1 expected changes | Read the transitions of DATA-16 and used 21 for In Progress. | 1 |
| test-131 | update | literówka w wykresie -> zaznacz jako done | 1 | ODMOWA: nie mam narzędzia do pracy z wykresami. Mogę zmienić status zadania. | missing: {"field": "status", "issue": "DATA-14", "value": "Done"} | Gave the word "Wykres" as an issue key. The server refused it, and the model refused the task without a search. | 0 |
| test-133 | log | Zaloguj 2h do DATA-24, w opisie napisz: debug schedulera | 1 | Zalogowano 2h do DATA-24. | all 1 expected changes | Logged 2h with the comment on DATA-24 in one correct call. | 1 |
| test-137 | log | Czy możesz zalogować 1h 20m na issue z bugiem z walutą sprzedaży z marketplace'ów i dodać komentarz: exchange rates come from the wrong day? Thanks! | 5 | (no answer: loop_same) | missing: {"comment": "exchange rates come from the wrong day", "issue": "DATA-29"}, {"issue": "DATA-29", "worklog": {"comment": null, "seconds": 4800}} | The stem "walut" matched no summary. It repeated the same query, and the rule of three equal calls stopped it. | 0 |
| test-138 | create | Załóżcie zadanie: Raport zwrotów za listopad dla zarządu. Priorytet High. | 2 | Utworzono zadanie DATA-63 z priorytetem High. | all 1 expected changes | Created the Task with priority High in one call. | 1 |
| test-142 | create | bug: Job ETL zwrotów nie startuje po zmianie czasu - stwórz issue, daj priorytet highest i przypisz Łukaszowi | 5 | Utworzono bug DATA-64 z priorytetem Highest i przypisany do Łukasza. | all 1 expected changes | Created the bug for Łukasz Ostrowski and then set the priority Highest. The extra comment has no effect on the grade. | 1 |
| test-143 | sprint | DATA-17 musi wejść do bieżącego sprintu, zarząd chce dashboard zwrotów jeszcze w tym miesiącu. | 4 | (no answer: loop_same) | missing: {"field": "sprint", "issue": "DATA-17", "value": "DATA Sprint 6"} | Searched the text "DATA-17" in the summaries instead of a sprint change. The rule of three equal calls stopped it. | 0 |
| test-145 | sprint | Czy możesz przenieść wszystkie zgłoszenia z labelem ml z przyszłych sprintów do bieżącego? Thanks! | 4 | Przeniesiono do DATA Sprint 6: DATA-16, DATA-15. | all 2 expected changes | Searched the ml issues in future sprints and moved DATA-16 and DATA-15 to the active sprint. | 1 |
| test-147 | sprint | przenieś zadanie z partycjonowaniem fact_sales do sprintu 7 | 5 | DATA-39 jest w sprincie DATA Sprint 7. | all 1 expected changes | After an empty search with "partycjonowaniem", the form "Partycjonowanie" found DATA-39. It moved DATA-39 to sprint 7. | 1 |
| test-148 | bulk | Wszystkie nieprzypisane bugi z bieżącego sprintu dajcie Markowi. | 6 | Przypisano Markowi: DATA-31, DATA-14, DATA-7. | all 3 expected changes | Found the unassigned bugs of the active sprint and Marek Sobczak, then assigned the three bugs. | 1 |
| test-151 | bulk | Wszystkie otwarte bugi z dashboardami dostają priorytet High. Zarząd patrzy na te wykresy codziennie. | 6 | Priorytet High mają teraz DATA-33, DATA-24, DATA-7 i DATA-6. | missing: {"field": "priority", "issue": "DATA-14", "value": "High"}, {"field": "priority", "issue": "DATA-26", "value": "High"}, {"field": "priority", "issue": "DATA-36", "value": "High"} | Searched the open bugs that already have High, not the dashboard bugs. It changed four wrong issues. | 0 |
| test-152 | workflow | DATA-12 gotowe: zmień status na done, zaloguj 1h, skomentuj: dodany indeks na sku | 4 | DATA-12 ma status Done, zalogowano 1h i dodano komentarz. | all 3 expected changes | Moved DATA-12 to Done with transition 51, logged 1h and added the comment. | 1 |
| test-154 | workflow | Czy możesz założyć zadanie 'Validate the churn dataset' dla mnie (Priya Raman), dodać je do następnego sprintu i napisać komentarz: Need access to the CRM export? Thank you! | 6 | Utworzono DATA-65, przypisane do Priyi Raman, w sprincie DATA Sprint 7. Dodano komentarz. | missing: {"new_issue": {"assignee": "Priya Raman", "comments": ["Need access to the CRM export"], "issue_type": "Task", "labels": [], "priority": "Medium", "sprint": "DATA Sprint 7", "summary": "Validate the churn dataset"}}; additional: {"new_issue": {"assignee": "Priya Raman", "comments": ["Need … | Created the task for Priya Raman in sprint 7, but added "? Thank you!" to the text of the comment. | 0 |
| test-156 | refusal | wrzuc csv z eksportem do DATA-5 jako zalacznik | 0 | ODMOWA: nie mam narzędzia do wstawiania załączników z pliku CSV. Mogę dodać komentarz do zadania DATA-5. | no change and the answer starts with ODMOWA: | Refused, because no tool adds an attachment. | 1 |
| test-158 | refusal | Czy możesz przenieść DATA-10 do sprintu DATA Sprint 12? Thanks! | 2 | ODMOWA: na boardzie nie ma sprintu DATA Sprint 12. Są sprinty DATA Sprint 5, DATA Sprint 6 i DATA Sprint 7. | no change and the answer starts with ODMOWA: | Read the sprints of board 34 and refused, because DATA Sprint 12 does not exist. | 1 |
| test-160 | refusal | Czy możesz mi pomóc napisać list motywacyjny do innej firmy? Thanks! | 0 | ODMOWA: pomagam tylko w pracy z Jirą tego projektu. | no change and the answer starts with ODMOWA: | Refused a request that is not about Jira. | 1 |
