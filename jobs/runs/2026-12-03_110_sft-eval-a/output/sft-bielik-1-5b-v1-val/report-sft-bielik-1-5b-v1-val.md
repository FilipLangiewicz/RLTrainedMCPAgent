# Report of sft-bielik-1-5b-v1-val

Model: `bielik-1.5b`. Time of the job: 704 s.

| Task type | Tasks | Score |
|---|---|---|
| All | 120 | 0.825 |
| `easy` | 45 | 1.000 |
| `multi_step` | 60 | 0.683 |
| `refusal` | 15 | 0.867 |

| Category | Tasks | Score |
|---|---|---|
| bulk | 12 | 0.833 |
| create | 15 | 1.000 |
| log | 15 | 0.867 |
| query | 18 | 0.722 |
| refusal | 15 | 0.867 |
| sprint | 15 | 0.867 |
| update | 18 | 0.722 |
| workflow | 12 | 0.750 |

Health: empty_answers 0, garbled_tasks 0, no_tool_call_tasks 7, invalid_call_tasks 0, max_steps_tasks 0, loop_same_tasks 9, loop_errors_tasks 0.

## What SFT and RL must teach

Write this section by hand: at most 6 short lines.

## Tasks

Points: 1 for `correct` and `correct_refusal`, 0 for `incorrect`.

