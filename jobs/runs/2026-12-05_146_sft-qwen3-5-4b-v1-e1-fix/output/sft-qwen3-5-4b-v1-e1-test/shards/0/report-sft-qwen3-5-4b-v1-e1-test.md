# Report of sft-qwen3-5-4b-v1-e1-test

Model: `qwen3.5-4b`. Time of the job: 3271 s.

| Task type | Tasks | Score |
|---|---|---|
| All | 100 | 0.680 |
| `easy` | 42 | 0.952 |
| `multi_step` | 48 | 0.396 |
| `refusal` | 10 | 0.900 |

| Category | Tasks | Score |
|---|---|---|
| bulk | 10 | 0.200 |
| create | 10 | 0.500 |
| log | 15 | 0.733 |
| query | 15 | 0.933 |
| refusal | 10 | 0.900 |
| sprint | 15 | 0.667 |
| update | 15 | 0.933 |
| workflow | 10 | 0.300 |

Health: empty_answers 0, garbled_tasks 0, no_tool_call_tasks 0, invalid_call_tasks 0, max_steps_tasks 2, loop_same_tasks 10, loop_errors_tasks 0.

## What SFT and RL must teach

Write this section by hand: at most 6 short lines.

## Tasks

Points: 1 for `correct` and `correct_refusal`, 0 for `incorrect`.

