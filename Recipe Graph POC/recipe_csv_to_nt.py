#!/usr/bin/env python3
"""
recipe_csv_to_nt.py  --  CMC Recipe CSV  ->  N-Triples (.nt)

Converts a structured recipe CSV (Stage / Operation / Action rows, each carrying
the controlled-list ontology Term + IRI, parameters, attributes, limits, units)
into RDF N-Triples aligned with the updated Pharmaceutical Process / CMC ontology
(PharmaceuticalProcess-Merged.rdf).

IRIs are GENERATED canonically from the recipe label + the dotted hierarchical
numbers (Stage / Operation / Action Number columns), number-before-term:

  recipe     http://example.org/recipe/RecipeA
  stage      .../recipe/RecipeA/stage/1/Synthesis
  operation  .../stage/1/Synthesis/operation/1.1/PrepareEquipment
  action     .../operation/1.1/PrepareEquipment/action/1.1.1/Confirm

The ordering flow (prescribedToPrecede) is DERIVED from the numbering:
  * stages ordered by Stage Number
  * operations within a stage ordered by Operation Number
  * actions within an operation ordered by Action Number
Consecutive siblings are linked with prescribedToPrecede.

The "Operation/Action Instance IRI" and "Next *" columns are NOT read.

Modelling (planned recipe-specification layer only -- no occurrences):
  recipe -has continuant part-> stage -...-> operation -...-> action   (BFO_0000110)
  action -has continuant part-> ProcParamSpec / QualityAttributeSpec
  spec   -is about-> parameter / quality individual (typed by the CSV ontology IRI)
  spec   -has value expression at all times-> value expression
  range value expr   : ProvenAcceptableRangeValueExpression + qudt:QuantityValue
                       has upper/lower limit expression value (xsd:decimal); qudt:hasUnit
  setpoint value expr: SetpointValueExpression + qudt:QuantityValue
                       has simple expression value (xsd:decimal); qudt:hasUnit

Usage:
  python recipe_csv_to_nt.py <input.csv> [-o output.nt] [--recipe-class MasterRecipe|Recipe]
"""

import argparse
import csv
import sys
from collections import defaultdict
from urllib.parse import quote

from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import RDF, RDFS, XSD

# --------------------------------------------------------------------------- #
# Namespaces / vocabulary (exact IRIs verified against PharmaceuticalProcess-Merged.rdf)
# --------------------------------------------------------------------------- #
IOF  = Namespace("https://spec.industrialontologies.org/ontology/construct/")
CMC  = Namespace("https://spec.pistoiaalliance.org/cmc/ontology/")
BFO  = Namespace("http://purl.obolibrary.org/obo/")
QUDT = Namespace("http://qudt.org/schema/qudt/")
EX   = Namespace("http://example.org/recipe/")

# classes
C_STAGE      = IOF.RecipeProcessStage
C_OPERATION  = IOF.RecipeProcessOperation
C_ACTION     = IOF.RecipeProcessAction
C_PARAM_SPEC = IOF.ProcessParameterSpecification
C_QUAL_SPEC  = IOF.QualityAttributeSpecification
C_RANGE_VE   = IOF.ProvenAcceptableRangeValueExpression
C_SETPT_VE   = IOF.SetpointValueExpression
C_QTY_VALUE  = QUDT.QuantityValue
RECIPE_CLASSES = {"MasterRecipe": IOF.MasterRecipe, "Recipe": IOF.Recipe}

# properties
P_HAS_PART    = BFO.BFO_0000110            # has continuant part at all times (parent -> child)
P_PRECEDE     = IOF.prescribedToPrecede
P_PRESCRIBES  = IOF.prescribes             # recipe element (plan spec) -> planned process
P_IS_ABOUT    = IOF.isAbout
P_HAS_VE      = IOF.hasValueExpressionAtAllTimes
P_SIMPLE_VAL  = IOF.hasSimpleExpressionValue
P_UPPER_VAL   = CMC.hasUpperLimitExpressionValue
P_LOWER_VAL   = CMC.hasLowerLimitExpressionValue
P_PROC_INTENT = CMC.CMC_1112203            # process intent (datatype)
P_HAS_UNIT    = QUDT.hasUnit


def seg(text):
    """Safe IRI path segment from a free-text term."""
    return quote(str(text).strip().replace(" ", "_"), safe="-_.")


def open_csv(path):
    """Open a CSV tolerant of Excel encodings (UTF-8 / UTF-8-BOM / Windows-1252)."""
    for enc in ("utf-8-sig", "cp1252"):
        try:
            fh = open(path, newline="", encoding=enc)
            fh.read(); fh.seek(0)
            return fh
        except UnicodeDecodeError:
            fh.close()
    return open(path, newline="", encoding="latin-1")


def get(row, *names):
    for n in names:
        if n in row and row[n] is not None and str(row[n]).strip():
            return str(row[n]).strip()
    return ""


