# Test set bgt

The BGT|IMGeo evaluation questions from the workshop of 11 November 2026, consolidated on 29 November 2026 and checked by the subject matter expert. Each sample asks one question as a bronhouder, ontwikkelaar or afnemer would ask it, in Dutch, with no request for a format. Every question names the BGT, as a user does when they ask about it: without it an agent has to guess the standard, as dsfl-18 and dsfl-19 showed. Ten questions got "BGT" added to the workshop wording for that reason.

Each sample asks its question first and, once the agent has answered, asks for the answer as a JSON object with fixed keys (`format`), as the paving questions of `dsfl` do. The rule `fields` compares the keys with the golden answer of the expert, which `expected.json` also quotes in its `note` with the key points. A key the agent did not answer in its prose gets null. For a list field, `grounded_fields` checks that the agent named each value before the request for the format; a true or false value cannot be checked that way.

The keys are a translation of the expert's key points into values, made when the set was built. The samples have `status: draft` until the expert has checked that translation; the questions and answers themselves are checked.

Not every workshop question is in the set yet, and their ids are kept free:

- 2b, 3d, 4c, 5c, 7a, 7b and 8a (`bgt-06`, `bgt-11`, `bgt-14`, `bgt-17`, `bgt-20`, `bgt-21`, `bgt-23`) have a checklist or ambiguity answer: what makes an answer right is its reasoning, which needs a reader to grade. They wait until the team chooses how to grade them.
- 9a and 9b (`bgt-25`, `bgt-26`) ask about a data fragment, and the fragment, its format and the validator are not chosen.

Each sample has the workshop number in `metadata.exploration_question`, and the persona and the theme as tags, such as `bronhouder` and `thema-4`, which `--tags` selects by.

| Sample | Workshop | Persona | Question |
| --- | --- | --- | --- |
| `bgt-01` | 1a-1 | bronhouder | Kan ik een object dat nog in planning is in de BGT opnemen? |
| `bgt-02` | 1a-2 | bronhouder | Is het verplicht om een object dat nog in planning is in de BGT op te nemen? |
| `bgt-03` | 1b | ontwikkelaar | Welke waarden moet mijn software verplicht toestaan voor het fysiek voorkomen van een wegdeel in de BGT? |
| `bgt-04` | 1c | afnemer | Welke attributen heeft elk BGT-object, ongeacht het type? |
| `bgt-05` | 2a | bronhouder | Een betonnen muur houdt de grond van een hoger gelegen tuin tegen; het hoogteverschil is een meter. Is dat in de BGT een Scheiding van het type muur? |
| `bgt-07` | 2c | afnemer | Hoe heet een trambaan in de BGT? |
| `bgt-08` | 3a | bronhouder | Op een weg is een strook te zien, door een streep afgezet, waarin een wit fietssymbool staat. Is dat een verplicht fietspad in de BGT? |
| `bgt-09` | 3b | bronhouder | Een oprijlaan naar een boerderij is 20 meter lang. Is dat een verplichte inrit in de BGT? |
| `bgt-10` | 3c | bronhouder | In een voetpad ligt een boomspiegel van 4 m². Moet ik die in de BGT apart inwinnen? |
| `bgt-12` | 4a | bronhouder | Een fietspad gaat over een sloot via een brug zonder voeg. Welke relatieve hoogteligging krijgt het fietspad op de brug in de BGT? |
| `bgt-13` | 4b | bronhouder | Een autoweg gaat via een viaduct zonder voeg over een lokale weg. Welke relatieve hoogteligging krijgt de autoweg op het viaduct in de BGT? |
| `bgt-15` | 5a | ontwikkelaar | De geometrie van een wegdeel in de BGT wijzigt, verder niets. Moet mijn software een nieuw object-ID uitgeven? |
| `bgt-16` | 5b | ontwikkelaar | Ik bouw het berichtenverkeer met de Landelijke Voorziening BGT. In welke tijdzone moet het tijdstip van een bericht staan? |
| `bgt-18` | 6a | bronhouder | Binnen hoeveel maanden moet een nieuw viaduct in de BGT staan? |
| `bgt-19` | 6b | bronhouder | Wie is in de BGT bronhouder van een steiger? |
| `bgt-22` | 7c | bronhouder | Een kantoor steekt vanaf de eerste verdieping 3 meter uit over de stoep. Wat ligt er in de BGT onder die overbouw? |
| `bgt-24` | 8b | bronhouder | Kan ik in de BGT "rotonde" als functie van een wegdeel opgeven? |
| `bgt-27` | 10a | afnemer | Welke versie van de standaard BGT/IMGeo is actueel? |
