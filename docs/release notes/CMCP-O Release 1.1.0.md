# Pharmaceutical CMC Process Ontology (CMCP-O) – Release v1.1.0

## Overview

The **Pharmaceutical CMC Process Ontology (CMCP-O) Version 1.1.0** is the second member-limited release of the ontology, published on **September 21, 2026**. This maintenance release incorporates enhancements, corrections, and refinements identified following the v1.0.0 release, while preserving the overall scope, architecture, and design principles of CMCP-O.

The primary focus of this release is improving ontology quality, consistency, interoperability, and maintainability through ontology validation activities, stakeholder feedback, and GitHub issue resolution. Key updates include metadata and annotation standardization, terminology refinements, alignment with newer releases of external ontologies, identifier and import corrections, additional provenance metadata for imported terms, and updates to ontology definitions and documentation.

No major scope changes were introduced in this release. Existing CMCP-O content remains available, and the updates are intended to strengthen semantic consistency, improve traceability and interoperability, and enhance the overall usability of the ontology while maintaining backward compatibility with Version 1.0.0.

## Ontology Metadata Modifications

- Migrated ontology-level metadata from Dublin Core Elements (http://purl.org/dc/elements/1.1/) to Dublin Core Terms (http://purl.org/dc/terms/) for created and title.
- Replaced `dcterms:description` with `dcterms:abstract` following Pistoia Alliance Design Principles.
- Replaced `dcterms:references` with `dcterms:bibliographicCitation` following Pistoia Alliance Design Principles.
- Updated the ontology title (`dcterms:title`) and label (`rdfs:label`) from Chemistry, Manufacturing, and Controls Pharmaceutical Process Ontology to Pharmaceutical CMC Process Ontology.
- Pinned the release version and license of every reused external ontology (BFO, IOF, AFO, CHMO, OBI, PATO, SIO) in each module header (`dcterms:references`), and added `dcterms:license` and `dcterms:rights` to reused AFO terms whose definitions derive from IUPAC sources.
- Updated `owl:versionInfo` to 1.1.0 and the `owl:versionIRI` of every module to the release date.

## Terms Metadata and Annotation Modifications

- Updated the term-level author attribution (`dcterms:author`) from ZS to Pistoia Alliance Pharmaceutical CMC Process Ontology WG on all CMCP-O terms, adding it where it was missing.
- Added the missing `skos:prefLabel` to the data property process intent (`CMC_1112203`); every CMCP-O term now carries `skos:prefLabel`.
- Added `rdfs:isDefinedBy` annotations to imported IOF terms, pointing to the IOF module in which each term is defined.
- Updated the *imported from* annotation to point to the specific source ontology IRI and release version, enabling more precise provenance tracking for imported terms.
- Updated the IRI of the IOF adaptedFrom annotation property to https://spec.industrialontologies.org/ontology/annotation/adaptedFrom and migrated the existing adaptedFrom annotations on CMCP-O terms accordingly.
- Added SKOS mappings to external terms: `skos:narrowMatch` from Centrifugation (`CMC_1000109`) and Ultra-filtration (`CMC_1112195`) to the corresponding IOF process classes, and `skos:relatedMatch` from Diafiltration (`CMC_1000501`) to IOF DiafiltrationProcess and from Asymmetry (`CMC_1000183`) and Packed Bed Height (`CMC_1000202`) to the corresponding AFO qualities.
- Corrected the `skos:relatedMatch` of Magnetic Field Strength (`CMC_1112193`) from a string literal to the NCIT IRI (C156494).
- Removed the alternative label Aggregate from Aggregation (`CMC_1001084`).

## Deprecated Terms

- Deprecated the CMCP-O Drying class (`CMC_1112199`). The class was introduced in Version 1.0.0 as a temporary placeholder while the proposed definition of the AFO Drying class was under review. Following publication of the revised definition in AFO REC/2026/06, CMCP-O now reuses the AFO term `AFP_0001876`.
- Retained the IOF IRIs KeyProcessPerformanceIndicator and ProcessPerformanceIndicator in the merged ontology only as deprecated stubs (`owl:deprecated` true, `rdfs:seeAlso` pointing to their CMCP-O replacements `CMC_1112302` and `CMC_1112303`), so that existing data referencing them continues to resolve. See Issue #113.

## Issues Fixed and Interoperability Concerns

**Issue #76 – Changes on AFO (REC/2026/06) and decisions for CMCP-O version 1.1.0**

Evaluated changes and decisions arising from AFO REC/2026/06 and assessed their impact on CMCP-O interoperability. The review concluded that:

- Synthesis (`CMC_1112200`) and Coating (`CMC_1112201`) were retained in CMCP-O because the proposed definition updates were not adopted by AFO.
- The temporary CMCP-O Drying term was deprecated and replaced with the corresponding AFO term following publication of the revised AFO definition.
- Pore Size (`AFQ_0000244`) was retained, with metadata updated to reflect changes in the source ontology.
- A new Void Volume (`CMC_1112300`) class was introduced in CMCP-O to serve as a parent class for AFO's renamed and chromatography-specific Chromatography Column Void Volume (`AFR_0002812`) term.

**Issue #113 – Non-resolvable IOF Biopharma terms**

The classes ProcessPerformanceIndicator and KeyProcessPerformanceIndicator, previously reused from IOF, were unreleased terms and are not available in IOF Release 202602. To preserve existing CMCP-O functionality and maintain backward compatibility, the terms were retained within CMCP-O and assigned CMCP-O IRIs: Key Process Performance Indicator (`CMC_1112302`, subclass of IOF KeyPerformanceIndicator) and Process Performance Indicator (`CMC_1112303`, subclass of IOF PerformanceIndicator), keeping their original definitions and annotations. The unresolvable IOF IRIs remain in the merged ontology only as deprecated stubs pointing to the new terms. This change ensures continued support for concepts already used within the ontology while removing the dependency on terms no longer maintained by the source ontology.

## Validation tests (CMCP-O profile)

- The release was validated using the repository’s CMCP-O ontology validation profile to confirm structural integrity, metadata completeness, and annotation consistency across the ontology.
- Automated checks were applied to the merged ontology and module updates to verify term declarations, import provenance, and compatibility with the project’s ontology conventions.
- The validation suite was used to detect unresolved term issues, annotation drift, and configuration problems before release publication.

## List of changes

| Status     | Label                             | Term ID      | Category   | Change summary                                                                                                                                   |
|------------|-----------------------------------|--------------|------------|--------------------------------------------------------------------------------------------------------------------------------------------------|
| Added      | Void Volume                       | CMC_1112300  | Class      | Added as a broader quality class (subclass of BFO quality) for AFO Chromatography Column Void Volume (AFR_0002812)                               |
| Added      | Bulk Density                      | CMC_1112301  | Class      | Added as a quality (subclass of BFO quality); definition referenced to the IUPAC Gold Book                                                       |
| Added      | Key Process Performance Indicator | CMC_1112302  | Class      | Minted to replace the unreleased IOF term; subclass of IOF KeyPerformanceIndicator (Issue #113)                                                 |
| Added      | Process Performance Indicator     | CMC_1112303  | Class      | Minted to replace the unreleased IOF term; subclass of IOF PerformanceIndicator (Issue #113)                                                    |
| Added      | drying                            | AFP_0001876  | Class      | Imported from AFO REC/2026/06, replacing the deprecated CMCP-O Drying                                                                            |
| Added      | Impurity (quality)                | AFQ_0000222  | Class      | Imported from AFO as a quality term (subclass of BFO quality)                                                                                    |
| Added      | volume (quality)                  | PATO_0000918 | Class      | Imported as parent of AFO Chromatography Column Void Volume; replaces AFO volume (AFR_0001843), which is no longer imported                      |
| Deprecated | Drying                            | CMC_1112199  | Class      | Superseded by AFO drying (AFP_0001876): owl:deprecated true, labels and definition prefixed DEPRECATED, parent axiom removed, rdfs:seeAlso added |
| Modified   | Diafiltration                     | CMC_1000501  | Definition | Refined the textual definition; added skos:relatedMatch to IOF DiafiltrationProcess                                                                |
| Modified   | Transferring                      | CMC_1010182  | Label      | Corrected spelling (Transfering → Transferring)                                                                                                  |
| Modified   | Granulation                       | CMC_1000171  | Definition | Corrected spelling in the definition                                                                                                             |
| Modified   | Recipe Identifier                 | CMC_0000005  | Axiom      | Added restriction: designates some IOF Recipe                                                                                                    |
| Modified   | Recipe Element Identifier         | CMC_0000013  | Axiom      | Added restriction: designates some (IOF RecipeProceduralElement or RecipeProcessElement)                                                         |
| Modified   | Centrifugation                    | CMC_1000109  | Mapping    | Added skos:narrowMatch to IOF CentrifugationProcess                                                                                              |
| Modified   | Ultra-filtration                  | CMC_1112195  | Mapping    | Added skos:narrowMatch to IOF UltrafiltrationProcess                                                                                             |
| Modified   | Asymmetry                         | CMC_1000183  | Mapping    | Added skos:relatedMatch to AFO AFR_0002512                                                                                                         |
| Modified   | Packed Bed Height                 | CMC_1000202  | Mapping    | Added skos:relatedMatch to AFO AFQ_0000014                                                                                                         |
| Modified   | Magnetic Field Strength           | CMC_1112193  | Mapping    | skos:relatedMatch to NCIT C156494 corrected from string literal to IRI                                                                             |
| Modified   | Aggregation                       | CMC_1001084  | Definition | Refined the textual definition; removed the alternative label Aggregate                                                                                                          |
| Modified   | process intent                    | CMC_1112203  | Label      | Added skos:prefLabel                                                                                                                             |
| Modified   | has lower limit expression value  | CMC_1112272  | IRI        | Re-minted from cmc:hasLowerLimitExpressionValue to follow the `CMC_` prefix_id pattern; former IRI removed                                        |
| Modified   | has upper limit expression value  | CMC_1112273  | IRI        | Re-minted from cmc:hasUpperLimitExpressionValue to follow the `CMC_` prefix_id pattern; former IRI removed                                        |
| Modified   | Process Profile                   | BFO_0000144  | Class      | Corrected an incorrect import, replacing the imported IOF class reference with the appropriate BFO term.                                         |

## Release Statistics Summary

| Category                   | Recipe | Parameter | PharmaceuticalProcess | Total      |
|----------------------------|--------|-----------|-----------------------|------------|
| New Classes                | 3      | 7         | 5                     | 15         |
| Modified Classes           | 5      | 1         | 0                     | 6          |
| New Object Properties      | 9      | 1         | 10                    | 20         |
| Modified Object Properties | 0      | 0         | 0                     | 0          |
| Modified Data Properties   | 0      | 0         | 2                     | 2          |
| Terms Metadata Changes     | 76     | 46        | 0                     | 122        |
| Ontology Metadata Changes  | 6      | 6         | 8                     | 8 distinct |
| Deprecated terms           | 1      | 0         | 0                     | 1          |
| Annotation properties      | 1      | 1         | 1                     | 1 distinct |

New Classes and New Object Properties count every declaration present in a module in v1.1.0 but not in v1.0.0, whether CMCP-O or imported; two imported classes (AFO Volume, IOF ProcessProfile) were removed from Parameter and replaced by PATO and BFO terms. Modified Classes counts CMCP-O classes with changes to logical axioms or to label or definition text. The two data properties were re-minted (former IRIs removed, new CMC_ IRIs added) and are counted once as modified. Terms Metadata Changes counts the remaining CMCP-O IRIs with annotation-only edits, excluding IRIs already counted as new, modified or deprecated.

## External Ontology Updates

Compared to Version 1.0.0, CMCP-O Version 1.1.0 incorporates updated releases of several reused ontologies.

| Ontology | v1.0.0                                                | v1.1.0           |
|----------|-------------------------------------------------------|------------------|
| BFO      | 2020                                                  | 2020 (unchanged) |
| IOF      | Mixed versions (not pinned)                           | Release 202602   |
| AFO      | REC/2025/12                                           | REC/2026/06      |
| CHMO     | chmo.owl (not pinned)                                 | 2026-05-28       |
| OBI      | obi.owl (not pinned)                                  | 2026-07-27       |
| PATO     | via AFO REC/2025/12 (not pinned)                      | 2025-05-14       |
| SIO      | sio.owl (not pinned)                                  | v1.61            |

## External Terms Metadata and Annotation Modifications

Reused external terms were re-extracted from the pinned releases listed above. The changes are annotation-level only and do not alter the meaning or placement of CMCP-O terms:

- IOF terms: imported from and `rdfs:isDefinedBy` now point to the released 202602 biopharma module; IOF annotation vocabulary migrated to the https://spec.industrialontologies.org/ontology/annotation/ namespace; natural-language definitions, examples, first-order-logic and semi-formal axioms carried over from IOF. The IOF ProcessProfile IRI was replaced by the BFO term process profile (`BFO_0000144`).
- AFO and PATO terms: refreshed to AFO REC/2026/06, with preferred labels lower-cased per AFO convention, `skos:changeNote` and `dcterms:source` added, and `dcterms:license` and `dcterms:rights` carried on IUPAC-derived terms.
- CHMO, OBI and SIO terms: now carry the editorial annotations of their pinned releases (oboInOwl identifiers, IAO definition source and term editor, SIO release identifier).
- Removed the unused VAEM metadata annotation-property block and the superseded Dublin Core Elements and OMG Commons declarations from the merged ontology.

Summary of annotation changes on reused terms (merged ontology, v1.0.0 → v1.1.0):

| Source ontology        | Terms updated (incl. added / removed) | Annotation values changed | Annotations added | Annotations removed |
|------------------------|---------------------------------------|---------------------------|-------------------|---------------------|
| IOF (Core & Biopharma) | 59                                    | 68                        | 427               | 136                 |
| BFO 2020               | 23                                    | 2                         | 103               | 1                   |
| AFO                    | 21                                    | 49                        | 86                | 8                   |
| PATO                   | 13                                    | 45                        | 56                | 14                  |
| CHMO                   | 4                                     | 11                        | 7                 | 4                   |
| OBI                    | 2                                     | 6                         | 9                 | 3                   |
| SIO                    | 1                                     | 2                         | 3                 | 2                   |
