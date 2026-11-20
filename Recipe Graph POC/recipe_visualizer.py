#!/usr/bin/env python3
"""
recipe_visualizer_v6.py  --  Recipe Knowledge-Graph visualiser (updated ontology)

Reads the merged Pharmaceutical Process / CMC ontology + a generated recipe .nt
and produces a self-contained interactive HTML graph.

  * Nodes are categorised by their recipe-element TYPE (RecipeProcessStage /
    Operation / Action, ProcessParameterSpecification, QualityAttributeSpecification,
    value expressions, parameter/quality individuals, recipe root) -- not by label.
  * Everything is shown using rdfs:label only (nodes AND edge predicates).
  * Default layout is hierarchical Recipe -> Stage -> Operation -> Action ->
    Spec -> Value, with siblings ordered by prescribedToPrecede / dotted number.
  * Controls (v5 parity): Stage / Operation cascading filters, Hierarchical,
    Force, Fit, Toggle Classes, Toggle Specs & Values.

Usage:
  python recipe_visualizer_v6.py <ontology.rdf> <instances.nt> [-o out.html]
"""

import argparse
import json
import re
import sys
import webbrowser

from rdflib import Graph, Namespace, URIRef
from rdflib.namespace import RDF, RDFS, OWL

IOF  = Namespace("https://spec.industrialontologies.org/ontology/construct/")
QUDT = Namespace("http://qudt.org/schema/qudt/")

P_PRECEDE  = IOF.prescribedToPrecede
P_HAS_VE   = IOF.hasValueExpressionAtAllTimes
C_RANGE_VE = IOF.ProvenAcceptableRangeValueExpression
C_SETPT_VE = IOF.SetpointValueExpression


def folded_value(inst, spec):
    """Inline value string for a spec, from its value expressions (range / setpoint)."""
    rng = setp = None
    for ve in inst.objects(spec, P_HAS_VE):
        vt = set(inst.objects(ve, RDF.type))
        lbl = inst.value(ve, RDFS.label)
        lbl = str(lbl) if lbl else ""
        if C_SETPT_VE in vt:
            setp = lbl
        elif C_RANGE_VE in vt:
            rng = lbl
    bits = []
    if rng:
        bits.append(rng)
    if setp:
        bits.append(("sp " + setp) if rng else setp)
    return " · ".join(bits)

# instance category  ->  (background, border)  (demo palette)
COLORS = {
    "recipe":      ("#ede9fe", "#6d28d9"),
    "stage":       ("#e0e7ff", "#3730a3"),
    "operation":   ("#cffafe", "#155e75"),
    "action":      ("#fce7f3", "#9d174d"),
    "process":     ("#ccfbf1", "#0f766e"),
    "paramspec":   ("#fef9c3", "#b45309"),
    "qualityspec": ("#dcfce7", "#047857"),
    "parameter":   ("#ffedd5", "#c2410c"),
    "quality":     ("#d1fae5", "#065f46"),
    "value":       ("#f1f5f9", "#334155"),
    "other":       ("#e2e8f0", "#475569"),
    "cls":         ("#ede9fe", "#6d28d9"),
}

# recipe-element class IRI  ->  category (checked in this priority order)
CLASS_CAT = [
    (IOF.MasterRecipe, "recipe"), (IOF.Recipe, "recipe"),
    (IOF.RecipeProcessStage, "stage"),
    (IOF.RecipeProcessOperation, "operation"),
    (IOF.RecipeProcessAction, "action"),
    (IOF.ProcessParameterSpecification, "paramspec"),
    (IOF.QualityAttributeSpecification, "qualityspec"),
    (IOF.ProvenAcceptableRangeValueExpression, "value"),
    (IOF.SetpointValueExpression, "value"),
]

LEVEL = {"recipe": 0, "stage": 1, "operation": 2, "action": 3,
         "paramspec": 4, "qualityspec": 4, "parameter": 5, "quality": 5,
         "value": 6, "other": 5}

