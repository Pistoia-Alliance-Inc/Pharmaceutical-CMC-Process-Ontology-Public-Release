# SKOS Vocabulary Builder

A small Python utility that converts a merged CMC ontology into a SKOS controlled vocabulary in Turtle format. Each "leaf" subclass (a class with no further named subclasses) of three target parents — identified by `rdfs:label` rather than by hard-coded IRI — becomes a `skos:Concept` under the appropriate `skos:ConceptScheme`.

Each new concept is minted with a fresh sequential IRI in the
`https://spec.pistoiaalliance.org/cmc/vocabulary/` namespace and linked back to its source class via `skos:exactMatch`, so the vocabulary stays decoupled from the upstream class IRIs while remaining traceable to them.

The three schemes produced:

| Parent class `rdfs:label` | Output concept scheme              |
| ------------------------- | ---------------------------------- |
| `Planned Process`         | `vocab:PharmaceuticalProcessScheme` |
| `Process Parameter`       | `vocab:ProcessParameterScheme`     |
| `Quality`                 | `vocab:QualityScheme`              |

The output file also declares an `owl:Ontology` at
`https://spec.pistoiaalliance.org/cmc/vocabulary/PharmaceuticalProcess` with a `dcterms:title` of *"Chemistry, Manufacturing, and Controls Pharmaceutical Process Controlled Vocabulary"*.

## What's in the zip

| File                    | Purpose                                                                 |
| ----------------------- | ----------------------------------------------------------------------- |
| `build_vocabulary.py`   | The script.                                                             |
| `CMCVocabulary.ttl`     | Example output produced from the merged ontology, included as reference.|
| `README.md`             | This file.                                                              |

The example `.ttl` file is plain text — open it in any editor or RDF tool to see what the script produces without having to run anything yourself.

## Prerequisites

- **Python 3.8 or later** — check with `python3 --version`. If it's missing, install from [python.org](https://www.python.org/downloads/).
- **pip** — bundled with Python on most systems.
- **rdflib** — the script's only third-party dependency. Installation is covered below.

## Setup

### 1. Unzip the package

```bash
unzip skos-vocabulary-builder.zip
cd skos-vocabulary-builder
```

### 2. (Recommended) Create a virtual environment

This keeps `rdflib` isolated from your system Python. Skip if you don't mind a global install.

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

**Windows (PowerShell):**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### 3. Install rdflib

```bash
pip install rdflib
```

## Running the script

The script takes one required argument — the path to the merged ontology file (`.rdf`, `.ttl`, `.owl`, etc.) — and writes a single Turtle file.

### Basic usage

```bash
python build_vocabulary.py MergedOntologies.rdf
```

Expected console output:

```
Wrote 154 skos:Concepts (925 triples) to CMCVocabulary.ttl
  Pharmaceutical Process    81
  Process Parameter         22
  Quality                   51
```

(Exact counts will match whatever is in the supplied ontology — the example above is what the included `MergedOntologies.rdf` produces.)

### Custom output location

Use `-o` (or `--output`) to write somewhere other than the current directory:

```bash
python build_vocabulary.py MergedOntologies.rdf -o /tmp/my-vocab.ttl
python build_vocabulary.py MergedOntologies.rdf -o ~/vocabularies/cmc.ttl
```

### Show help

```bash
python build_vocabulary.py --help
```

## How the queries work

The script runs one SPARQL `CONSTRUCT` query with three `UNION` branches — one per scheme. Each branch:

1. Locates the parent class by case-insensitive `rdfs:label` match (e.g. `LCASE(STR(?lbl)) = "planned process"`). Looking up by label rather than by hard-coded IRI means the script keeps working even if the underlying ontology IRIs change.
2. Walks `rdfs:subClassOf+` transitively to collect every named descendant.
3. Filters out non-leaves with `FILTER NOT EXISTS { ?sub rdfs:subClassOf ?leaf ... }`. The `isIRI` guard inside that filter ensures anonymous OWL restrictions don't count as "real" subclasses for the purpose of leaf detection.
4. Pulls `rdfs:label`, `skos:prefLabel`, and `skos:definition` through `OPTIONAL` clauses so leaves aren't dropped when an annotation is missing.
5. Drops anything in an excluded subtree (see below).

