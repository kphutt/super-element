# Dynamic Analysis of Shear Walls and Discretely Connected Panel Structures Using a Super Finite Element Technique

Hans-Peter Huttelmaier

A Thesis in The Faculty of Engineering

Presented in Partial Fulfillment of the Requirements for the degree of
Doctor of Philosophy at Concordia University, Montréal, Québec, Canada

November 1978

© Hans-Peter Huttelmaier

---

## Abstract

The modularity employed by the building industry, apparent in the increased use of
large-panel construction, invites the application of substructuring techniques in analysis
and design. This results in an efficient and economical use of the finite element method.

The aim of this research is the development of a versatile substructuring technique for
dynamic analysis, applicable to shear wall-type structures. Intended applications are
precast panel structures and their seismic response.

First, the theoretical background for dynamic substructuring is reviewed. This is followed by
the development of a substructuring scheme which is described as a multilevel super-finite
element technique, based on a series of static condensations. The "panel element" thus derived
consists of a rectangular substructure with interior nodes eliminated and flexible boundary
node arrangement. Inertia characterization is represented by either a consistent or a lumped
mass matrix. A substructure stress-displacement matrix allows full stress recovery. The
present coded version for the panel element is attached to a multipurpose linear analysis
program (SAP4) in the form of SUBROUTINE PANEL.

Applications in free vibration analysis and stress computation demonstrate the versatility of
the scheme as well as a reduction in computational effort. Accuracy is tested with respect to
mass representation. It is found that a homogeneous mass distribution may require a consistent
substructure mass matrix; however, if concentrated masses exist (e.g., floor masses in
multi-storey structures) a lumped mass representation may suffice.

The seismic behaviour of a 12-storey panel structure is investigated in a parametric study,
representing an additional application of the substructure technique. A modal analysis was
used for this purpose. Forces in vertical joints are transmitted through discrete connectors
located at floor levels, whereas horizontal joints are assumed as rigid and continuous.
Response is evaluated for structural discontinuities such as monolithic storeys and missing
panels, with emphasis on connector forces. The investigation concludes with a comparison of
dynamic analysis and static Code loading.

---

## Acknowledgements

The author wishes to thank his supervisor, Professor O. A. Pekau, for his guidance and advice
during the development of this thesis.

Special thanks are extended to the software group at the Computer Centre of Concordia
University, in particular to Steve Bush.

This work was supported by the National Research Council of Canada under Grant No. A8258.

---

<!-- Table of Contents follows in the original (p. v). To be transcribed during the full
     conversion pass, or generated automatically by pandoc from the chapter headings. -->