LEGEND = [("recipe", "Recipe"), ("stage", "Stage"), ("operation", "Operation"),
          ("action", "Action"), ("process", "Prescribed process"),
          ("paramspec", "Parameter spec"),
          ("qualityspec", "Quality attribute spec"), ("parameter", "Parameter"),
          ("quality", "Quality"), ("value", "Value expression")]


def local(uri):
    return re.split(r"[#/]", str(uri).rstrip("/"))[-1]


def label_of(g, uri):
    lbl = g.value(uri, RDFS.label)
    return str(lbl) if lbl else local(uri)


def pathkey(uri):
    """Numeric path key from the dotted numbers in the IRI, so children cluster
    under parents and siblings sort by number. Falls back to the local name."""
    nums = re.findall(r"/(\d+(?:\.\d+)*)/", str(uri))
    key = []
    for n in nums:
        key.extend(int(p) for p in n.split("."))
    return (key, local(uri).lower())


def categorise(types, uri):
    s = str(uri)
    if "example.org/process/" in s:
        return "process"          # planned-process instance prescribed by a recipe element
    for cls, cat in CLASS_CAT:
        if cls in types:
            return cat
    if "/parameter/" in s:
        return "parameter"
    if "/quality/" in s:
        return "quality"
    return "other"


def node_level(cat, uri):
    if cat != "process":
        return LEVEL.get(cat, 5)
    s = str(uri)                  # tuck the process just below its recipe element
    if "/action/" in s:
        return 3.5
    if "/operation/" in s:
        return 2.5
    if "/stage/" in s:
        return 1.5
    return 0.5


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ontology")
    ap.add_argument("instances")
    ap.add_argument("-o", "--output", default="recipe_visualization_v6.html")
    ap.add_argument("--no-open", action="store_true")
    args = ap.parse_args()

    onto = Graph(); onto.parse(args.ontology)
    inst = Graph(); inst.parse(args.instances, format="nt")
    g = onto + inst  # combined, for label + type lookups
    print(f"Ontology triples: {len(onto)}   Instance triples: {len(inst)}")

    # ----- instance nodes -------------------------------------------------- #
    subjects = {s for s in inst.subjects() if isinstance(s, URIRef)}
    nodes, nm = [], {}
    used_cats = set()
    class_iris = set()

    for s in sorted(subjects, key=lambda u: pathkey(u)):
        types = set(inst.objects(s, RDF.type))
        cat = categorise(types, s)
        if cat == "value":
            continue  # value expressions are folded into their spec node (see below)
        used_cats.add(cat)
        # subtitle: the controlled-list class label if it resolves, else element kind
        sub = ""
        for t in types:
            if t not in {c for c, _ in CLASS_CAT} and t != QUDT.QuantityValue:
                class_iris.add(t)
                lt = onto.value(t, RDFS.label)
                if lt:
                    sub = str(lt)
        if not sub:
            for c, name in CLASS_CAT:
                if c in types:
                    sub = label_of(onto, c); break
        # fold the parameter/attribute value onto the spec node
        if cat in ("paramspec", "qualityspec"):
            fv = folded_value(inst, s)
            if fv:
                sub = fv
        bg, bd = COLORS[cat]
        nm[str(s)] = len(nodes)
        nodes.append({
            "id": len(nodes), "label": label_of(g, s), "sub": sub, "cat": cat,
            "level": node_level(cat, s), "uri": str(s),
            "ord": pathkey(s)[0],
            "color": {"background": bg, "border": bd,
                      "highlight": {"background": bg, "border": bd}},
            "shape": "box", "isClass": False,
        })

    # ----- class nodes (toggle) ------------------------------------------- #
    class_start = len(nodes)
    for c in sorted(class_iris, key=str):
        if not isinstance(c, URIRef) or str(c) in nm:
            continue
        nm[str(c)] = len(nodes)
        bg, bd = COLORS["cls"]
        nodes.append({
            "id": len(nodes), "label": label_of(onto, c), "sub": "class",
            "cat": "cls", "level": 7, "uri": str(c), "ord": [],
            "color": {"background": bg, "border": bd},
            "shape": "ellipse", "isClass": True,
        })

    # ----- edges ----------------------------------------------------------- #
    edges = []
    # object-property edges between instances
    for s, p, o in inst:
        if p == RDF.type or not isinstance(o, URIRef):
            continue
        if str(s) in nm and str(o) in nm:
            edges.append({"id": len(edges), "from": nm[str(s)], "to": nm[str(o)],
                          "label": label_of(onto, p), "pred": local(p),
                          "edgeType": "rel", "arrows": "to"})
    # rdf:type edges to class nodes (shown only with Toggle Classes)
    for s in subjects:
        for t in inst.objects(s, RDF.type):
            if str(s) in nm and str(t) in nm and nodes[nm[str(t)]]["isClass"]:
                edges.append({"id": len(edges), "from": nm[str(s)], "to": nm[str(t)],
                              "label": "is a", "pred": "type", "edgeType": "typ",
                              "arrows": "to", "dashes": [4, 4]})

    # stage dropdown data + cascading op lists
    stages = [n for n in nodes if n["cat"] == "stage"]
    stages.sort(key=lambda n: n["ord"])
    has_part = {}  # parent uri -> [child uris]  (part-of + prescribed process, for scoping)
    BFO110 = URIRef("http://purl.obolibrary.org/obo/BFO_0000110")
    for s, p, o in inst:
        if p in (BFO110, IOF.prescribes) and isinstance(o, URIRef):
            has_part.setdefault(str(s), []).append(str(o))

    print(f"Nodes: {len(nodes)} ({class_start} instances, {len(nodes)-class_start} classes)   Edges: {len(edges)}")
    html = build_html(nodes, edges, stages, has_part, used_cats)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Saved: {args.output}")
    if not args.no_open:
        try: webbrowser.open(args.output)
        except Exception: pass


