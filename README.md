# **Overview**

The Pistoia Alliance CMC Process Ontology is an executable semantic
artifact to establish standardized definitions, facilitate digital
technology transfers, and integration with execution systems in order to
capture structured process data for material lot genealogy tracking,
streamlined technology transfers, and advanced process analytics,
thereby enhancing efficiency and transparency throughout the
pharmaceutical production lifecycle.

Any comments, suggestions or feedback are very welcome to help us shape
the next phase of the project. [Please click here to access the feedback
form](https://forms.cloud.microsoft/Pages/ResponsePage.aspx?id=7TwXLp2eIEivtBkgdSR2Io_2uX6tp0pJjQowwn30gPNURDM3WFJZWlBRVzE2SFk1TzlGS0dZTE0xTy4u)

---

### **Getting started/How to use**

To explore the CMC Process Ontology, download the **Pharmaceutical
Process-Merged.rdf** file and open it in an OWL-compatible ontology
editor such as Protégé (free, open-source). Once loaded, you can browse
the class hierarchy, inspect term definitions, preferred labels, and
associated metadata across the ontology.

To view the ontology as separate modules, open the top-level
**PharmaceuticalProcess.rdf** file in Protégé (or another compatible
ontology editor). This file imports the two submodules **Parameter.rdf**
and **Recipe.rdf.** When opened in Protégé, a dialog box will prompt you
to locate the submodule files. The included **catalog-v001.xml** file
helps resolve these file paths. To avoid issues, keep all files in the
same folder before opening **PharmaceuticalProcess.rdf.**

- Users may import ontology resources into internal ontologies or use as
  input to the Recipe Graph conversion utilities found in the Recipe
  Graph POC directory.
---

## **Repository Structure**

This repository contains the Pharmaceutical CMC (Chemistry,
Manufacturing, and Controls) Process Ontology, a structured knowledge
representation for pharmaceutical manufacturing processes. 
![Repository Structure](./docs/images/Repo_structure.png)

Here\'s a breakdown of the main components:

- **[Pharmaceutical Process - Merged Ontolgy](./PharmaceuticalProcess-Merged.rdf)** - (Located at Root Level): Ontology file that combines all ontology modules into one single file to facilitate downstream users or applications\' consumption.

- **[CMC Process Ontology Term Index](.CMCProcessOntologyTermIndex.csv)** - (Located at Root Level): List of internal and external classes IRI, label and definitions.

## [📁 Ontology Modules (Core Ontology Files)](./Ontology%20Modules)

This directory contains the modules that comprise the full CMC Pharmaceutical Process Ontology (**PharmaceuticalProcess-Merged.rdf** ). These can be used individually by users who wish to import subsets of the ontology into internal knowledge assets.

- **PharmaceuticalProcess.rdf**  - Core ontology module defining the primary pharmaceutical process concepts and relationships.

- **Parameter.rdf** - Ontology module defining parameters, variables, and attributes used in pharmaceutical manufacturing processes.

- **Recipe.rdf** - Ontology module defining recipe structures, formulations, and manufacturing instructions.

- **catalog-v001.xml** - Ontology catalog file for managing module dependencies and imports (used by RDF editors).

## [📁Documentation](./docs) 

Reference documentation files that details the scope, design decisions, usage guidance, and technical specifications for the CMC Process ontology.

## [📁 SKOS Converter](./SKOSConverter)

Tools and utilities for converting and working with SKOS (Simple Knowledge Organization System) vocabularies:

- build_vocabulary.py - Python script that generates SKOS vocabulary representations from the ontology modules.

- CMCVocabulary.ttl - Generated SKOS vocabulary in Turtle format, providing a simplified, taxonomy version of the CMC concepts.

- README.md - Detailed instructions to run SKOS conversion script.

## [📁 Recipe Graph POC](./Recipe%20Graph%20POC)

A demonstration project showing how to apply the ontology to real pharmaceutical recipes. This directory can be downloaded as a zipped file and the utilities run locally to convert proprietary recipes to RDF and visualize in HTML. 


- README.md - Instructions on how to use the Recipe Graph utilities. 

- recipe_csv_to_nt.py - Python script that takes the recipe.csv & the PharmaceuticalProcess-Merged.rdf files as input and converts to RDF triples based on the ontology in .nt format. This file can be used as input for the recipe_visualizer.py script or loaded to an RDF-compliant graph database. 

- recipe_visualizer.py - Python script that takes the recipe the recipe_knowledge_graph.nt file as input and generates an interactive graph visualization in HTML. 

**📁 input/** - Input file templates and examples: 

- PA_Paracetamol_Manufacturing_General_Recipe.docx - Reference document with sample paracetamol manufacturing recipe details. 

- recipe.csv - CSV template for recipe data to be converted into an ontology-linked graph. 

**📁 output/** -  Generated output directory (where transformed RDF data would be stored) 

- recipe-knowledge-graph-example.nt - Example output of the mapping utility that contains the RDF graph based on the recipe CSV template inputs. 

- recipe_visualization_acetaminophen_v3.html - Example HTML output of the visualization utility that generates an HTML tree and graph view of the ontology-structured recipe data. This file can be opened in any web browser. 


---

## **Release Information**

This is the second member-limited release of the **CMC Process Ontology
v1.1.0**. This maintenance release incorporates enhancements, corrections, and refinements identified following the v1.0.0 release, while preserving the overall scope, architecture, and design principles of CMCP-O. Please find detailed release notes at [CMCP-O v1.1.0 Release notes](./docs/release%20notes/CMCP-O%20Release%201.1.0.md)

**Intended use:** Access is limited to current Pistoia Alliance members
in good standing. This member-limited release is approved for review and
use within their respective environments, subject to applicable Pistoia
Alliance license and governance terms. Use outside the approved
member-limited release scope requires explicit permission from the
Pistoia Alliance. Please submit any questions or
issues via [GitHub issue](url) or GitHub discussion.