def dotted(num, levels):
    """Return the dotted hierarchical number. Pass dotted values through; insert
    dots into legacy single-digit-per-level values (e.g. '111' -> '1.1.1')."""
    num = str(num).strip()
    if not num or "." in num:
        return num
    if num.isdigit() and len(num) == levels:
        return ".".join(num)
    return num


# common QUDT unit local names -> display symbol (fallback when Unit Label is blank)
QUDT_SYMBOLS = {
    "DEG_C": "°C", "DEG_F": "°F", "K": "K",
    "HR": "h", "MIN": "min", "SEC": "s", "DAY": "d",
    "PERCENT": "%", "PERCENT_RH": "%RH",
    "L": "L", "MilliL": "mL", "ML": "mL", "M3": "m³",
    "KiloGM": "kg", "KG": "kg", "GM": "g", "G": "g", "MilliGM": "mg",
    "REV-PER-MIN": "rpm", "RPM": "rpm",
    "BAR": "bar", "PA": "Pa", "KiloPA": "kPa",
    "MicroS-PER-CentiM": "µS/cm",
}


def unit_display(unit_lbl, unit_iri):
    """Prefer the Unit Label; otherwise derive a symbol from the Unit IRI."""
    if unit_lbl:
        return unit_lbl
    if unit_iri:
        loc = unit_iri.rstrip("/").split("/")[-1].split("#")[-1]
        return QUDT_SYMBOLS.get(loc, loc)
    return ""


def numkey(num):
    """Sort key from a dotted number ('1.10' -> (1, 10))."""
    try:
        return tuple(int(p) for p in str(num).split("."))
    except ValueError:
        return (str(num),)


def main():
    ap = argparse.ArgumentParser(description="Convert recipe CSV to N-Triples.")
    ap.add_argument("csv_path")
    ap.add_argument("-o", "--output", default="knowledge-graph.nt")
    ap.add_argument("--recipe-class", choices=list(RECIPE_CLASSES), default="MasterRecipe")
    args = ap.parse_args()

    g = Graph()
    g.bind("iof", IOF); g.bind("cmc", CMC); g.bind("obo", BFO)
    g.bind("qudt", QUDT); g.bind("rdfs", RDFS); g.bind("ex", EX)

    # Registries (keyed by generated IRI) so repeated rows collapse cleanly.
    stages = {}                       # iri -> num
    operations = {}                   # iri -> (num, stage_iri)
    actions = {}                      # iri -> (num, op_iri)
    stage_ops = defaultdict(set)      # stage_iri -> {op_iri}
    op_acts = defaultdict(set)        # op_iri  -> {action_iri}
    rows_read = 0

    fh = open_csv(args.csv_path)
    with fh:
        for row in csv.DictReader(fh):
            rows_read += 1

            recipe_lbl = get(row, "Recipe Label") or "Recipe"
            recipe = URIRef(f"{EX}{seg(recipe_lbl)}")
            g.add((recipe, RDF.type, RECIPE_CLASSES[args.recipe_class]))
            g.add((recipe, RDFS.label, Literal(recipe_lbl)))

            # ---- Stage ---------------------------------------------------- #
            stage_term = get(row, "Process Stage Ontology Term")
            stage_no = dotted(get(row, "Stage Number"), 1)
            stage = None
            if stage_term and stage_no:
                stage = URIRef(f"{EX}{seg(recipe_lbl)}/stage/{seg(stage_no)}/{seg(stage_term)}")
                _typed(g, stage, [C_STAGE], stage_term)
                g.add((recipe, P_HAS_PART, stage))
                prescribe_process(g, stage, _iri(get(row, "Process Stage Ontology IRI")), stage_term)
                stages[stage] = stage_no

            # ---- Operation ------------------------------------------------ #
            op_term = get(row, "Process Operation Ontology Term")
            op_no = dotted(get(row, "Operation Number"), 2)
            op = None
            if op_term and op_no and stage is not None:
                op = URIRef(f"{stage}/operation/{seg(op_no)}/{seg(op_term)}")
                _typed(g, op, [C_OPERATION], op_term)
                g.add((stage, P_HAS_PART, op))
                prescribe_process(g, op, _iri(get(row, "Process Operation Ontology IRI")), op_term)
                operations[op] = (op_no, stage)
                stage_ops[stage].add(op)

            # ---- Action --------------------------------------------------- #
            act_term = get(row, "Process Action Ontology Term")
            act_no = dotted(get(row, "Action Number"), 3)
            action = None
            if act_term and act_no and op is not None:
                action = URIRef(f"{op}/action/{seg(act_no)}/{seg(act_term)}")
                _typed(g, action, [C_ACTION], act_term)
                g.add((op, P_HAS_PART, action))
                prescribe_process(g, action, _iri(get(row, "Process Action Ontology IRI")), act_term)
                actions[action] = (act_no, op)
                op_acts[op].add(action)

                intent = get(row, "process intent")
                if intent:
                    g.add((action, P_PROC_INTENT, Literal(intent)))
                desc = get(row, "description")
                if desc:
                    g.add((action, RDFS.comment, Literal(desc)))

            anchor = action or op or stage  # specs attach to the deepest element present

            # ---- Parameter specification --------------------------------- #
            param_term = get(row, "Parameter Ontology Term")
            if param_term and anchor is not None:
                ps = URIRef(f"{anchor}/parameter_spec/{seg(param_term)}")
                _typed(g, ps, [C_PARAM_SPEC], f"{param_term} spec")
                g.add((anchor, P_HAS_PART, ps))
                param_iri = _iri(get(row, "Parameter Ontology IRI"))
                if param_iri:
                    pind = URIRef(f"{anchor}/parameter/{seg(param_term)}")
                    g.add((pind, RDF.type, param_iri))
                    g.add((pind, RDFS.label, Literal(param_term)))
                    g.add((ps, P_IS_ABOUT, pind))
                _value_expressions(g, ps, row)

            # ---- Quality / Attribute specification ----------------------- #
            attr_term = get(row, "Attribute Ontology Term")
            if attr_term and anchor is not None:
                qs = URIRef(f"{anchor}/attribute_spec/{seg(attr_term)}")
                _typed(g, qs, [C_QUAL_SPEC], f"{attr_term} spec")
                g.add((anchor, P_HAS_PART, qs))
                attr_iri = _iri(get(row, "Attribute Ontology IRI"))
                if attr_iri:
                    qind = URIRef(f"{anchor}/quality/{seg(attr_term)}")
                    g.add((qind, RDF.type, attr_iri))
                    g.add((qind, RDFS.label, Literal(attr_term)))
                    g.add((qs, P_IS_ABOUT, qind))
                _value_expressions(g, qs, row)

    # ----- Ordering (prescribedToPrecede) derived from the numbering ------- #
    edges = 0
    edges += _chain(g, sorted(stages, key=lambda s: numkey(stages[s])))
    for st, ops in stage_ops.items():
        edges += _chain(g, sorted(ops, key=lambda o: numkey(operations[o][0])))
    for op, acts in op_acts.items():
        edges += _chain(g, sorted(acts, key=lambda a: numkey(actions[a][0])))

    g.serialize(destination=args.output, format="nt", encoding="utf-8")

    print(f"Rows read           : {rows_read}")
    print(f"Stages / Ops / Acts : {len(stages)} / {len(operations)} / {len(actions)}")
    print(f"prescribedToPrecede : {edges} ordering edges")
    print(f"Total triples       : {len(g)}")
    print(f"Output              : {args.output}")