def build_html(nodes, edges, stages, has_part, used_cats):
    legend_html = "".join(
        f'<span class="leg"><i style="background:{COLORS[c][0]};border-color:{COLORS[c][1]}"></i>{name}</span>'
        for c, name in LEGEND if c in used_cats)
    stage_opts = "".join(
        f'<option value="{s["uri"]}">{s["label"]}</option>' for s in stages)

    return r"""<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>Recipe Knowledge Graph</title>
<script src="https://unpkg.com/vis-network/standalone/umd/vis-network.min.js"></script>
<style>
:root{--navy:#0b1e3a;--blue:#2563eb;--slate200:#e2e8f0;--slate600:#475569}
*{box-sizing:border-box}html,body{margin:0;height:100%}
body{font-family:Inter,Arial,system-ui,sans-serif;background:linear-gradient(180deg,#f6f8fc,#e9eef7);color:#0f172a}
header{background:linear-gradient(120deg,var(--navy),#1e3a5f);color:#fff;padding:16px 24px;border-bottom:4px solid #3b82f6}
header h1{margin:0;font-size:20px;letter-spacing:-.02em}
header p{margin:3px 0 0;color:#cbd5e1;font-size:12px}
#wrap{position:relative;height:calc(100vh - 64px)}
#net{width:100%;height:100%}
.panel{position:absolute;background:#fff;border:1px solid var(--slate200);border-radius:12px;box-shadow:0 8px 24px rgb(15 23 42/.08);z-index:10}
#ctrl{top:16px;left:16px;padding:14px;width:240px}
#ctrl h3{margin:0 0 8px;font-size:11px;text-transform:uppercase;letter-spacing:.05em;color:var(--slate600)}
select{width:100%;padding:7px;margin:0 0 10px;border:1px solid var(--slate200);border-radius:8px;font-size:13px}
button{display:block;width:100%;margin:4px 0;padding:8px;border:1px solid var(--slate200);background:#fff;color:#334155;
  font-weight:700;border-radius:8px;cursor:pointer;font-size:13px}
button:hover{background:#f1f5f9}
button.on{background:var(--navy);color:#fff;border-color:var(--navy)}
#leg{top:16px;right:16px;padding:12px;max-width:230px}
.leg{display:inline-flex;align-items:center;font-size:11px;font-weight:700;margin:3px 6px 3px 0;color:#334155}
.leg i{width:14px;height:14px;border:2px solid;border-radius:4px;margin-right:5px;display:inline-block}
#stat{bottom:16px;left:16px;padding:10px 14px;font-size:12px;color:var(--slate600)}
#info{margin-top:8px;padding:8px;background:#f1f5f9;border-radius:8px;font-size:12px}
</style></head><body>
<header><h1>Recipe Knowledge Graph</h1><p>Planned recipe structure &middot; Stage &rarr; Operation &rarr; Action &middot; CMC Process Ontology</p></header>
<div id="wrap">
  <div class="panel" id="ctrl">
    <h3>Stage</h3>
    <select id="sSel" onchange="onStage()"><option value="">-- whole recipe --</option>__STAGE_OPTS__</select>
    <h3 id="oLbl" style="display:none">Operation</h3>
    <select id="oSel" style="display:none" onchange="onOp()"><option value="">-- all operations --</option></select>
    <button id="bHier" class="on" onclick="hierarchical()">Hierarchical view</button>
    <button id="bForce" onclick="force()">Force layout</button>
    <button onclick="net.fit()">Fit</button>
    <button id="bCls" onclick="toggleClasses()">Toggle classes</button>
    <button id="bSpec" class="on" onclick="toggleSpecs()">Toggle specs &amp; values</button>
    <div id="info">Whole recipe</div>
  </div>
  <div class="panel" id="leg">__LEGEND__</div>
  <div class="panel" id="stat"><span id="stxt"></span></div>
  <div id="net"></div>
</div>
<script>
var ALL_NODES = __NODES__;
var ALL_EDGES = __EDGES__;
var HASPART   = __HASPART__;
var showClasses=false, showSpecs=true, mode='hier', curStage='', curOp='';
var SPEC_CATS={paramspec:1,qualityspec:1,parameter:1,quality:1,value:1};

var nodes=new vis.DataSet(), edges=new vis.DataSet();
var net=new vis.Network(document.getElementById('net'),{nodes:nodes,edges:edges},{
  nodes:{shape:'box',margin:9,font:{size:14,multi:false},borderWidth:1.8,
         widthConstraint:{minimum:50,maximum:190},shadow:{enabled:true,size:4,x:0,y:2}},
  edges:{color:{color:'#94a3b8',highlight:'#2563eb'},width:1.6,
         font:{size:10,color:'#475569',strokeWidth:3,strokeColor:'#fff'},
         smooth:{type:'cubicBezier'},arrows:{to:{enabled:true,scaleFactor:.7}}},
  physics:{enabled:false},
  interaction:{hover:true,navigationButtons:true,keyboard:false}
});

function nodeLabel(n){return n.sub?(n.label+'\n'+n.sub):n.label;}

function descendants(uri){var seen={},stack=[uri];var out={};
  while(stack.length){var u=stack.pop();if(seen[u])continue;seen[u]=1;out[u]=1;
    (HASPART[u]||[]).forEach(function(c){stack.push(c);});}
  return out;}

function visibleNodeIds(){
  var keep={};
  var scope=null;
  if(curOp) scope=descendants(curOp);
  else if(curStage) scope=descendants(curStage);
  ALL_NODES.forEach(function(n){
    if(n.isClass){ if(showClasses) keep[n.id]=1; return; }
    if(!showSpecs && SPEC_CATS[n.cat]) return;
    if(scope && !scope[n.uri]){ if(!(curStage&&n.uri===curStage)) return; }
    keep[n.id]=1;
  });
  return keep;
}

function refresh(){
  var keep=visibleNodeIds();
  var nlist=ALL_NODES.filter(function(n){return keep[n.id];}).map(function(n){
     return Object.assign({},n,{label:nodeLabel(n)});});
  var ids={};nlist.forEach(function(n){ids[n.id]=1;});
  var elist=ALL_EDGES.filter(function(e){
     if(!ids[e.from]||!ids[e.to])return false;
     if(e.edgeType==='typ'&&!showClasses)return false;
     return true;});
  nodes.clear();edges.clear();nodes.add(nlist);edges.add(elist);
  if(mode==='hier') applyHier(); else net.fit();
  var ni=nlist.filter(function(n){return !n.isClass;}).length;
  document.getElementById('stxt').innerHTML='Visible &middot; nodes: '+ni+
     (showClasses?(' + '+(nlist.length-ni)+' classes'):'')+' &middot; edges: '+elist.length;
}

function applyHier(){
  var vis_nodes=nodes.get();
  var byLevel={};
  vis_nodes.forEach(function(n){(byLevel[n.level]=byLevel[n.level]||[]).push(n);});
  var SPX=210, SPY=150;
  Object.keys(byLevel).forEach(function(lv){
    var arr=byLevel[lv];
    arr.sort(function(a,b){return cmpOrd(a.ord,b.ord)|| a.label.localeCompare(b.label);});
    var w=(arr.length-1)*SPX, x0=-w/2;
    arr.forEach(function(n,i){
      nodes.update({id:n.id,x:x0+i*SPX,y:lv*SPY,fixed:false,physics:false});
    });
  });
  net.setOptions({physics:false});
  setTimeout(function(){net.fit();},60);
}
function cmpOrd(a,b){a=a||[];b=b||[];for(var i=0;i<Math.max(a.length,b.length);i++){
  var x=a[i]==null?-1:a[i],y=b[i]==null?-1:b[i];if(x!==y)return x-y;}return 0;}

function hierarchical(){mode='hier';setActive('bHier','bForce');
  nodes.get().forEach(function(n){nodes.update({id:n.id,fixed:false});});refresh();}
function force(){mode='force';setActive('bForce','bHier');
  nodes.get().forEach(function(n){nodes.update({id:n.id,fixed:false,x:undefined,y:undefined});});
  net.setOptions({physics:{enabled:true,barnesHut:{gravitationalConstant:-9000,springLength:150,
     centralGravity:.25,avoidOverlap:.4},stabilization:{iterations:300}}});
  net.stabilize();setTimeout(function(){net.fit();},400);}
function setActive(on,off){document.getElementById(on).classList.add('on');
  document.getElementById(off).classList.remove('on');}

function toggleClasses(){showClasses=!showClasses;
  document.getElementById('bCls').classList.toggle('on',showClasses);refresh();}
function toggleSpecs(){showSpecs=!showSpecs;
  document.getElementById('bSpec').classList.toggle('on',showSpecs);refresh();}

function onStage(){curStage=document.getElementById('sSel').value;curOp='';
  var oS=document.getElementById('oSel'),oL=document.getElementById('oLbl');
  if(!curStage){oS.style.display='none';oL.style.display='none';
     document.getElementById('info').innerHTML='Whole recipe';refresh();return;}
  var ops=(HASPART[curStage]||[]).filter(function(u){
     var n=byUri(u);return n&&n.cat==='operation';})
     .map(byUri).sort(function(a,b){return cmpOrd(a.ord,b.ord);});
  oS.innerHTML='<option value="">-- all operations --</option>'+
     ops.map(function(n){return '<option value="'+n.uri+'">'+n.label+'</option>';}).join('');
  oS.style.display='block';oL.style.display='block';
  document.getElementById('info').innerHTML='<b>'+byUri(curStage).label+'</b><br>'+ops.length+' operations';
  refresh();}
function onOp(){curOp=document.getElementById('oSel').value;
  document.getElementById('info').innerHTML= curOp?('<b>'+byUri(curOp).label+'</b>'):
     ('<b>'+byUri(curStage).label+'</b>');refresh();}
var _byUri={};ALL_NODES.forEach(function(n){_byUri[n.uri]=n;});
function byUri(u){return _byUri[u];}

refresh();
</script></body></html>""".replace("__NODES__", json.dumps(nodes)) \
        .replace("__EDGES__", json.dumps(edges)) \
        .replace("__HASPART__", json.dumps(has_part)) \
        .replace("__STAGE_OPTS__", stage_opts) \
        .replace("__LEGEND__", legend_html)


if __name__ == "__main__":
    main()
