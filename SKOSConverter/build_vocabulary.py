#!/usr/bin/env python3
"""
build_vocabulary.py

Generate a SKOS controlled vocabulary from a merged CMC ontology file.

For each of three parent classes — identified by rdfs:label rather than by
hard-coded IRI — the script finds every named subclass that has no named
subclasses of its own and emits a freshly-minted skos:Concept under the
appropriate skos:ConceptScheme:

    rdfs:label "Planned Process"    -> vocab:PharmaceuticalProcessScheme
    rdfs:label "Process Parameter"  -> vocab:ProcessParameterScheme
    rdfs:label "Quality"            -> vocab:QualityScheme

Each new concept has:
  * A newly-minted IRI of the form
        https://spec.pistoiaalliance.org/cmc/vocabulary/NNNNNN
    where NNNNNN is a six-digit sequential integer (000001, 000002, ...).
  * A skos:exactMatch annotation pointing to the original owl:Class IRI.
  * rdfs:label, skos:prefLabel, and skos:definition carried over from the
    source class where present.

The output file also declares an owl:Ontology at
    https://spec.pistoiaalliance.org/cmc/vocabulary/PharmaceuticalProcess
with a dcterms:title.

Concept IDs are deterministic for a given input: the leaves are sorted by
their original IRI before numbering, so running the script twice on the same
file produces the same IDs. If the input ontology changes, IDs assigned to
existing concepts may shift; this script does not maintain a persistent
IRI-to-ID mapping across runs.

Usage:
    python build_vocabulary.py <path-to-ontology> [-o OUTPUT]

Examples:
    python build_vocabulary.py MergedOntologies.rdf
    python build_vocabulary.py MergedOntologies.rdf -o /tmp/Vocab.ttl
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

try:
    import rdflib
    from rdflib import Namespace, URIRef, Literal, RDF, RDFS, OWL
except ImportError:
    sys.exit("This script requires rdflib. Install it with: pip install rdflib")


DEFAULT_OUTPUT = "CMCVocabulary.ttl"

# All minted IRIs (concepts, schemes, the ontology itself) live under this namespace.
VOCAB    = Namespace("https://spec.pistoiaalliance.org/cmc/vocabulary/")
SKOS     = Namespace("http://www.w3.org/2004/02/skos/core#")
DCTERMS  = Namespace("http://purl.org/dc/terms/")

ONTOLOGY_IRI   = URIRef(VOCAB + "PharmaceuticalProcess")
ONTOLOGY_TITLE = (
    "Chemistry, Manufacturing, and Controls Pharmaceutical Process "
    "Controlled Vocabulary"
)

SCHEME_PHARM_PROCESS = URIRef(VOCAB + "PharmaceuticalProcessScheme")
SCHEME_PROCESS_PARAM = URIRef(VOCAB + "ProcessParameterScheme")
SCHEME_QUALITY       = URIRef(VOCAB + "QualityScheme")

PHARM_PROCESS_COMMENT = (
    "Controlled vocabulary for pharmaceutical processes that can be "
    "referenced in a development or manufacturing recipe, aligned to "
    "the CMC Process Ontology."
)

# Classes (and their entire subtrees) that should never appear as concepts.
# Each entry is a full IRI; the query excludes the class itself plus any
# descendant via rdfs:subClassOf*.
EXCLUDED_SUBTREES = [
    "https://spec.industrialontologies.org/ontology/construct/RecipeProcessElementOccurrence",
]

# Parents located by case-insensitive rdfs:label match so the script keeps
# working if the underlying ontology IRIs change.
def _build_construct_query(excluded_subtrees: list[str]) -> str:
    """Assemble the CONSTRUCT query, injecting FILTER NOT EXISTS clauses for
    any class whose entire subtree should be excluded from the output."""
    if excluded_subtrees:
        exclusions = "\n".join(
            f"    FILTER NOT EXISTS {{ ?LEAF rdfs:subClassOf* <{iri}> }}"
            for iri in excluded_subtrees
        )
    else:
        exclusions = ""

    return f"""