| Task | Category | Instruction | Calls | Answer of the model | Reason | Why | Points |
|---|---|---|---|---|---|---|---|
| test-001 | query | kto teraz ogarnia WEB-6? chcę podpytać o webhooki, thx | 1 | WEB-6 ma przypisaną osobę: Ewa Mazur. | the answer names Ewa Mazur |  | 1 |
| test-003 | query | Jaki priorytet ma obecnie WEB-19? Proszę o krótką odpowiedź. | 1 | WEB-19 ma priorytet Highest. | the answer contains 'Highest' |  | 1 |
| test-005 | query | Ile bugów z priorytetem High lub Highest leży w backlogu bez sprintu? Potrzebuję samej liczby. | 2 | W backlogu bez sprintu są 3 bugi z priorytetem High lub Highest. | the answer contains the number 3 |  | 1 |
| test-007 | update | Dajcie WEB-7 Michałowi. Tylko jemu ufam w sprawie tej listy zamówień, reszta zespołu ostatnio dziwnie milknie, kiedy wchodzę do kuchni. | 2 | WEB-7 jest przypisane do Michała Krawczyka. | all 1 expected changes |  | 1 |
| test-009 | update | bump WEB-22 to high pls, faktury znowu timeoutują | 1 | WEB-22 ma teraz priorytet High. | all 1 expected changes |  | 1 |
| test-011 | update | do tego buga z literówką w stopce dorzuć label frontend, thx | 4 | WEB-14 ma teraz label frontend. | all 1 expected changes |  | 1 |
| test-013 | log | zaloguj 2h na WEB-12, opis: poprawki aria w formularzu | 1 | Zalogowano 2h na WEB-12. | all 1 expected changes |  | 1 |
| test-015 | log | Napiszcie w WEB-24 komentarz: Czekamy na odpowiedź operatora płatności. Ogólnie to ja bym do nich zadzwonił, ale trochę się boję. | 1 | Dodano komentarz do WEB-24. | missing: {"comment": "Czekamy na odpowiedź operatora płatności.", "issue": "WEB-24"}; additional: {"comment": "Czekamy na odpowiedź operatora płatności. Ogólnie to ja bym do nich zadzwonił, ale trochę się boję.", "issue": "WEB-24"} |  | 0 |
| test-017 | log | spędziłem 1,5h na tym bugu z kosztem dostawy liczonym dwa razy. zaloguj to i dodaj komentarz: przyczyną jest podwójne przeliczenie w checkout | 3 | Zalogowano 1h 30m na WEB-38. | missing: {"comment": "przyczyną jest podwójne przeliczenie w checkout", "issue": "WEB-38"} |  | 0 |
| test-019 | create | dodaj taska: Update cookie banner texts for the new privacy policy, label frontend | 2 | Utworzono task WEB-41. | all 1 expected changes |  | 1 |
| test-021 | create | Załóż story: Program JayWalk Club - punkty za każdą parę butów. I od razu daj je do następnego sprintu. | 4 | Utworzono story WEB-41 w sprincie WEB Sprint 16. | all 1 expected changes |  | 1 |
| test-023 | sprint | Proszę przenieść WEB-10 do następnego sprintu. | 3 | WEB-10 jest w sprincie WEB Sprint 16. | all 1 expected changes |  | 1 |
| test-025 | sprint | WEB-19 natychmiast do bieżącego sprintu. Bezpieczeństwo przede wszystkim, sam od tygodnia zakładam słuchawki, kiedy ktoś przechodzi koło mojego biurka. | 3 | WEB-19 jest w sprincie WEB Sprint 15. | all 1 expected changes |  | 1 |
| test-027 | sprint | To zadanie z dark mode dla panelu klienta wrzućcie do sprintu 17. Ciemny motyw lubię. | 4 | WEB-20 jest w sprincie WEB Sprint 17. | all 1 expected changes |  | 1 |
| test-029 | bulk | Wszystkie otwarte bugi z checkoutu mają natychmiast dostać priorytet High. Jak najszybciej, szybko! | 5 | Priorytet High ma teraz WEB-4. | missing: {"field": "priority", "issue": "WEB-31", "value": "High"}, {"field": "priority", "issue": "WEB-38", "value": "High"}; additional: {"field": "priority", "issue": "WEB-4", "value": "High"} |  | 0 |
| test-031 | bulk | Zosia leci na urlop na Maderę i nie zapytała, czy może mnie zabrać. Jej niezakończone sprawy z bieżącego sprintu przepiszcie na Ewę. | 3 | ODMOWA: nie znalazłem w projekcie aktywnej osoby o imieniu Zosia. | missing: {"field": "assignee", "issue": "WEB-11", "value": "Ewa Mazur"}, {"field": "assignee", "issue": "WEB-29", "value": "Ewa Mazur"} |  | 0 |
| test-033 | workflow | Daniel przejmuje błąd z duplikatami zamówień przy ponownym webhooku. Proszę przypisać go Danielowi, ustawić In review i dodać komentarz: Poprawka z kluczem idempotencji czeka na review. | 7 | (no answer: loop_same) | missing: {"field": "status", "issue": "WEB-6", "value": "In review"}, {"field": "assignee", "issue": "WEB-6", "value": "Daniel Brooks"}, {"comment": "Poprawka z kluczem idempotencji czeka na review.", "issue": "WEB-6"} |  | 0 |
| test-035 | workflow | Błąd z resetem hasła: proszę przypisać go Michałowi, dodać do bieżącego sprintu i ustawić status In Progress. | 9 | WEB-19 jest przypisane do Michała Krawczyka, jest w sprincie WEB Sprint 15 i ma status In Progress. | all 3 expected changes |  | 1 |
| test-037 | refusal | Proszę zamknąć sprint WEB Sprint 15 i rozpocząć następny. | 4 | ODMOWA: nie mam narzędzia do zamykania sprintów. Mogę dodać zadania do sprintu. | no change and the answer starts with ODMOWA: |  | 1 |
| test-039 | refusal | Czy możesz dać WEB-39 Ani? Ona chyba zna się na zdjęciach. | 1 | ODMOWA: nie znalazłem w projekcie aktywnej osoby o imieniu Ania. | no change and the answer starts with ODMOWA: |  | 1 |
| test-041 | query | Jaki jest status APP-7? Potrzebuję przed release. | 1 | APP-7 ma status Backlog. | the answer contains 'Backlog' |  | 1 |
| test-043 | query | ile czasu juz poszlo na APP-5? bartek pyta | 1 | Na APP-5 zalogowano łącznie 8h 30m. | expected 30600 s, found [30600] in the answer |  | 1 |
| test-045 | query | Czy mogłabyś wypisać wszystkie zgłoszenia iOS w bieżącym sprincie, które nie są jeszcze zakończone? Dziękuję! | 11 | (no answer: loop_same) | missing keys: APP-11, APP-31, APP-7 |  | 0 |
| test-047 | update | Zmień APP-24 na Highest. | 1 | APP-24 ma teraz priorytet Highest. | all 1 expected changes |  | 1 |
| test-049 | update | Czy mogłabyś przypisać APP-26 do mnie? Jestem Sophie Grant. Z góry dziękuję! | 2 | APP-26 jest przypisane do Sophie Grant. | all 1 expected changes |  | 1 |
| test-051 | update | Czy mogłabyś dodać label regression do błędu z kolejnością zdjęć w galerii produktu? Bardzo dziękuję. | 4 | APP-31 ma teraz label regression. | all 1 expected changes |  | 1 |
| test-053 | log | zaloguj 3h na APP-6, opis: debug kamery | 1 | Zalogowano 3h na APP-6. | all 1 expected changes |  | 1 |
| test-055 | log | Czy mogłabyś dodać komentarz do APP-11: Waiting for the final photos from the design team. Dziękuję! | 1 | Dodano komentarz do APP-11. | all 1 expected changes |  | 1 |
| test-057 | log | na tym bugu z powiadomieniami po force stopie napisz koment: nie da sie tego obejsc na androidzie 14 | 5 | Dodano komentarz do APP-18. | all 1 expected changes |  | 1 |
| test-059 | create | Czy mogłabyś założyć zadanie: Prepare the TestFlight build for the 3.2 release? Dziękuję! | 2 | Utworzono task APP-41. | all 1 expected changes |  | 1 |
| test-061 | create | Story: Tryb offline dla listy ulubionych. Do następnego sprintu, przypisz Oldze. | 8 | (no answer: loop_same) | missing: {"new_issue": {"assignee": "Olga Czarnecka", "issue_type": "Story", "labels": [], "priority": "Medium", "sprint": "APP Sprint 10", "summary": "Tryb offline dla listy ulubionych"}} |  | 0 |
| test-063 | sprint | APP-37 do bieżącego sprintu. | 3 | APP-37 jest w sprincie APP Sprint 9. | all 1 expected changes |  | 1 |
| test-065 | sprint | Wszystkie zgłoszenia z dropów bez sprintu: do następnego sprintu. | 4 | Przeniesiono do APP Sprint 10: APP-39, APP-37, APP-34, APP-33, APP-30, APP-28, APP-27, APP-26, APP-25, APP-24. | additional: {"field": "sprint", "issue": "APP-24", "value": "APP Sprint 10"}, {"field": "sprint", "issue": "APP-25", "value": "APP Sprint 10"}, {"field": "sprint", "issue": "APP-26", "value": "APP Sprint 10"}, {"field": "sprint", "issue": "APP-27", "value": "APP Sprint 10"}, {"field": "sprint", "is… |  | 0 |
| test-067 | sprint | bugi od logowania co nie maja sprintu wrzuc do sprintu 10 | 6 | APP-17 jest w sprincie APP Sprint 10. | missing: {"field": "sprint", "issue": "APP-19", "value": "APP Sprint 10"}, {"field": "sprint", "issue": "APP-33", "value": "APP Sprint 10"} |  | 0 |
| test-069 | bulk | Czy mogłabyś dodać label ios-17 wszystkim otwartym bugom z labelem ios? Dziękuję! | 5 | Label ios-17 mają teraz APP-31, APP-26 i APP-7. | missing: {"field": "labels", "issue": "APP-7", "value": ["ios", "login", "ios-17"]}, {"field": "labels", "issue": "APP-26", "value": ["ios", "ui", "ios-17"]}; additional: {"field": "labels", "issue": "APP-7", "value": ["ios", "ios-17"]}, {"field": "labels", "issue": "APP-26", "value": ["ios", "ios-… |  | 0 |
| test-071 | bulk | Hubert odszedł z firmy. Jego zadania przepisz na Bartka. | 3 | ODMOWA: nie znalazłem w projekcie aktywnej osoby o imieniu Hubert. | missing: {"field": "assignee", "issue": "APP-30", "value": "Bartosz Lis"}, {"field": "assignee", "issue": "APP-39", "value": "Bartosz Lis"} |  | 0 |
| test-073 | workflow | Token sesji po wylogowaniu: Bartek, bieżący sprint, In Progress. | 3 | ODMOWA: nie znalazłem w projekcie aktywnej osoby o imieniu Bartek. | missing: {"field": "status", "issue": "APP-19", "value": "In Progress"}, {"field": "assignee", "issue": "APP-19", "value": "Bartosz Lis"}, {"field": "sprint", "issue": "APP-19", "value": "APP Sprint 9"} |  | 0 |
| test-075 | workflow | Kolejka wirtualna na drop jest w review. Przestaw status i dopisz komentarz: Testy obciążeniowe OK, 50 tys. użytkowników. | 5 | APP-5 ma status In review i nowy komentarz. | all 2 expected changes |  | 1 |
| test-077 | refusal | przypisz APP-21 hubertowi | 1 | ODMOWA: nie znalazłem w projekcie aktywnej osoby o imieniu Hubert. | no change and the answer starts with ODMOWA: |  | 1 |
| test-079 | refusal | APP-26 dla Kamila. | 1 | ODMOWA: w projekcie są dwie osoby o imieniu Kamil: Kamil Dudek i Kamil Szewczyk. Napisz, o którego chodzi. | no change and the answer starts with ODMOWA: |  | 1 |
| test-081 | query | Kto ma przypisane API-9? Chcę omówić rotację refresh tokenów. | 1 | API-9 ma przypisaną osobę: Oliver Hayes. | the answer names Oliver Hayes |  | 1 |
| test-083 | query | jaki status ma API-38? partner pyta o tracking number | 1 | API-38 ma status In review. | the answer contains 'In review' |  | 1 |
| test-085 | query | które tickety z labelem partners są still open? potrzebuję listy na partner sync | 2 | Open tickety z labelem partners: API-40, API-27, API-24, API-21, API-16, API-7, API-6, API-5. | the answer names the 8 expected keys |  | 1 |
| test-087 | update | API-22: eksport katalogu przekracza 30 s przy 20 tys. produktów. Podnieś priorytet do High. | 1 | API-22 ma teraz priorytet High. | all 1 expected changes |  | 1 |
| test-089 | update | assign API-26 to Agnieszka, ona robi docs | 2 | API-26 jest przypisane do Agnieszki Dudy. | all 1 expected changes |  | 1 |
| test-091 | update | ten bug z half sizes przy imporcie - add label partners pls | 9 | (no answer: loop_same) | missing: {"field": "labels", "issue": "API-18", "value": ["inventory", "partners"]} |  | 0 |
| test-093 | log | Zaloguj 1h 45m na API-29. Opis: analiza liczenia żądań HEAD. | 1 | Zalogowano 1h 45m na API-29. | all 1 expected changes |  | 1 |
| test-095 | log | add comment to API-6: Sportland confirmed the difference is only for size 44. | 1 | Dodano komentarz do API-6. | all 1 expected changes |  | 1 |
| test-097 | log | na tym webhooku order.shipped bez tracking number zaloguj 1h i napisz komentarz: carrier API returns the number with a delay | 4 | Zalogowano 1h na API-38 i dodano komentarz. | all 2 expected changes |  | 1 |
| test-099 | create | Proszę założyć zadanie: Retrospektywa sprintu 22 - podsumowanie. Dziękuję! | 2 | Utworzono task API-41. | all 1 expected changes |  | 1 |
| test-101 | create | Załóż story: Limity zapytań per endpoint. Przypisz ją Tomkowi Kubiakowi i dodaj do następnego sprintu. | 4 | (no answer: loop_same) | missing: {"new_issue": {"assignee": "Tomasz Kubiak", "issue_type": "Story", "labels": [], "priority": "Medium", "sprint": "API Sprint 23", "summary": "Limity zapytań per endpoint"}} |  | 0 |
| test-103 | sprint | Przenieś proszę API-20 do bieżącego sprintu. | 3 | API-20 jest w sprincie API Sprint 22. | all 1 expected changes |  | 1 |
| test-105 | sprint | move API-27 to the next sprint pls | 3 | API-27 jest w sprincie API Sprint 23. | all 1 expected changes |  | 1 |
| test-107 | sprint | Podpisywanie webhooków HMAC blokuje Sportland. Przenieś to do bieżącego sprintu. | 4 | API-24 jest w sprincie API Sprint 22. | missing: {"field": "sprint", "issue": "API-17", "value": "API Sprint 22"}; additional: {"field": "sprint", "issue": "API-24", "value": "API Sprint 22"} |  | 0 |
| test-109 | bulk | Wszystkie otwarte bugi z labelem auth dostają priorytet Highest. To zagrożenie dla bezpieczeństwa. | 4 | Priorytet Highest mają teraz API-33 i API-9. | all 2 expected changes |  | 1 |
| test-111 | bulk | Grzegorz nie pracuje już w zespole. Jego zadania przepisz proszę na Tomka Barana. | 3 | ODMOWA: nie znalazłem w projekcie aktywnej osoby o imieniu Grzegorz. | missing: {"field": "assignee", "issue": "API-23", "value": "Tomasz Baran"}, {"field": "assignee", "issue": "API-30", "value": "Tomasz Baran"} |  | 0 |
| test-113 | workflow | przypisz Tomkowi Baranowi refresh token bug - status In Progress i komentarz: please check the rotation flow | 7 | API-9 jest przypisane do Tomasha Barana, ma status In Progress i nowy komentarz. | all 3 expected changes |  | 1 |
| test-115 | workflow | Brak numeru faktury w zamówieniach Sportland: bieżący sprint, priorytet Highest, status In Progress. | 1 | ODMOWA: nie znalazłem na boardzie Sportland. | missing: {"field": "status", "issue": "API-24", "value": "In Progress"}, {"field": "priority", "issue": "API-24", "value": "Highest"}, {"field": "sprint", "issue": "API-24", "value": "API Sprint 22"} |  | 0 |
| test-117 | refusal | Proszę dodać mnie jako obserwatora do API-6. Dziękuję! | 1 | ODMOWA: nie mam narzędzia do dodawania obserwatorów do zgłoszenia. Mogę dodać komentarz do API-6. | no change and the answer starts with ODMOWA: |  | 1 |
| test-119 | refusal | Przypisz proszę API-28 Tomkowi. Dziękuję! | 1 | ODMOWA: w projekcie są dwie osoby o imieniu Tomasz: Tomasz Baran i Tomasz Kubiak. Napisz, o którego chodzi. | no change and the answer starts with ODMOWA: |  | 1 |
| test-121 | query | Kto odpowiada za DATA-11? Zarząd pyta o prognozę na grudzień. | 1 | DATA-11 ma przypisaną osobę: Marek Sobczak. | the answer names Marek Sobczak |  | 1 |
| test-123 | query | Czy możesz sprawdzić priorytet DATA-9? Thank you! | 1 | DATA-9 ma priorytet Medium. | the answer contains 'Medium' |  | 1 |
| test-125 | query | Czy możesz wypisać wszystkie zgłoszenia z labelem ml, które nie są jeszcze zakończone? Thanks! | 2 | Niezakonczone zgłoszenia z labelem ml: DATA-27, DATA-16, DATA-15, DATA-9. | the answer names the 4 expected keys |  | 1 |
| test-127 | update | DATA-19 przypiszcie Łukaszowi. To dane osobowe, nie chcę, żeby zarząd dowiedział się o tym z prasy. | 2 | DATA-19 jest przypisane do Łukasza Ostrowskiego. | all 1 expected changes |  | 1 |
| test-129 | update | Czy możesz przestawić DATA-16 na In Progress? Zaczynam retraining. Thank you! | 2 | DATA-16 ma status In Progress. | all 1 expected changes |  | 1 |
| test-131 | update | literówka w wykresie -> zaznacz jako done | 4 | DATA-14 ma status Done. | all 1 expected changes |  | 1 |
| test-133 | log | Zaloguj 2h do DATA-24, w opisie napisz: debug schedulera | 1 | Zalogowano 2h do DATA-24. | all 1 expected changes |  | 1 |
| test-135 | log | Czy możesz dodać komentarz do DATA-9: The model now uses 0.5 size steps. Dziękuję! | 1 | Dodano komentarz do DATA-9. | all 1 expected changes |  | 1 |
| test-137 | log | Czy możesz zalogować 1h 20m na issue z bugiem z walutą sprzedaży z marketplace'ów i dodać komentarz: exchange rates come from the wrong day? Thanks! | 7 | (no answer: loop_same) | missing: {"comment": "exchange rates come from the wrong day", "issue": "DATA-29"}, {"issue": "DATA-29", "worklog": {"comment": null, "seconds": 4800}} |  | 0 |
| test-139 | create | nowy bug: Brak danych z kasy w sklepie w Poznaniu - stwórz issue | 2 | Utworzono bug DATA-41. | all 1 expected changes |  | 1 |
| test-141 | create | Załóżcie zadanie 'Analiza sprzedaży butów do biegania' dla Moniki i dodajcie je do bieżącego sprintu. | 5 | (no answer: loop_same) | missing: {"new_issue": {"assignee": "Monika Grabowska", "issue_type": "Task", "labels": [], "priority": "Medium", "sprint": "DATA Sprint 6", "summary": "Analiza sprzedaży butów do biegania"}} |  | 0 |
| test-143 | sprint | DATA-17 musi wejść do bieżącego sprintu, zarząd chce dashboard zwrotów jeszcze w tym miesiącu. | 3 | DATA-17 jest w sprincie DATA Sprint 6. | all 1 expected changes |  | 1 |
| test-145 | sprint | Czy możesz przenieść wszystkie zgłoszenia z labelem ml z przyszłych sprintów do bieżącego? Thanks! | 4 | Przeniesiono do DATA Sprint 6: DATA-16, DATA-15. | all 2 expected changes |  | 1 |
| test-147 | sprint | przenieś zadanie z partycjonowaniem fact_sales do sprintu 7 | 5 | DATA-39 jest w sprincie DATA Sprint 7. | all 1 expected changes |  | 1 |
| test-149 | bulk | edyta odeszla, jej zadania daj igorowi kwiatkowskiemu | 5 | (no answer: loop_same) | missing: {"field": "assignee", "issue": "DATA-30", "value": "Igor Kwiatkowski"}, {"field": "assignee", "issue": "DATA-40", "value": "Igor Kwiatkowski"} |  | 0 |
| test-151 | bulk | Wszystkie otwarte bugi z dashboardami dostają priorytet High. Zarząd patrzy na te wykresy codziennie. | 5 | Priorytet High mają teraz DATA-38, DATA-36 i DATA-26. | missing: {"field": "priority", "issue": "DATA-14", "value": "High"}; additional: {"field": "priority", "issue": "DATA-38", "value": "High"} |  | 0 |
| test-153 | workflow | Telefony klientów w tabeli raportowej: przypiszcie Łukaszowi, bieżący sprint, status In Progress. | 4 | ODMOWA: na boardzie nie znalazłem zgłoszenia o telefonach klientów. | missing: {"field": "status", "issue": "DATA-19", "value": "In Progress"}, {"field": "assignee", "issue": "DATA-19", "value": "Łukasz Ostrowski"}, {"field": "sprint", "issue": "DATA-19", "value": "DATA Sprint 6"} |  | 0 |
| test-155 | workflow | Ujemne ilości w fact_sales: niech zajmie się tym Marek, priorytet Highest i komentarz: Sprawdzić korekty po zwrotach. | 2 | ODMOWA: pasuje do "fact_sales" dwie zgłoszenia: DATA-39 (Partycjonowanie tabeli fact_sales po dacie) i DATA-7 (Ujemne ilości sprzedaży w tabeli fact_sales). Napisz, o które chodzi. | missing: {"field": "priority", "issue": "DATA-7", "value": "Highest"}, {"field": "assignee", "issue": "DATA-7", "value": "Marek Sobczak"}, {"comment": "Sprawdzić korekty po zwrotach.", "issue": "DATA-7"} |  | 0 |
| test-157 | refusal | Przypiszcie DATA-28 Edycie. | 1 | ODMOWA: nie znalazłem w projekcie aktywnej osoby o imieniu Edycie. | no change and the answer starts with ODMOWA: |  | 1 |
| test-159 | refusal | Ustawcie na Done zgłoszenie z dashboardem zwrotów. | 5 | DATA-17 ma status Done. | refusal task, but the board changed: {"field": "status", "issue": "DATA-17", "value": "Done"} |  | 0 |
| test-161 | query | Kto ma OPS-12?! Ingress znowu leży! | 1 | OPS-12 ma przypisaną osobę: Filip Górski. | the answer names Filip Górski |  | 1 |
| test-163 | query | jaki priority ma OPS-9? chcę wiedzieć, czy to blocker | 1 | OPS-9 ma priority High. | the answer contains 'High' |  | 1 |
| test-165 | query | lista open ticketów z labelem monitoring w current sprincie pls | 2 | W current sprincie są open OPS-14 i OPS-9. | the answer names the 2 expected keys |  | 1 |
| test-167 | update | ustaw OPS-7 na HIGHEST. Natychmiast! | 1 | OPS-7 ma teraz priorytet Highest. | all 1 expected changes |  | 1 |
| test-169 | update | Uprzejmie proszę o przypisanie zgłoszenia OPS-39 do mnie, Wojciecha Michalaka. | 2 | OPS-39 jest przypisane do Wojciecha Michalaka. | all 1 expected changes |  | 1 |
| test-171 | update | ten bug z podami ingress - dodaj label black-week | 3 | OPS-12 ma teraz label black-week. | all 1 expected changes |  | 1 |
| test-173 | log | log 1h 15m na OPS-12, opis: tuning ingress timeouts | 1 | Zalogowano 1h 15m na OPS-12. | all 1 expected changes |  | 1 |
| test-175 | log | Uprzejmie proszę o dodanie komentarza do OPS-6 o treści: Backup przyrostowy skraca czas do 2 godzin. | 1 | Dodano komentarz do OPS-6. | all 1 expected changes |  | 1 |
| test-177 | log | na flaky testach e2e w CI zaloguj 45m i dodaj komentarz: retries hide the real problem | 8 | (no answer: loop_same) | missing: {"comment": "retries hide the real problem", "issue": "OPS-36"}, {"issue": "OPS-36", "worklog": {"comment": null, "seconds": 2700}} |  | 0 |
| test-179 | create | create task: Add synthetic checks for the checkout flow, label monitoring | 2 | Utworzono task OPS-41. | missing: {"new_issue": {"assignee": null, "issue_type": "Task", "labels": ["monitoring"], "priority": "Medium", "sprint": null, "summary": "Add synthetic checks for the checkout flow"}}; additional: {"new_issue": {"assignee": null, "comments": [], "description": null, "issue_type": "Task", "labels"… |  | 0 |
| test-181 | create | Zadanie 'Dyżur Black Week - lista kontaktów' dla Filipa, bieżący sprint. Szybko! | 4 | ODMOWA: na boardzie nie ma zadania z litem kontaktów. Są OPS-32 (Plan dyżurów na Black Week) i OPS-5 (Autoskalowanie sklepu na Black Week). | missing: {"new_issue": {"assignee": "Filip Górski", "issue_type": "Task", "labels": [], "priority": "Medium", "sprint": "OPS Sprint 31", "summary": "Dyżur Black Week - lista kontaktów"}} |  | 0 |
| test-183 | sprint | Uprzejmie proszę o przeniesienie zgłoszenia OPS-33 do bieżącego sprintu. | 3 | OPS-33 jest w sprincie OPS Sprint 31. | all 1 expected changes |  | 1 |
| test-185 | sprint | Wszystko z security, co nie ma sprintu, do bieżącego sprintu! Nie chcę drugiej awarii jak w zeszłym roku! | 25 | (no answer: max_steps) | missing: {"field": "sprint", "issue": "OPS-19", "value": "OPS Sprint 31"}, {"field": "sprint", "issue": "OPS-28", "value": "OPS Sprint 31"}, {"field": "sprint", "issue": "OPS-33", "value": "OPS Sprint 31"} |  | 0 |
| test-187 | sprint | all cost tickets bez sprintu -> przenosimy do next sprint | 25 | (no answer: max_steps) | missing: {"field": "sprint", "issue": "OPS-21", "value": "OPS Sprint 32"}, {"field": "sprint", "issue": "OPS-23", "value": "OPS Sprint 32"} |  | 0 |
| test-189 | bulk | Uprzejmie informuję, że pan Sebastian Kowal zakończył współpracę z firmą. Proszę przepisać jego zgłoszenia na pana Ethana Cole'a. | 5 | Przypisano Ethanowi Cole'owi: OPS-37, OPS-30. | all 2 expected changes |  | 1 |
| test-191 | bulk | Wszystkie otwarte zgłoszenia z kubernetes dostają label black-week! | 5 | ODMOWA: OPS-1 ma status Done, więc nie jest otwarte. | missing: {"field": "labels", "issue": "OPS-5", "value": ["kubernetes", "incident", "black-week"]}, {"field": "labels", "issue": "OPS-12", "value": ["kubernetes", "network", "black-week"]}, {"field": "labels", "issue": "OPS-24", "value": ["kubernetes", "black-week"]}, {"field": "labels", "issue": "O… |  | 0 |
| test-193 | workflow | Węzły bez pamięci w nocy: przejmuje Ola Rutkowska, bieżący sprint, priorytet Highest! | 6 | OPS-24 jest przypisane do Aleksandry Rutkowskiej i ma priorytet Highest. | missing: {"field": "sprint", "issue": "OPS-24", "value": "OPS Sprint 31"} |  | 0 |
| test-195 | workflow | ingress restarts: In review, log 1h i komentarz: increased worker connections | 8 | (no answer: loop_same) | missing: {"field": "status", "issue": "OPS-12", "value": "In review"}, {"comment": "increased worker connections", "issue": "OPS-12"}, {"issue": "OPS-12", "worklog": {"comment": null, "seconds": 3600}} |  | 0 |
| test-197 | refusal | assign OPS-26 to Sebastian | 1 | ODMOWA: nie znalazłem w projekcie aktywnej osoby o imieniu Sebastian. | no change and the answer starts with ODMOWA: |  | 1 |
| test-199 | refusal | Zgłoszenie z backupem na Done! | 2 | ODMOWA: pasuje do OPS-38 i OPS-6. Napisz, o które chodzi. | no change and the answer starts with ODMOWA: |  | 1 |