### Excluded subtrees

Some upstream classes describe specific occurrences of recipe steps rather than the recipe steps themselves, and shouldn't show up in a controlled vocabulary of process *types*. The script keeps a configurable allowlist near the top of `build_vocabulary.py`:

```python
EXCLUDED_SUBTREES = [
    "https://spec.industrialontologies.org/ontology/construct/RecipeProcessElementOccurrence",
]
```

Each entry is treated as the root of a subtree to drop — the class itself plus every descendant via `rdfs:subClassOf*`. By default this removes `RecipeProcessActionOccurrence`, `RecipeProcessOperationOccurrence`, `RecipeProcessStageOccurrence`, and `RecipeProcessOccurrence` from the Pharmaceutical Process scheme. To exclude additional subtrees, add their IRIs to the list.

The CONSTRUCT initially produces a graph keyed by the original class IRIs. The script then post-processes that graph in Python:

* The leaves are sorted by their original IRI string (deterministic ordering).
* Each is assigned a sequential 6-digit number, producing minted IRIs like `https://spec.pistoiaalliance.org/cmc/vocabulary/000001`, `…/000002`, and so on.
* Every triple about a leaf is re-emitted with the new IRI as the subject.
* A single `skos:exactMatch` triple is added linking the new concept back to its source class.

The sort-then-number step means **repeated runs on the same input produce the same IDs**. If the input ontology changes (a new leaf appears, an existing one is removed), IDs assigned to existing concepts may shift, because there's no persistent IRI-to-ID mapping kept between runs. If long-term ID stability becomes important, a follow-up enhancement would be to read an existing output file and reuse already-assigned IDs.

## What the output looks like

`CMCVocabulary.ttl` contains the ontology header, the three `skos:ConceptScheme` declarations, and one `skos:Concept` per leaf. Example fragments:

```turtle
@prefix dcterms: <http://purl.org/dc/terms/> .
@prefix owl:     <http://www.w3.org/2002/07/owl#> .
@prefix rdfs:    <http://www.w3.org/2000/01/rdf-schema#> .
@prefix skos:    <http://www.w3.org/2004/02/skos/core#> .
@prefix vocab:   <https://spec.pistoiaalliance.org/cmc/vocabulary/> .

vocab:PharmaceuticalProcess a owl:Ontology ;
    dcterms:title "Chemistry, Manufacturing, and Controls Pharmaceutical Process Controlled Vocabulary"@en .

vocab:PharmaceuticalProcessScheme a skos:ConceptScheme ;
    rdfs:label     "Pharmaceutical Process"@en ;
    skos:prefLabel "Pharmaceutical Process"@en ;
    rdfs:comment   "Controlled vocabulary for pharmaceutical processes that can be referenced in a development or manufacturing recipe, aligned to the CMC Process Ontology."@en .

vocab:000001 a skos:Concept ;
    rdfs:label      "Recording" ;
    skos:prefLabel  "Recording" ;
    skos:definition "The process of copying the information in a signal into a persistent information bearer. [Allotrope]" ;
    skos:exactMatch <http://purl.allotrope.org/ontologies/process#AFP_0003325> ;
    skos:inScheme   vocab:PharmaceuticalProcessScheme .
```

## Troubleshooting

**`ModuleNotFoundError: No module named 'rdflib'`** — install it: `pip install rdflib`. If you're using a virtual environment, make sure it's activated first (you should see `(.venv)` in your prompt).

**`pip: command not found`** — try `python3 -m pip install rdflib` instead.

**`python: command not found`** — try `python3` everywhere. On some systems the unversioned `python` command isn't available.

**`Warning: no concepts were generated`** — the script ran but didn't find any of the three parent classes. Confirm the input ontology has classes with `rdfs:label` values of "Planned Process", "Process Parameter", and "Quality" (matching is case-insensitive).

**`error: externally-managed-environment`** — your system Python is locked down (common on recent macOS and Linux). Use a virtual environment (step 2 above) — that resolves it cleanly.

## Deactivating the virtual environment

When you're done, exit the venv with:

```bash
deactivate
```