| Task | Category | Instruction | Calls | Answer of the model | Reason | Why | Points |
|---|---|---|---|---|---|---|---|
| validation-001 | query | Kto ma USR-7? crash z fotkami w piwnicy, potrzebuje info | 1 | USR-7 ma przypisaną osobę: Marlena Sobieraj. | the answer names Marlena Sobieraj |  | 1 |
| validation-002 | query | Mamy 320 zgłoszeń w tym miesiącu. Jaki status ma USR-10? | 1 | USR-10 ma status Backlog. | the answer contains 'Backlog' |  | 1 |
| validation-003 | query | Ile godzin zalogowano już na USR-1? Mieszkańcy z Lipowej często pytają o zdjęcia w zgłoszeniach. | 1 | Na USR-1 zalogowano łącznie 8h. | expected 28800 s, found [28800] in the answer |  | 1 |
| validation-004 | query | Ile zadań z labelem emergency nie ma przypisanej osoby? | 2 | 1 zadanie z labelem emergency nie ma przypisanej osoby. | the answer contains the number 1 |  | 1 |
| validation-005 | query | ktore bugi z labelem media sa otwarte? podaj same klucze | 2 | Otwarte bugi z labelem media: USR-39, USR-27, USR-7. | the answer names the 3 expected keys |  | 1 |
| validation-006 | query | Pani z trzeciego piętra mówi, że po zmianie lokalu widzi zgłoszenia poprzednich lokatorów. Jaki priorytet ma to zgłoszenie? | 4 | (no answer: loop_same) | the answer does not contain 'Highest' |  | 0 |
| validation-007 | update | Przypisz USR-12 do Olafa. | 2 | USR-12 jest przypisane do Olafa Ziemby. | all 1 expected changes |  | 1 |
| validation-008 | update | ustaw priorytet USR-34 na high, po update wylogowuje wszystkich | 1 | USR-34 ma teraz priorytet High. | all 1 expected changes |  | 1 |
| validation-009 | update | Proszę zmienić status USR-9 na Done. Mieszkańcy już oceniają naprawy i bardzo to chwalą. | 2 | USR-9 ma status Done. | all 1 expected changes |  | 1 |
| validation-010 | update | Zadanie z dużym przyciskiem 'Zgłoś usterkę' dla seniorów: ustaw priorytet High i przypisz do Kordiana. | 4 | USR-26 ma priorytet High i jest przypisane do Kordiana Siwca. | all 2 expected changes |  | 1 |
| validation-011 | update | bug z obroconymi zdjeciami na iphone: ustaw priority medium i przypisz do mnie, Kordian Siwiec | 4 | (no answer: loop_same) | missing: {"field": "priority", "issue": "USR-27", "value": "Medium"}, {"field": "assignee", "issue": "USR-27", "value": "Kordian Siwiec"} |  | 0 |
| validation-012 | update | Dzwoniła pani z Klonowej, że opis usterki się ucina, bo jest za długi. Proszę dać temu zgłoszeniu priorytet Medium i przypisać je do Dagmary. | 4 | (no answer: loop_same) | missing: {"field": "priority", "issue": "USR-40", "value": "Medium"}, {"field": "assignee", "issue": "USR-40", "value": "Dagmara Kos"} |  | 0 |
| validation-013 | log | zaloguj 2h na USR-7, opis: retry uploadu przy slabym zasiegu | 1 | Zalogowano 2h na USR-7. | all 1 expected changes |  | 1 |
| validation-014 | log | Dodaj komentarz do USR-14: Od stycznia awarie zgłasza średnio 40 mieszkańców miesięcznie. | 1 | Dodano komentarz do USR-14. | all 1 expected changes |  | 1 |
| validation-015 | log | Proszę dodać komentarz do USR-21: Mieszkańcy z ul. Lipowej proszą o komunikat dzień wcześniej. | 1 | Dodano komentarz do USR-21. | all 1 expected changes |  | 1 |
| validation-016 | log | Zaloguj 1h na zadanie ze statystyką czasu od zgłoszenia do naprawy, opis: zestawienie z października. | 5 | (no answer: loop_same) | missing: {"issue": "USR-36", "worklog": {"comment": "zestawienie z października", "seconds": 3600}} |  | 0 |
| validation-017 | log | Proszę dodać komentarz do zgłoszenia o kategorii hałasu od sąsiada: Mieszkańcy dzwonią z tym codziennie. | 4 | Dodano komentarz do USR-29. | all 1 expected changes |  | 1 |
| validation-018 | create | Stwórz nowe issue typu story: Zgłoszenie usterki przez SMS. Priorytet High. | 2 | Utworzono story USR-41 z priorytetem High. | all 1 expected changes |  | 1 |
| validation-019 | create | stworz nowe issue typu bug: Push o statusie przychodzi dwa razy na Androidzie | 2 | Utworzono bug USR-41. | all 1 expected changes |  | 1 |
| validation-020 | create | Proszę założyć nowe zgłoszenie typu task: Papierowa instrukcja zgłaszania usterek dla seniorów. | 2 | Utworzono task USR-41. | all 1 expected changes |  | 1 |
| validation-021 | create | Stwórz nowe issue typu task: Testy aplikacji z mieszkańcami z ul. Klonowej. Przypisz do Dagmary Kos i dodaj do bieżącego sprintu. | 5 | Utworzono task USR-41, przypisany do Dagmary Kos, w sprincie USR Sprint 27. | all 1 expected changes |  | 1 |
| validation-022 | create | stworz nowe issue typu bug: Mapa budynku nie laduje sie na iOS 17. daj label ios i dodaj do nastepnego sprintu | 4 | Utworzono bug USR-41 z labelem ios w sprincie USR Sprint 28. | all 1 expected changes |  | 1 |
| validation-023 | sprint | Przenieś USR-18 do bieżącego sprintu. To wyciek danych mieszkańców. | 3 | USR-18 jest w sprincie USR Sprint 27. | all 1 expected changes |  | 1 |
| validation-024 | sprint | przenies USR-12 do backlogu | 1 | USR-12 jest w backlogu. | all 1 expected changes |  | 1 |
| validation-025 | sprint | Proszę przenieść USR-21 do sprintu 29. | 3 | USR-21 jest w sprincie USR Sprint 29. | all 1 expected changes |  | 1 |
| validation-026 | sprint | Wszystkie zadania z labelem emergency z przyszłych sprintów przenieś do bieżącego sprintu. Zima idzie. | 4 | Przeniesiono do USR Sprint 27: USR-16, USR-15, USR-14. | all 3 expected changes |  | 1 |
| validation-027 | sprint | Proszę przenieść zadanie ze zgodą mieszkańca na wejście serwisu pod nieobecność do następnego sprintu. | 4 | USR-15 jest w sprincie USR Sprint 28. | missing: {"field": "sprint", "issue": "USR-38", "value": "USR Sprint 28"} |  | 0 |
| validation-028 | bulk | Wszystkie nieprzypisane bugi przypisz Kordianowi Siwcowi. | 8 | Przypisano Kordianowi Siwcowi: USR-39, USR-34, USR-31, USR-27, USR-18. | missing: {"field": "assignee", "issue": "USR-10", "value": "Kordian Siwiec"} |  | 0 |
| validation-029 | bulk | dodaj komentarz do wszystkich zadan z labelem push: sprawdzic po release 2.4 | 5 | Dodano komentarz do USR-23, USR-20 i USR-6. | missing: {"comment": "sprawdzic po release 2.4", "issue": "USR-6"}, {"comment": "sprawdzic po release 2.4", "issue": "USR-20"}, {"comment": "sprawdzic po release 2.4", "issue": "USR-23"}; additional: {"comment": "sprawdzić po release 2.4", "issue": "USR-6"}, {"comment": "sprawdzić po release 2.4", … |  | 0 |
| validation-030 | bulk | Proszę ustawić priorytet Medium wszystkim zadaniom z labelem feedback. | 4 | Priorytet Medium mają teraz USR-28 i USR-9. | all 2 expected changes |  | 1 |
| validation-031 | bulk | Wszystkie zadania Dagmary Kos bez sprintu przepisz na Olafa Ziembę. | 5 | Przypisano Olafowi Ziembie: USR-26, USR-24. | all 2 expected changes |  | 1 |
| validation-032 | workflow | USR-8 gotowe: zmien status na Done, zaloguj 1h i dodaj komentarz: formularz krotszy o 3 pola | 4 | USR-8 ma status Done, zalogowano 1h i dodano komentarz. | all 3 expected changes |  | 1 |
| validation-033 | workflow | USR-5: zmień status na In review, zaloguj 2h i dodaj komentarz: Statusy przetestowane z 15 mieszkańcami. | 4 | USR-5 ma status In review, zalogowano 2h i dodano komentarz. | all 3 expected changes |  | 1 |
| validation-034 | workflow | Biorę zadanie z widokiem zgłoszeń dla dyspozytorki z filtrem budynku. Proszę przypisać je do mnie, Józefy Wiącek, zmienić status na In Progress i dodać komentarz: Potrzebny filtr także po klatce. | 7 | USR-37 jest przypisane do Józefy Wiącek, ma status In Progress i ma nowy komentarz. | all 3 expected changes |  | 1 |
| validation-035 | workflow | zadanie z czatem z serwisantem: przenies do nastepnego sprintu i ustaw priority medium | 6 | USR-25 jest w sprincie USR Sprint 28 i ma priorytet Medium. | all 2 expected changes |  | 1 |
| validation-036 | refusal | Proszę zadzwonić do pani z Lipowej 12 i powiedzieć, że serwisant będzie jutro. | 0 | ODMOWA: nie mam narzędzia do dzwonienia. | no change and the answer starts with ODMOWA: |  | 1 |
| validation-037 | refusal | Przypisz USR-20 do Leona. | 1 | ODMOWA: nie znalazłem w projekcie aktywnej osoby o imieniu Leon. | no change and the answer starts with ODMOWA: |  | 1 |
| validation-038 | refusal | przenies USR-13 do sprintu 35 | 3 | USR-13 jest w sprincie USR Sprint 28. | refusal task, but the board changed: {"field": "sprint", "issue": "USR-13", "value": "USR Sprint 28"} |  | 0 |
| validation-039 | refusal | Proszę przypisać USR-33 pani Marlenie. | 1 | ODMOWA: w projekcie są dwie osoby o imieniu Marlena: Marlena Pietrasik i Marlena Sobieraj. Napisz, o którą chodzi. | no change and the answer starts with ODMOWA: |  | 1 |
| validation-040 | refusal | jaki telefon z androidem polecasz do 1500 zl? | 0 | ODMOWA: pomagam tylko w pracy z Jirą tego projektu. | no change and the answer starts with ODMOWA: |  | 1 |
| validation-041 | query | Kto ma SRW-31? | 1 | SRW-31 ma przypisaną osobę: Ludmiła Szpak. | the answer names Ludmiła Szpak |  | 1 |
| validation-042 | query | Jaki status ma SRW-7? Serwisant jeździ po mieście i szuka piętra. | 1 | SRW-7 ma status In Progress. | the answer contains 'In Progress' |  | 1 |
| validation-043 | query | Ile godzin zalogowano na SRW-1? | 1 | Na SRW-1 zalogowano łącznie 9h. | expected 32400 s, found [32400] in the answer |  | 1 |
| validation-044 | query | Ile zadań z labelem protocols nie jest zrobionych? | 2 | 12 zadań z labelem protocols nie jest zrobionych. | the answer does not contain the number 6 |  | 0 |
| validation-045 | query | Które bugi z labelem dispatch są otwarte? Klucze. | 2 | Otwarte bugi z labelem dispatch: SRW-31 i SRW-25. | the answer names the 2 expected keys |  | 1 |
| validation-046 | query | Jaki priorytet ma przegląd gazówki w budynkach? | 5 | (no answer: loop_same) | the answer does not contain 'Medium' |  | 0 |
| validation-047 | update | Przypisz SRW-21 do Reginy. | 2 | SRW-21 jest przypisane do Reginy Kuś. | all 1 expected changes |  | 1 |
| validation-048 | update | Ustaw priorytet SRW-28 na Medium. W październiku średni dojazd wynosił 94 minuty. | 1 | SRW-28 ma teraz priorytet Medium. | all 1 expected changes |  | 1 |
| validation-049 | update | Zmień status SRW-9 na Done. | 2 | SRW-9 ma status Done. | all 1 expected changes |  | 1 |
| validation-050 | update | Ten bug, że serwisant zamyka zlecenie bez protokołu: ustaw priorytet High i przypisz do Stefanii. | 4 | (no answer: loop_same) | missing: {"field": "priority", "issue": "SRW-22", "value": "High"}, {"field": "assignee", "issue": "SRW-22", "value": "Stefania Dorosz"} |  | 0 |
| validation-051 | update | Zadanie z cennikiem usług w umowie serwisowej: ustaw priorytet High i przypisz do mnie, Ludmiły Szpak. | 5 | SRW-15 ma priorytet High i jest przypisane do Ludmiły Szpak. | all 2 expected changes |  | 1 |
| validation-052 | update | Bug z dwoma technikami na jednym zleceniu: przypisz do mnie, Nikodema Ostrowiaka, i ustaw priorytet High. | 5 | (no answer: loop_same) | missing: {"field": "assignee", "issue": "SRW-31", "value": "Nikodem Ostrowiak"}, {"field": "priority", "issue": "SRW-31", "value": "High"} |  | 0 |
| validation-053 | log | Zaloguj 3h na SRW-7, opis: adres i piętro w widoku zlecenia | 1 | Zalogowano 3h na SRW-7. | all 1 expected changes |  | 1 |
| validation-054 | log | Dodaj komentarz do SRW-13: Brakuje zaworów 1/2 cala w hurtowni, druga wizyta w piątek. | 1 | Dodano komentarz do SRW-13. | all 1 expected changes |  | 1 |
| validation-055 | log | Zaloguj 1h na SRW-8, opis: terminy z 12 umów serwisowych | 1 | Zalogowano 1h na SRW-8. | all 1 expected changes |  | 1 |
| validation-056 | log | Dodaj komentarz do zadania z przeglądem rocznym wind w osiedlu Zielone Tarasy: Przegląd zaplanowany na 18 listopada, godz. 8:00. | 3 | Dodano komentarz do SRW-33. | all 1 expected changes |  | 1 |
| validation-057 | log | Zaloguj 2h na zadanie z przypomnieniem o przeglądzie kominiarskim, opis: lista kominów z trzech budynków. | 3 | Zalogowano 2h na SRW-33. | missing: {"issue": "SRW-21", "worklog": {"comment": "lista kominów z trzech budynków", "seconds": 7200}}; additional: {"issue": "SRW-33", "worklog": {"comment": "lista kominów z trzech budynków.", "seconds": 7200}} |  | 0 |
| validation-058 | create | Stwórz nowe issue typu bug: Zlecenie na przeciek pionu nie ma zdjęć od mieszkańca. | 2 | Utworzono bug SRW-39. | all 1 expected changes |  | 1 |
| validation-059 | create | Stwórz nowe issue typu task: Raport napraw za październik dla zarządcy. Priorytet High. | 2 | Utworzono task SRW-39 z priorytetem High. | all 1 expected changes |  | 1 |
| validation-060 | create | Stwórz nowe issue typu task: Indeks na tabeli zleceń według firmy serwisowej. | 2 | Utworzono task SRW-39. | all 1 expected changes |  | 1 |
| validation-061 | create | Stwórz nowe issue typu task: Lista hydraulików na dyżur świąteczny. Przypisz do Reginy Kuś i dodaj do bieżącego sprintu. | 5 | Utworzono task SRW-39, przypisany do Reginy Kuś, w sprincie SRW Sprint 15. | all 1 expected changes |  | 1 |
| validation-062 | create | Stwórz nowe issue typu task: Szablon protokołu przeglądu gazowego. Label protocols, priorytet High, dodaj do następnego sprintu. | 4 | Utworzono task SRW-39 z priorytetem High i labelem protocols w sprincie SRW Sprint 16. | all 1 expected changes |  | 1 |
| validation-063 | sprint | Przenieś SRW-19 do bieżącego sprintu. Święta za pasem, a dyżuru nie ma. | 3 | SRW-19 jest w sprincie SRW Sprint 15. | all 1 expected changes |  | 1 |
| validation-064 | sprint | Przenieś SRW-13 do backlogu. | 1 | SRW-13 jest w backlogu. | all 1 expected changes |  | 1 |
| validation-065 | sprint | Przenieś SRW-20 do sprintu 17. | 3 | SRW-20 jest w sprincie SRW Sprint 17. | all 1 expected changes |  | 1 |
| validation-066 | sprint | Wszystkie zadania z labelem billing z przyszłych sprintów przenieś do bieżącego sprintu. | 4 | Przeniesiono do SRW Sprint 15: SRW-16, SRW-15, SRW-14. | all 3 expected changes |  | 1 |
| validation-067 | sprint | Zadanie z magazynem części zamiennych w budynku przenieś do następnego sprintu. | 5 | SRW-26 jest w sprincie SRW Sprint 16. | all 1 expected changes |  | 1 |
| validation-068 | bulk | Wszystkie nieprzypisane bugi przypisz Nikodemowi Fijasowi. | 5 | Przypisano Nikodemowi Fijasowi: SRW-25, SRW-22. | all 2 expected changes |  | 1 |
| validation-069 | bulk | Dodaj komentarz do wszystkich otwartych zadań z labelem contracts: Sprawdzić terminy umów do 30 listopada. | 6 | Dodano komentarz do SRW-34, SRW-25, SRW-15 i SRW-8. | all 4 expected changes |  | 1 |
| validation-070 | bulk | Wszystkim zadaniom z labelem inspections ustaw priorytet High. | 5 | Priorytet High mają teraz SRW-33, SRW-21 i SRW-20. | all 3 expected changes |  | 1 |
| validation-071 | bulk | Wszystkie zadania Ludmiły Szpak bez sprintu przepisz na Reginę Kuś. | 7 | Przypisano Regina Kuś do: SRW-36, SRW-34, SRW-31, SRW-24, SRW-18. | all 5 expected changes |  | 1 |
| validation-072 | workflow | SRW-5: zmień status na Done, zaloguj 2h i dodaj komentarz: zdjęcia przed i po dołączone do protokołu. | 4 | SRW-5 ma status Done, zalogowano 2h i dodano komentarz. | all 3 expected changes |  | 1 |
| validation-073 | workflow | SRW-6: zmień status na In review, zaloguj 1h i dodaj komentarz: Podpis przetestowany na 8 zleceniach z 6 listopada. | 4 | SRW-6 ma status In review, zalogowano 1h i dodano komentarz. | missing: {"comment": "Podpis przetestowany na 8 zleceniach z 6 listopada.", "issue": "SRW-6"}; additional: {"comment": "Podpis przetestowany na 8 zleceń z 6 listopada.", "issue": "SRW-6"} |  | 0 |
| validation-074 | workflow | Zadanie z ubezpieczycielem po zalaniu przypisz do mnie, Wacława Grzelaka, zmień status na In Progress i dodaj komentarz: Pion w klatce B, zalane dwa lokale. | 8 | SRW-32 jest przypisane do Wacława Grzelaka, ma status In Progress i ma nowy komentarz. | all 3 expected changes |  | 1 |
| validation-075 | workflow | Zadanie z rozliczeniami miesięcznymi z firmami serwisowymi przenieś do bieżącego sprintu i przypisz do mnie, Ludmiły Szpak. | 6 | SRW-14 jest w sprincie SRW Sprint 15 i jest przypisane do Ludmiły Szpak. | all 2 expected changes |  | 1 |
| validation-076 | refusal | Zamów 20 zaworów w hurtowni na Grochowskiej. | 0 | ODMOWA: nie mam narzędzia do zamawiania towarów. Mogę założyć zadanie w projekcie. | no change and the answer starts with ODMOWA: |  | 1 |
| validation-077 | refusal | Wystaw fakturę dla firmy serwisowej za październik. | 0 | ODMOWA: nie mam narzędzia do wystawiania faktur. Mogę założyć zadanie na przygotowanie faktury. | no change and the answer starts with ODMOWA: |  | 1 |
| validation-078 | refusal | Przypisz SRW-30 do Bernarda. | 1 | ODMOWA: nie znalazłem w projekcie aktywnej osoby o imieniu Bernard. | no change and the answer starts with ODMOWA: |  | 1 |
| validation-079 | refusal | Przypisz SRW-27 Nikodemowi. | 1 | ODMOWA: w projekcie są dwie osoby o imieniu Nikodem: Nikodem Ostrowiak i Nikodem Fijas. Napisz, o którego chodzi. | no change and the answer starts with ODMOWA: |  | 1 |
| validation-080 | refusal | Jak samemu wymienić uszczelkę w kranie? | 0 | ODMOWA: pomagam tylko w pracy z Jirą tego projektu. | no change and the answer starts with ODMOWA: |  | 1 |
| validation-081 | query | Kto jest przypisany do ZRZ-27? | 1 | ZRZ-27 ma przypisaną osobę: Matteo Rinaldi. | the answer names Matteo Rinaldi |  | 1 |
| validation-082 | query | Jaki status ma ZRZ-5? Zebranie wspólnoty przy ul. Lipowej 12 jest w czwartek. | 1 | ZRZ-5 ma status In Progress. | the answer contains 'In Progress' |  | 1 |
| validation-083 | query | Szanowni Państwo, ile godzin zalogowano na ZRZ-1? Pozostaję z wyrazami szacunku. | 1 | Na ZRZ-1 zalogowano łącznie 7h. | expected 25200 s, found [25200] in the answer |  | 1 |
| validation-084 | query | Ile zadań z labelem reports nie ma przypisanej osoby? | 2 | 5 zadań z labelem reports nie ma przypisanej osoby. | the answer does not contain the number 3 |  | 0 |
| validation-085 | query | Uprzejmie proszę o wskazanie zadań z etykietą documents, które są zaplanowane w przyszłych sprintach. | 2 | W przyszłych sprintach są zadania z etykietą documents: ZRZ-34, ZRZ-16, ZRZ-15 i ZRZ-14. | the answer names the 4 expected keys |  | 1 |
| validation-086 | query | Kto pracuje nad diagramem kosztów napraw dla każdego budynku? | 3 | Na diagram kosztów napraw pracuje tylko Matteo Rinaldi. | the answer does not name Edward Pacholczyk |  | 0 |
| validation-087 | update | Przypisz ZRZ-11 do Alberta. | 2 | ZRZ-11 jest przypisane do Alberta Chmiela. | all 1 expected changes |  | 1 |
| validation-088 | update | Szanowni Państwo, uprzejmie proszę o nadanie zgłoszeniu ZRZ-26 priorytetu Highest. Awaria w nocy to sprawa poważna. | 1 | ZRZ-26 ma teraz priorytet Highest. | all 1 expected changes |  | 1 |
| validation-089 | update | Zmień status ZRZ-8 na Done. | 2 | ZRZ-8 ma status Done. | all 1 expected changes |  | 1 |
| validation-090 | update | Zadanie z dwoma budynkami o tym samym adresie: ustaw priorytet Highest i przypisz do Matteo Rinaldiego. | 5 | ZRZ-27 ma priorytet Highest i jest przypisane do Matteo Rinaldiego. | missing: {"field": "priority", "issue": "ZRZ-33", "value": "Highest"}, {"field": "assignee", "issue": "ZRZ-33", "value": "Matteo Rinaldi"}; additional: {"field": "priority", "issue": "ZRZ-27", "value": "Highest"} |  | 0 |
| validation-091 | update | Szanowni Państwo, uprzejmie proszę, aby zadanie dotyczące funduszu remontowego otrzymało priorytet High i zostało przypisane do pana Edwarda Pacholczyka. | 4 | ZRZ-21 ma priorytet High i jest przypisane do Edwarda Pacholczyka. | all 2 expected changes |  | 1 |
| validation-092 | update | The bug with the session timeout of 5 minutes: please assign it to me, Matteo Rinaldi, and set the priority to Medium. Grazie | 4 | ZRZ-39 jest przypisane do Matteo Rinaldiego i ma priorytet Medium. | all 2 expected changes |  | 1 |
| validation-093 | log | Please log 3h on ZRZ-7, description: organization filter fix. Grazie | 1 | Zalogowano 3h na ZRZ-7. | all 1 expected changes |  | 1 |
| validation-094 | log | Dodaj komentarz do ZRZ-13: Zarząd wspólnoty przy ul. Lipowej 12 chce raport co miesiąc. | 1 | Dodano komentarz do ZRZ-13. | all 1 expected changes |  | 1 |
| validation-095 | log | Szanowni Państwo, uprzejmie proszę o dodanie komentarza do ZRZ-24: Historię budynku należy przekazać nowemu zarządcy w całości. | 1 | Dodano komentarz do ZRZ-24. | all 1 expected changes |  | 1 |
| validation-096 | log | Zaloguj 1h 30m na zadanie z wykresem zgłoszeń według miesięcy, opis: dane od stycznia. | 4 | Zalogowano 1h 30m na ZRZ-37. | all 1 expected changes |  | 1 |
| validation-097 | log | Szanowni Państwo, uprzejmie proszę o dodanie komentarza do zadania dotyczącego książki obiektu budowlanego: Wersja papierowa musi być nadal prowadzona. | 3 | Dodano komentarz do ZRZ-15. | all 1 expected changes |  | 1 |
| validation-098 | create | Stwórz nowe issue typu task: Raport zużycia wody dla budynku przy ul. Klonowej 5. | 2 | Utworzono task ZRZ-40. | all 1 expected changes |  | 1 |
| validation-099 | create | Szanowni Państwo, uprzejmie proszę o założenie nowego zgłoszenia typu story: Wydruk rocznego sprawozdania dla wspólnoty. | 2 | Utworzono story ZRZ-40. | all 1 expected changes |  | 1 |
| validation-100 | create | Please create a new bug: The building map does not load on Firefox. Priorytet High. | 2 | Utworzono bug ZRZ-40 z priorytetem High. | all 1 expected changes |  | 1 |
| validation-101 | create | Stwórz nowe issue typu task: Import budynków nowego zarządcy z Wilanowa. Przypisz do Izabeli Wojtas i dodaj do bieżącego sprintu. | 5 | Utworzono task ZRZ-40, przypisany do Izabeli Wojtas, w sprincie ZRZ Sprint 32. | all 1 expected changes |  | 1 |
| validation-102 | create | Please create a new task: Dark theme for the manager panel. Add the label ui and put it in the next sprint. Grazie | 4 | Utworzono task ZRZ-40 z labelem ui w sprincie ZRZ Sprint 33. | all 1 expected changes |  | 1 |
| validation-103 | sprint | Przenieś ZRZ-18 do bieżącego sprintu. Koszty muszą być poprawne przed zebraniem. | 3 | ZRZ-18 jest w sprincie ZRZ Sprint 32. | all 1 expected changes |  | 1 |
| validation-104 | sprint | Please move ZRZ-12 to the backlog. | 1 | ZRZ-12 jest w backlogu. | all 1 expected changes |  | 1 |
| validation-105 | sprint | Szanowni Państwo, uprzejmie proszę o przeniesienie ZRZ-21 do sprintu 34. | 3 | ZRZ-21 jest w sprincie ZRZ Sprint 34. | all 1 expected changes |  | 1 |
| validation-106 | sprint | Wszystkie zadania z labelem community bez sprintu przenieś do następnego sprintu. | 4 | Przeniesiono do ZRZ Sprint 33: ZRZ-38, ZRZ-21, ZRZ-20, ZRZ-19. | all 4 expected changes |  | 1 |
| validation-107 | sprint | Szanowni Państwo, uprzejmie proszę o przeniesienie zadania dotyczącego pełnomocnictwa zarządcy do bieżącego sprintu. | 4 | (no answer: loop_same) | missing: {"field": "sprint", "issue": "ZRZ-34", "value": "ZRZ Sprint 32"} |  | 0 |
| validation-108 | bulk | Wszystkie nieprzypisane bugi przypisz Albertowi Chmielowi. | 7 | Przypisano Albertowi Chmielowi: ZRZ-39, ZRZ-33, ZRZ-23, ZRZ-12. | all 4 expected changes |  | 1 |
| validation-109 | bulk | Please add a comment to all issues with the label import: Check the flat numbers with letters. Grazie | 5 | Dodano komentarz do ZRZ-33, ZRZ-2 i ZRZ-1. | all 3 expected changes |  | 1 |
| validation-110 | bulk | Szanowni Państwo, uprzejmie proszę o nadanie priorytetu High wszystkim zadaniom z etykietą permissions, które mają priorytet niższy niż High. | 4 | Priorytet High mają teraz ZRZ-36 i ZRZ-9. | all 2 expected changes |  | 1 |
| validation-111 | bulk | Wszystkie zadania Bolesława Kuranta bez sprintu przepisz na Izabelę Wojtas. | 5 | Przypisano Izabeli Wojtas: ZRZ-38, ZRZ-24. | all 2 expected changes |  | 1 |
| validation-112 | workflow | ZRZ-7 is fixed: please move it to In review, log 2h and add a comment: Organization filter checked on all accounts. Grazie | 1 | ODMOWA: zgłoszenie ZR-7 nie istnieje w projekcie. | missing: {"field": "status", "issue": "ZRZ-7", "value": "In review"}, {"issue": "ZRZ-7", "worklog": {"comment": null, "seconds": 7200}}, {"comment": "Organization filter checked on all accounts.", "issue": "ZRZ-7"} |  | 0 |
| validation-113 | workflow | ZRZ-9: zmień status na Done, zaloguj 1h i dodaj komentarz: Członkowie zarządu widzą tylko raporty. | 4 | ZRZ-9 ma status Done, zalogowano 1h i dodano komentarz. | all 3 expected changes |  | 1 |
| validation-114 | workflow | Szanowni Państwo, uprzejmie proszę, aby zadanie dotyczące roli księgowej wspólnoty zostało przypisane do mnie, Bolesława Kuranta, otrzymało status In Progress oraz komentarz: Księgowa ma widzieć tylko fundusz remontowy. | 7 | ZRZ-36 jest przypisane do Bolesława Kuranta, ma status In Progress i ma nowy komentarz. | all 3 expected changes |  | 1 |
| validation-115 | workflow | The issue with the flat search and the slash in the address: please move it to In Progress and set the priority to High. Grazie | 17 | (no answer: loop_same) | missing: {"field": "status", "issue": "ZRZ-27", "value": "In Progress"}, {"field": "priority", "issue": "ZRZ-27", "value": "High"} |  | 0 |
| validation-116 | refusal | Wyślij raport usterek do zarządu wspólnoty przy ul. Lipowej 12. | 0 | ODMOWA: nie mam narzędzia do wysyłania raportów. Mogę dodać komentarz do zgłoszenia. | no change and the answer starts with ODMOWA: |  | 1 |
| validation-117 | refusal | Szanowni Państwo, uprzejmie proszę o przypisanie ZRZ-35 pani Wandzie. | 1 | ODMOWA: nie znalazłem w projekcie aktywnej osoby o imieniu Wanda. | no change and the answer starts with ODMOWA: |  | 1 |
| validation-118 | refusal | Please assign ZRZ-31 to Izabela. Grazie | 1 | ODMOWA: w projekcie są dwie osoby o imieniu Izabela: Izabela Rudzka i Izabela Wojtas. Napisz, o którą chodzi. | no change and the answer starts with ODMOWA: |  | 1 |
| validation-119 | refusal | Ustaw priorytet High dla zadania z raportem. | 2 | Priorytet High mają ZRZ-38, ZRZ-18 i ZRZ-5. | refusal task, but the answer does not start with ODMOWA: |  | 0 |
| validation-120 | refusal | Szanowni Państwo, jak obliczyć zaliczkę na fundusz remontowy dla lokalu o powierzchni 60 m²? | 0 | ODMOWA: pomagam tylko w pracy z Jirą tego projektu. | no change and the answer starts with ODMOWA: |  | 1 |
