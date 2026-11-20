# Recipe Graph POC

Turn a structured CMC recipe spreadsheet into an RDF knowledge graph and an
interactive HTML visualisation, aligned with the updated Pharmaceutical Process /
CMC Process Ontology.

```
   input/recipe.csv ──▶ recipe_csv_to_nt.py ──▶ output/recipe-knowledge-graph.nt ──┐
                                                                                    ├─▶ recipe_visualizer.py ─▶ output/recipe_visualization.html
   input/PharmaceuticalProcess-Merged.rdf ──────────────────────────────────────────┘
```

## Folder layout

```
Recipe Graph POC_New/
├─ input/
│  ├─ recipe.csv                        # the structured recipe (one row per action line)
│  └─ PharmaceuticalProcess-Merged.rdf  # the CMC Process Ontology (classes + properties)
├─ output/                              # generated (.nt and .html)
├─ recipe_csv_to_nt.py                  # step 1: CSV  -> N-Triples
├─ recipe_visualizer.py                 # step 2: N-Triples + ontology -> HTML
├─ requirements.txt                     # Python dependencies (rdflib)
└─ README.md
```

## Prerequisites

* Python 3.9+
* Install the dependencies (just `rdflib`; everything else is standard library):

  ```bash
  py -m pip install -r requirements.txt
  ```

## Run

From this folder, run the two scripts in order:

```bash
# 1) CSV -> N-Triples
py recipe_csv_to_nt.py input/recipe.csv -o output/recipe-knowledge-graph.nt

# 2) N-Triples + ontology -> HTML  (opens in your browser automatically)
py recipe_visualizer.py input/PharmaceuticalProcess-Merged.rdf output/recipe-knowledge-graph.nt -o output/recipe_visualization.html
```

(`py` is the Windows Python launcher. On macOS/Linux use `python3` instead.)

Options:
* `recipe_csv_to_nt.py --recipe-class Recipe` — type the recipe root as `Recipe` instead of the default `MasterRecipe`.
* `recipe_visualizer.py --no-open` — generate the HTML without launching the browser.

## The CSV

One row per recipe **action line**. Key columns:

| Column | Purpose |
| --- | --- |
| `Recipe Label` | recipe name (root node) |
| `Stage / Operation / Action Number` | **dotted** hierarchical number — `1`, `1.1`, `1.1.1`. Drives both the generated IRIs and the ordering. |
| `Process Stage/Operation/Action Ontology Term` + `... IRI` | controlled-list class label + its ontology IRI (sets `rdf:type`) |
| `Parameter Ontology Term` + `... IRI` | parameter for the action |
| `Attribute Ontology Term` + `... IRI` | quality / attribute for the action |
| `Upper / Lower Limit Value`, `Setpoint Value`, `Unit Label`, `Unit IRI` | the value expression for the parameter/attribute |
| `process intent`, `description` | free-text notes attached to the action |

Notes:
* IRIs are **generated** by the converter from the dotted numbers (number-before-term),
  e.g. `…/stage/1/Synthesis/operation/1.1/Equipment_Preparation/action/1.1.1/Confirming`.
  The legacy `Instance IRI` and `Next *` columns are **not** read.
* Column A (`Corresponding line…`) is a human reference and is ignored.
* Units display from `Unit Label`; if that is blank, a symbol is derived from `Unit IRI`
  (`DEG_C→°C`, `PERCENT_RH→%RH`, `HR→h`, …). If both are blank, no unit is shown.
* Excel exports (UTF-8, UTF-8-BOM, or Windows-1252) are all handled automatically.

## Graph model (planned recipe-specification layer)

* `recipe  --has continuant part-->  stage  --…-->  operation  --…-->  action` (BFO_0000110)
* each recipe element is a **plan specification** typed `RecipeProcessStage / …Operation / …Action`,
  and **`prescribes`** a separate **planned-process** instance typed by the controlled-list class
  (e.g. the recipe action *Confirming* `prescribes` a process typed `Confirming`). The process
  instances live under the parallel `http://example.org/process/…` path.
* sibling ordering via **`prescribedToPrecede`**, derived from the numbering
  (stages by Stage №, operations by Operation №, actions by Action №)
* `action --has continuant part--> ProcessParameterSpecification / QualityAttributeSpecification`
* `spec --is about--> parameter / quality individual` (typed by the controlled-list IRI)
* `spec --has value expression at all times--> value expression`
  * range:    `ProvenAcceptableRangeValueExpression` + `has upper/lower limit expression value`
  * setpoint: `SetpointValueExpression` + `has simple expression value`
  * both carry `qudt:hasUnit`

## The visualisation

* Nodes are coloured/categorised by recipe-element **type**; everything is shown using
  `rdfs:label` only (nodes **and** edge predicates).
* Parameter/attribute **values are folded onto the spec node** for readability
  (the full value expressions remain in the `.nt`).
* Controls: **Stage → Operation** cascading filters, **Hierarchical view**, **Force layout**,
  **Fit**, **Toggle classes**, **Toggle specs & values**. Drag nodes, scroll to zoom, drag canvas to pan.

> Requires internet on first open (loads the vis-network library from a CDN).