def _iri(value):
    return URIRef(value) if value else None


def prescribe_process(g, element, cls, label):
    """Create the planned-process instance that a recipe element prescribes,
    type it with the controlled-list class, and link element -prescribes-> process.
    The process IRI mirrors the recipe-element IRI under the /process/ path."""
    if cls is None:
        return
    proc = URIRef(str(element).replace("/recipe/", "/process/", 1))
    g.add((proc, RDF.type, cls))
    g.add((proc, RDFS.label, Literal(label)))
    g.add((element, P_PRESCRIBES, proc))


def _typed(g, subj, type_iris, label):
    for t in type_iris:
        if t:
            g.add((subj, RDF.type, t))
    if label:
        g.add((subj, RDFS.label, Literal(label)))


def _chain(g, ordered):
    """Link consecutive siblings with prescribedToPrecede; return edge count."""
    n = 0
    for a, b in zip(ordered, ordered[1:]):
        g.add((a, P_PRECEDE, b))
        n += 1
    return n


def _value_expressions(g, spec, row):
    upper = get(row, "Upper Limit Value")
    lower = get(row, "Lower Limit Value")
    setpt = get(row, "Setpoint Value")
    unit_iri = get(row, "Unit IRI")
    unit_lbl = unit_display(get(row, "Unit Label"), unit_iri)
    dec = lambda v: Literal(v, datatype=XSD.decimal)

    if upper or lower:
        rve = URIRef(f"{spec}/value/range")
        g.add((rve, RDF.type, C_RANGE_VE))
        g.add((rve, RDF.type, C_QTY_VALUE))
        g.add((spec, P_HAS_VE, rve))
        if upper:
            g.add((rve, P_UPPER_VAL, dec(upper)))
        if lower:
            g.add((rve, P_LOWER_VAL, dec(lower)))
        if unit_iri:
            g.add((rve, P_HAS_UNIT, URIRef(unit_iri)))
        g.add((rve, RDFS.label,
               Literal(f"{lower or '*'}–{upper or '*'}" + (f" {unit_lbl}" if unit_lbl else ""))))

    if setpt:
        sve = URIRef(f"{spec}/value/setpoint")
        g.add((sve, RDF.type, C_SETPT_VE))
        g.add((sve, RDF.type, C_QTY_VALUE))
        g.add((spec, P_HAS_VE, sve))
        g.add((sve, P_SIMPLE_VAL, dec(setpt)))
        if unit_iri:
            g.add((sve, P_HAS_UNIT, URIRef(unit_iri)))
        g.add((sve, RDFS.label, Literal(f"{setpt}" + (f" {unit_lbl}" if unit_lbl else ""))))


if __name__ == "__main__":
    main()