PREFIX rdf:   <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX rdfs:  <http://www.w3.org/2000/01/rdf-schema#>
PREFIX owl:   <http://www.w3.org/2002/07/owl#>
PREFIX skos:  <http://www.w3.org/2004/02/skos/core#>
PREFIX vocab: <https://spec.pistoiaalliance.org/cmc/vocabulary/>

CONSTRUCT {{
  vocab:PharmaceuticalProcessScheme a skos:ConceptScheme ;
      rdfs:label "Pharmaceutical Process"@en ;
      skos:prefLabel "Pharmaceutical Process"@en .
  vocab:ProcessParameterScheme a skos:ConceptScheme ;
      rdfs:label "Process Parameter"@en ;
      skos:prefLabel "Process Parameter"@en .
  vocab:QualityScheme a skos:ConceptScheme ;
      rdfs:label "Quality"@en ;
      skos:prefLabel "Quality"@en .

  ?ppLeaf a skos:Concept ;
      skos:inScheme vocab:PharmaceuticalProcessScheme ;
      rdfs:label ?ppLabel ;
      skos:prefLabel ?ppPref ;
      skos:definition ?ppDef .
  ?prLeaf a skos:Concept ;
      skos:inScheme vocab:ProcessParameterScheme ;
      rdfs:label ?prLabel ;
      skos:prefLabel ?prPref ;
      skos:definition ?prDef .
  ?qLeaf a skos:Concept ;
      skos:inScheme vocab:QualityScheme ;
      rdfs:label ?qLabel ;
      skos:prefLabel ?qPref ;
      skos:definition ?qDef .
}}
WHERE {{
  {{
    ?ppRoot a owl:Class ; rdfs:label ?ppRootLbl .
    FILTER(LCASE(STR(?ppRootLbl)) = "planned process")
    ?ppLeaf rdfs:subClassOf+ ?ppRoot .
    FILTER(isIRI(?ppLeaf))
    FILTER NOT EXISTS {{
      ?sub rdfs:subClassOf ?ppLeaf .
      FILTER(?sub != ?ppLeaf) FILTER(isIRI(?sub))
    }}
{exclusions.replace("?LEAF", "?ppLeaf")}
    OPTIONAL {{ ?ppLeaf rdfs:label      ?ppLabel }}
    OPTIONAL {{ ?ppLeaf skos:prefLabel  ?ppPref }}
    OPTIONAL {{ ?ppLeaf skos:definition ?ppDef }}
  }}
  UNION
  {{
    ?prRoot a owl:Class ; rdfs:label ?prRootLbl .
    FILTER(LCASE(STR(?prRootLbl)) = "process parameter")
    ?prLeaf rdfs:subClassOf+ ?prRoot .
    FILTER(isIRI(?prLeaf))
    FILTER NOT EXISTS {{
      ?sub rdfs:subClassOf ?prLeaf .
      FILTER(?sub != ?prLeaf) FILTER(isIRI(?sub))
    }}
{exclusions.replace("?LEAF", "?prLeaf")}
    OPTIONAL {{ ?prLeaf rdfs:label      ?prLabel }}
    OPTIONAL {{ ?prLeaf skos:prefLabel  ?prPref }}
    OPTIONAL {{ ?prLeaf skos:definition ?prDef }}
  }}
  UNION
  {{
    ?qRoot a owl:Class ; rdfs:label ?qRootLbl .
    FILTER(LCASE(STR(?qRootLbl)) = "quality")
    ?qLeaf rdfs:subClassOf+ ?qRoot .
    FILTER(isIRI(?qLeaf))
    FILTER NOT EXISTS {{
      ?sub rdfs:subClassOf ?qLeaf .
      FILTER(?sub != ?qLeaf) FILTER(isIRI(?sub))
    }}
{exclusions.replace("?LEAF", "?qLeaf")}
    OPTIONAL {{ ?qLeaf rdfs:label      ?qLabel }}
    OPTIONAL {{ ?qLeaf skos:prefLabel  ?qPref }}
    OPTIONAL {{ ?qLeaf skos:definition ?qDef }}
  }}
}}
"""


CONSTRUCT_QUERY = _build_construct_query(EXCLUDED_SUBTREES)


def build_vocabulary(ontology_path: Path, output_path: Path) -> tuple[int, dict[URIRef, int]]:
    """Load the ontology, extract leaves, mint new IRIs, serialize.

    Returns (triple_count, {scheme_iri: concept_count}).
    """
    # 1. Load source
    src = rdflib.Graph()
    fmt = rdflib.util.guess_format(str(ontology_path)) or "xml"
    src.parse(str(ontology_path), format=fmt)

    # 2. Run CONSTRUCT to gather leaves keyed by original IRI
    intermediate = src.query(CONSTRUCT_QUERY).graph

    # 3. Build the output graph from scratch so we control everything in it
    out = rdflib.Graph()

    # Ontology header
    out.add((ONTOLOGY_IRI, RDF.type, OWL.Ontology))
    out.add((ONTOLOGY_IRI, DCTERMS.title, Literal(ONTOLOGY_TITLE, lang="en")))

    # Concept-scheme declarations (copied from intermediate, plus a comment
    # on the Pharm Process scheme)
    scheme_iris = [SCHEME_PHARM_PROCESS, SCHEME_PROCESS_PARAM, SCHEME_QUALITY]
    for scheme in scheme_iris:
        for p, o in intermediate.predicate_objects(scheme):
            out.add((scheme, p, o))
    out.add((SCHEME_PHARM_PROCESS, RDFS.comment,
             Literal(PHARM_PROCESS_COMMENT, lang="en")))

    # Mint new IRIs for each concept. Sort by original IRI to give
    # deterministic, reproducible numbering for a given input.
    original_iris = sorted(
        set(intermediate.subjects(RDF.type, SKOS.Concept)),
        key=str,
    )

    counts: dict[URIRef, int] = {s: 0 for s in scheme_iris}

    for i, old_iri in enumerate(original_iris, start=1):
        new_iri = URIRef(f"{VOCAB}{i:06d}")

        # Copy every triple from the intermediate, with the original IRI
        # rewritten to the new minted IRI.
        for p, o in intermediate.predicate_objects(old_iri):
            out.add((new_iri, p, o))
            if p == SKOS.inScheme and o in counts:
                counts[o] += 1

        # Back-reference to the original class
        out.add((new_iri, SKOS.exactMatch, old_iri))

    # 4. Bind prefixes for a readable Turtle serialization
    out.bind("skos",    SKOS)
    out.bind("dcterms", DCTERMS)
    out.bind("owl",     OWL)
    out.bind("rdfs",    RDFS)
    out.bind("vocab",   VOCAB)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    out.serialize(destination=str(output_path), format="turtle")

    return len(out), counts


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Build a SKOS controlled vocabulary (.ttl) from a merged CMC "
            "ontology file. Mints sequential 6-digit IRIs under "
            "https://spec.pistoiaalliance.org/cmc/vocabulary/ and links each "
            "concept back to its source class via skos:exactMatch."
        )
    )
    parser.add_argument(
        "ontology",
        type=Path,
        help="Path to the source ontology file (e.g. MergedOntologies.rdf)",
    )
    parser.add_argument(
        "-o", "--output",
        type=Path,
        default=Path(DEFAULT_OUTPUT),
        help=f"Output Turtle file (default: ./{DEFAULT_OUTPUT})",
    )
    args = parser.parse_args(argv)

    if not args.ontology.is_file():
        print(f"Error: input file not found: {args.ontology}", file=sys.stderr)
        return 2

    try:
        triples, counts = build_vocabulary(args.ontology, args.output)
    except Exception as exc:
        print(f"Error building vocabulary: {exc}", file=sys.stderr)
        return 1

    total = sum(counts.values())
    if total == 0:
        print(
            "Warning: no concepts were generated. Check that the input "
            "contains classes labelled 'Planned Process', 'Process Parameter', "
            "and/or 'quality'.",
            file=sys.stderr,
        )

    print(f"Wrote {total} skos:Concepts ({triples} triples) to {args.output}")
    labels = {
        SCHEME_PHARM_PROCESS: "Pharmaceutical Process",
        SCHEME_PROCESS_PARAM: "Process Parameter",
        SCHEME_QUALITY:       "Quality",
    }
    for scheme, n in counts.items():
        print(f"  {labels[scheme]:<25} {n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
