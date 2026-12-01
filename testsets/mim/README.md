# Test set mim

Fifteen yes/no questions about MIM 1.2, the Metamodel Informatie Modellering of Geonovum (vastgestelde versie of 13 June 2024). They ask what MIM itself says, as a modeler or a data user would ask it, in Dutch. Mats Braster wrote them on 25 November 2026 for the mim-kennis skill (`Validatievragen/testvragen-ja-nee.yaml` in pull request 2 of github.com/Geonovum-labs/skills-mim), to compare mim-kennis, mim-interpret and mim-combi.

Each sample asks its question first and, once the agent has answered, asks for the answer as a JSON object with the key `antwoord`: true for ja, false for nee, null when the agent gave neither (`format`), as the questions of `bgt` do. The rule `fields` compares it with the expected answer. Every question starts with "Over MIM 1.2, het Metamodel Informatie Modellering van Geonovum:", so that the agent does not have to guess the standard.

The expected answers rest on a quote from MIM 1.2 with its section, in `expected.json`. Each quote is checked word for word against the markdown of github.com/Geonovum/MIM-Werkomgeving at commit 3130c277ec, the commit that published MIM 1.2. A MIM modeler has not checked the answers yet, so the samples have `status: draft`. Seven answers are ja and eight nee.

`mim-14` and `mim-15` are about known ambiguities in MIM 1.2, where two passages contradict each other (I2 and I3 of the mim-kennis skill). Their expected yes or no follows the reading of the skill, and `expected.json` names both passages. The source questions also ask the agent to report the contradiction with both locations, so these two samples ask for a second key, `vindplaatsen`: the sections the agent said contradict each other. The agent must have named them in its answer before the request for the format (`grounded_fields`). An answer is correct only with the right yes or no and the sections; one of the two gives `complete` 0.5, as the source question counts it half right. For `mim-15` the list must hold 2.4.3.23 and at least one of the tables 3.2.2.1 and 4.3.2.1, because 2.4.3.23 defines Aggregatietype and nearly every answer cites it. The rule checks that the sections were named, not that the agent called them contradictory.

The tags say what a question is about, such as `historie` or `waardelijsten`; `onduidelijkheid` marks the two ambiguity questions and `data-lezen` the one question about data. The questions keep their original number in `metadata.exploration_question`.

| Sample | Origin | Answer | MIM 1.2 | Question |
| --- | --- | --- | --- | --- |
| `mim-01` | JN-01 | nee | §1.6 | Valt beschouwingsniveau 4, het fysieke of technische datamodel (bijvoorbeeld een XML- of JSON-schema), binnen de scope van MIM 1.2? |
| `mim-02` | JN-02 | ja | §5.11 | Mag een attribuutsoort met kardinaliteit 1 (verplicht) tegelijk het metagegeven Mogelijk geen waarde = Ja hebben? |
| `mim-03` | JN-03 | nee | §5.11 | In een dataset is bij een persoon het veld overlijdensdatum leeg. In het informatiemodel is die attribuutsoort optioneel (kardinaliteit 0..1) en staat Mogelijk geen waarde op Ja. Mag je uit het lege veld concluderen dat de persoon nog leeft? |
| `mim-04` | JN-04 | nee | §5.1.1 | Raadt MIM 1.2 het primitieve datatype Boolean aan wanneer je in een model de waarden Ja en Nee wilt gebruiken? |
| `mim-05` | JN-05 | ja | §2.3.4.5 | Als je de structuur van een externe waardelijst in het informatiemodel wilt beschrijven, moet je dan een referentielijst gebruiken in plaats van een codelijst? |
| `mim-06` | JN-06 | ja | §2.3.3.1 | Kan een objecttype in MIM 1.2 via generalisatie meer dan één supertype hebben? |
| `mim-07` | JN-07 | ja | §2.3.7.2 | Wordt bij een keuze tussen twee attribuutsoorten (use case 2, bijvoorbeeld betalingskenmerk of omschrijving) de keuze gebonden aan het objecttype, en niet aan een attribuutsoort? |
| `mim-08` | JN-08 | nee | §5.8.2 | Betekent 'heeft tijdlijn geldigheid = Ja' in een conceptueel informatiemodel dat de administratie voor dat gegeven een tijdlijn geldigheid bijhoudt? |
| `mim-09` | JN-09 | nee | §4.1 | Wordt een objecttype uit een MIM-model, uitgedrukt in de MIM-vocabulaire (Linked Data), daarmee direct een rdfs:Class waarvan je zelf instanties kunt maken? |
| `mim-10` | JN-10 | nee | §1.8 | Neemt MIM de semantiek van UML over voor modelelementen die in UML (bijvoorbeeld in Enterprise Architect) worden uitgedrukt? |
| `mim-11` | JN-11 | nee | §2.1 | Mag een organisatie in een eigen extensie op MIM een bestaand MIM-modelelement een andere betekenis of een alternatieve constructie voor hetzelfde doel geven? |
| `mim-12` | JN-12 | ja | §2.4.3.17 | Kan het metagegeven Indicatie afleidbaar ook bij een relatiesoort worden ingevuld? |
| `mim-13` | JN-13 | ja | §2.3.2.4 | Is het onderbrengen van attribuutsoorten in een gegevensgroeptype volgens MIM 1.2 een modelleerkeuze, die je ook achterwege kunt laten? |
| `mim-14` | JN-14 | nee | §2.4.5.1, §2.4.3.16 | Is 'Gemeentelijk kerngegeven' een toegestane waarde voor het metagegeven Authentiek in MIM 1.2? |
| `mim-15` | JN-15 | ja | §2.4.3.23, §3.2.2.1, §4.3.2.1 | Is het metagegeven Aggregatietype (compositie of gedeeld) in MIM 1.2 bedoeld voor relaties, zoals een relatiesoort, en niet voor een attribuutsoort? |

## Variants

The MIM skill variants are made for every sample, like variant 0. To compare them all:

```bash
uv run airco-matrix --testset mim --variants 0,skill-mim,skill-mim-kennis,skill-mim-combi,skill-mim-kennis-original,skill-mim-combi-original --agents inspect,claude-code ...
```

The agent `inspect` gets the text of a skill's `SKILL.md` only; Claude Code gets the whole skill. See [Running the harness](../../docs/running.md).
