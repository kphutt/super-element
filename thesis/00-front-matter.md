<!-- page idx 0 -->

DYNAMIC ANALYSIS OF SHEAR WALLS AND DISCRETELY CONNECTED PANEL STRUCTURES USING A SUPER FINITE ELEMENT TECHNIQUE

Hans-Peter Huttelmaier

A Thesis

in

The Faculty

of

Engineering

Presented in Partial Fulfillment of the Requirements for the degree of Doctor of Philosophy at Concordia University Montréal, Québec, Canada

November 1978

© Hans-Peter Huttelmaier

<!-- page i -->

## ABSTRACT

DYNAMIC ANALYSIS OF SHEAR WALLS AND DISCRETELY CONNECTED PANEL STRUCTURES USING A SUPER FINITE ELEMENT TECHNIQUE

Hans-Peter Huttelmaier, Ph.D.

Concordia University, 1978

The modularity employed by the building industry, apparent in the increased use of large-panel construction, invites the application of substructuring techniques in analysis and design. This results in an efficient and economical use of the finite element method.

The aim of this research is the development of a versatile substructuring technique for dynamic analysis, applicable to shear wall-type structures. Intended applications are precast panel structures and their seismic response.

First, the theoretical background for dynamic substructuring is reviewed. This is followed by the development of a substructuring scheme which is described as a multilevel super-finite element technique, based on a series of static condensations. The "panel element" thus derived consists of a rectangular substructure with interior nodes eliminated and flexible boundary node arrangement. Inertia

<!-- page ii -->

characteristics are represented by either a consistent or a lumped mass matrix. A substructure stress-displacement matrix allows full stress recovery. The present coded version for the panel element is attached to a multipurpose linear analysis program (SAP4) in the form of SUBROUTINE PANEL.

Applications in free vibration analysis and stress computation demonstrate the versatility of the scheme as well as a reduction in computational effort. Accuracy is tested with respect to mass representation. It is found that a homogeneous mass distribution may require a consistent substructure mass matrix; however, if concentrated masses exist (e.g., floor masses in multi-storey structures) a lumped mass representation may suffice.

The seismic behaviour of a 12-storey panel structure is investigated in a parametric study, representing an additional application of the substructure technique. A modal analysis was used for this purpose. Forces in vertical joints are transmitted through discrete connectors located at floor levels, whereas horizontal joints are assumed as rigid and continuous. Response is evaluated for structural discontinuities such as monolithic storeys and missing panels, with emphasis on connector forces. The investigation concludes with a comparison of dynamic analysis and static Code loading.

<!-- page idx 3 -->

ACKNOWLEDGEMENTS

<!-- page iii -->

## ACKNOWLEDGEMENTS

The author wishes to thank his supervisor, Professor O.A. Pekau for his guidance and advice during the development of this thesis.

Special thanks are extended to the software group at the Computer Centre of Concordia University, in particular to Steve Bush.

This work was supported by the National Research Council of Canada under Grant No. A8258.

<!-- page idx 5 -->

TABLE OF CONTENTS

<!-- page iv -->

## TABLE OF CONTENTS

PAGE

ABSTRACT i

ACKNOWLEDGEMENTS iii

LIST OF TABLES viii

LIST OF FIGURES x

CHAPTER I INTRODUCTION

1.1 General 1

1.2 Review of Previous Work 3

1.2,1 Static substructuring 3

1.2.2 Dynamic substructuring 5

1.3 Present Study 8

CHAPTER II SOLUTION OF EQUILIBRIUM EQUATIONS IN DYNAMIC ANALYSIS USING SUBSTRUCTURING TECHNIQUES

2.1 Introduction 11

2.2 Reduced Equilibrium Equations in Dynamic Analysis 11

2.3 Review of Rayleigh-Ritz Analysis 15

2.4 Static Condensation 18

2.5 Component Mode Synthesis 22

2.6 Super-Finite Element Technique 27

2.6.1 Reduction of Static Equilibrium Equations 28

2.6.2 Reduction of Dynamic Equilibrium Equations 29

2.7 Concluding Remarks 31

<!-- page v -->

PAGE

CHAPTER III DEVELOPMENT OF A PANEL SUPER ELEMENT

3.1 Introduction 34

3.2 Numerical Considerations for the Reduction Procedure 36

3.2.1 Block elimination 38

3.2.2 Step elimination 40

3.2.3 Comparison of the two procedures 42

3.3 The Multilevel Growth Scheme 45

3.3.1 General scheme 45

3.3.2 Description of the suggested scheme 46

3.3.2.1 Level zero 47

3.3.2.2 Level one 48

3.3.2.3 Level two 49

3.3.2.4 Level three 50

3.3.2.5 Level four 52

3.4 Stress Recovery 53

3.5 Storage Scheme 57

3.6 Discussion and Concluding Remarks 58

CHAPTER IV APPLICATIONS USING PANEL ELEMENTS

4.1 Introduction 74

4.2 Plate Bending Vibrations 76

4.2.1 Single panel element as cantilever plate 77

4.2.2 Single panel element as free-free plate 81

4.2.3 Assembly of panel elements as cantilever plate 82

4.3 Structural Problems in Membrane Action 83

4.3.1 Single bay shear wall with varied floor mass intensity 84

4.3.2 Free vibration of a coupled shear wall 87

4.3.3 Static analysis of a coupled shear wall 89

4.3.4 Stress recovery for cantilever beam 90

4.4 Summary 91

<!-- page vi -->

PAGE

CHAPTER V SEISMIC BEHAVIOUR OF A 12-STOREY PRECAST PANEL STRUCTURE

5.1 Introduction 116

5.2 Components of Panel Structures 120

5.2.1 Overall structural functioning 120

5.2.2 Panels 122

5.2.3 Joints 122

5.3 Description of Structure and Analytic Considerations 124

5.3.1 Geometric and material properties 124

5.3.2 Connector model and connector stiffnesses 125

5.3.3 Summary of assumptions 127

5.3.4 Response spectrum analysis 129

5.4 Parametric Investigation of Dynamic Behaviour 135

5.4.1 Effect of uniform connector shear stiffness 137

5.4.1.1 Overall structural response 138

5.4.1.2 Forces in connectors 141

5.4.1.3 Stresses in horizontal joints 142

5.4.1.4 Final remarks 144

5.4.2 Effect of irregular distribution, of connector shear stiffness, including monolithic storeys 146

5.4.2.1 Non-uniform distribution of connector stiffness 147

5.4.2.2 Monolithic storeys 148

5.4.2.3 Connector forces in structures with monolithic storeys 151

5.4.2.4 Transition in stiffness 152

5.4.3 Effect of missing panels 154

5.4.3.1 Connector forces 156

5.4.3.2 Final remarks 158

5.4.4 Asymmetric floor mass distribution 158

5.4.5 Connector axial stiffness 160

<!-- page vii -->

PAGE

5.4.6 Comparison with code static loading 162

5.4.7 Extension to non linear analysis 167

5.5 Summary of Results 170

CHAPTER VI SUMMARY AND CONCLUDING REMARKS 221

REFERENCES 225

NOTATION 234

APPENDIX A Operation Count and Storage Requirement for Block and Step Elimination 239

APPENDIX B Flow Chart for Reduction Algorithm Using Step Elimination 243

APPENDIX C Instructions for Input and Description of Program Arrangement to Conform with SAP4 245

APPENDIX D FORTRAN Listing of SUBROUTINE PANEL 263

<!-- page idx 10 -->

LIST OF TABLES

<!-- page viii -->

## LIST OF TABLES

| NUMBER | DESCRIPTION | PAGE |
|---|---|---|
| 3.1 | Growth patterns | 60 |
| 3.2 | Level One elements | 61 |
| 3.3 | Level Two elements | 62 |
| 3.4 | Coupling in Level Four (Example 2) numbering of degrees of freedom | 63 |
| 3.5 | Dynamic storage arrays for matrices | 64 |
| 4.1 | Comparison of frequencies - cantilever plate | 94 |
| 4.2 | Comparison of normalized mode shapes - cantilever plate | 95 |
| 4.3 | Mode shapes compared to Ref. [41] - cantilever plate | 96 |
| 4.4 | Frequencies and mode shapes compared to Ref. [41] - cantilever plate and different panel elements | 97 |
| 4.5 | Comparison of frequencies - free-free plate | 98 |
| 4.6 | Frequencies and mode shapes compared to Ref. [41] - cantilever plate as panel assemblies | 99 |
| 4.7 | Natural periods compared to full finite element model - homogeneous single bay shear wall | 101 |
| 4.8 | Mode shapes compared to full finite element model - single bay shear wall with concentrated floor masses | 102 |
| 4.9 | Natural periods compared to full finite element model - coupled shear wall | 103 |

<!-- page ix -->

| NUMBER | DESCRIPTION | PAGE |
|---|---|---|
| 5.1 | Comparison of connector shear stiffness definition | 176 |
| 5.2 | Absolute response values | 177 |
| 5.3 | Forces in horizontal joints due to vertical dead load and lateral seismic load for different connector shear stiffness, $k_v = 10^n$ kips/ft | 178 |
| 5.4 | Linear stiffness transitions | 179 |
| 5.5 | Smooth stiffness transitions | 180 |
| 5.6 | Ratios for fundamental period and top deflection for structure with panels missing at different floor levels | 181 |
| 5.7 | Force reduction factors $\mu_v$ along structure height | 182 |
| A.1 | Operation count and storage requirement for block eliminations | 242 |

<!-- page idx 13 -->

LIST OF FIGURES

<!-- page x -->

## LIST OF FIGURES

| FIGURE | DESCRIPTION | PAGE |
|---|---|---|
| 2.1 | Typical examples of super finite elements (a) line elements, (b) rectangular elements, and (c) trapezoidal elements | 33 |
| 3.1 | Storage schemes for stiffness and mass matrix | 65 |
| 3.2 | Growth scheme of the level-four panel element | 66 |
| 3.3 | Numbering of 4-node elements; (a) nodal numbering, (b) degrees of freedom for plane stress, and (c) degrees of freedom for plate bending | 67 |
| 3.4 | Coupling in level three (example 1); (a) level one and level two elements,and (b) level three elements | 68 |
| 3.5 | Coupling in level three (example 2); (a) level one and level two elements, and (b) level three element | 69 |
| 3.6 | Coupling in level four (example 1) | 70 |
| 3.7 | Coupling in level four (example 2); (a) nodal numbering for level three element, and (b) nodal numbering for level four element before reduction of internal nodes | 71 |
| 3.8 | Storage scheme for stress-displacement matrix | 72 |
| 3.9 | Example for stress point locations; (a) basic 4-node element, and (b) panel element | 73 |
| 4.1 | Panel element models for free vibration in plate bending; (a) cantilever plate, and (b) free-free plate | 104 |
| 4.2 | Lumping of panel mass in lateral direction; (a) consistent lumping, and (b) lumping by tributary areas | 105 |

<!-- page xi -->

| FIGURE | DESCRIPTION | PAGE |
|---|---|---|
| 4.3 | Comparison of mode shapes for cantilever plate | 106 |
| 4.4 | Single bay shear wall; (a) full finite element model, and (b) - (d) using panel elements (1 ft. = 0.305 m.) | 107 |
| 4.5 | Effect of floor mass intensity on difference in natural periods compared to the full finite element model | 108 |
| 4.6 | Coupled shear wall for dynamic analysis; (a) full finite element model, and (b) panel substructure representation (1 ft = 0.305 m) | 110 |
| 4.7 | Coupled shear wall for static analysis; (a) full finite element model (from [44]), and (b) panel substructure representation (1 ft = 0.305 m) | 111 |
| 4.8 | Lateral deflection under static loading; left wall (1 ft = 0.305 m) | 112 |
| 4.9 | Isobars of $\sigma_y$ stresses due to static loading in lower left pier $(1 \text{ kip/ft}^2 = 47.9 \text{ kN/m}^2)$ | 113 |
| 4.10 | Cantilever beam under static loading; (a) full finite element model, and (b) panel substructure (1 in = 2.54 cm, 1 kip = 4.45 kN) | 114 |
| 4.11 | Normal stress $\sigma_y$ and shear stress $\sigma_{xy}$ at different cross- sections of cantilever beam (1 in = 2.54 cm, 1 ksi = 6.9 $\text{MN/m}^2)$. | 115 |
| 5.1 | Elevation of panel structure | 183 |
| 5.2 | Connector element: (a) idealization, and (b) degrees of freedom | 184 |
| 5.3 | Panel elements and storey arrangements ((a) Type(101); (b) Type(120); (c) Type (101,100/2)) | 185 |
| 5.4 | Definition of panel stiffness | 186 |
| 5.5 | Acceleration response spectra for 5 per cent damping | 187 |

<!-- page xii -->

| FIGURE | DESCRIPTION | PAGE |
|---|---|---|
| 5.6 | Normalized natural periods and modal participation factors as functions of connector shear stiffness (1 kip/ft = 14.6 kN/m) | 188 |
| 5.7 | Normalized base shear and overturning moment as functions of connector shear stiffness (1 kip/ft = 14.6 kN/m) | 189 |
| 5.8 | Normalized top and connector vertical displacements as functions of connector shear stiffness (1 kip/ft = 14.6 kN/m). | 190 |
| 5.9 | Distribution of horizontal storey shears for different connector stiffness $k_v$ normalized to; (a) base shear of monolithic wall, and (b) actual base shear (1 kip/ft = 14.6 kN/m) | 191 |
| 5.10 | Envelopes of lateral displacements for different connector stiffnesses $k_v$ normalized to; (a) top displacement of monolithic wall, and (b) actual top displacement (1 kip/ft = 14.6 kN/m) | 192 |
| 5.11 | Normalized connector shear forces and axial-to-shear force ratios for different stiffness $k_v$ (1 kip/ft = 14.6 kN/m) | 193 |
| 5.12 | Normal forces in horizontal joints for 1 g peak acceleration (El Centro Spectrum) and different connector shear stiffness $k_v$(1 kip/ft = 14.6 kN/m) | 194 |
| 5.13 | Structures with monolithic storeys: (a) monolithic top storey, (b) monolithic top and mid-height storey, and (c) monolithic mid-height storey | 195 |
| 5.14 | Effect of distribution of connector stiffness $k_v$ on normalized connector shear forces (1 kip/ft = 14.6 kN/m). | 196 |
| 5.15 | Effect of monolithic storeys at top and mid-height on normalized fundamental period (1 kip/ft = 14.6 kN/m) | 197 |

<!-- page xiii -->

| FIGURE | DESCRIPTION | PAGE |
|---|---|---|
| 5.16 | Effect of monolithic storeys at top and mid-height on normalized base shear and overturning moment (1 kip/ft = 14.6 kN/m). | 198 |
| 5.17 | Effect of monolithic storeys at top and mid-height on normalized top deflection (1 kip/ft = 14.6 kN/m) | 199 |
| 5.18 | Effect of monolithic storeys at top and at top and mid-height on deflection envelopes (1 kip/ft = 14.6 kN/m) | 200 |
| 5.19 | Normalized connector shear forces in structures with monolithic storeys for different connector stiffness $k_v$ (1 kip/ft = 14.6 kN/m) | 201 |
| 5.20 | Comparison of linear and smooth stiffness transitions for normalized connector shear forces in structures with monolithic top storey; (a) transition over 3 storeys, and (b) transition over 4 storeys $(k_v = 10^4 \text{ kips/ft } (14.6 \text{ x } 10^4\text{kN/m}))$ | 202 |
| 5.21 | Effect of length of smooth stiffness transition on normalized connector shear forces in structure with monolithic mid-height storey $(k_v = 10^4 \text{ kips/ft } (14.6 \text{ x } 10^4\text{kN/m}))$. | 203 |
| 5.22 | Structures with a panel missing at different levels in wall 2 | 204 |
| 5.23 | Structures with a panel missing at different levels in wall 3 | 205 |
| 5.24 | Effect of the level of panels missing in wall 3 on normalized horizontal storey shears $(k_v = 10^5 \text{ kips/ft } (14.6 \text{ x } 10^5\text{kN/m}))$. | 206 |
| 5.25 | Effect of the level of missing panels on normalized lateral displacements $(k_v = 10^5 \text{ kips/ft } (14.6 \text{ x } 10^5 \text{ kN/m}))$ | 207 |
| 5.26 | Effect of a panel missing at level 2-3 in wall 2 on normalized connector forces $(k_v = 10^5 \text{ kips/ft } (14.6 \text{ x } 10^5 \text{ kN/m}))$. | 208 |

<!-- page xiv -->

| FIGURE | DESCRIPTION | PAGE |
|---|---|---|
| 5.27 | Effect of a panel missing at level 6-7 in wall 2 on normalized connector forces $(k_v = 10^5 \text{ kips/ft } (14.6 \text{ x } 10^5 \text{ kN/m}))$ | 209 |
| 5.28 | Effect of a panel missing at level 10-11 in wall 2 on normalized connector forces $(k_v = 10^5 \text{ kips/ft } (14.6 \text{ x } 10^5 \text{ kN/m}))$ | 210 |
| 5.29 | Effect of a panel missing at level 2-3 in wall 3 on normalized connector forces $(k_v = 10^5 \text{ kips/ft } (14.6 \text{ x } 10^5 \text{ kN/m}))$ | 211 |
| 5.30 | Effect of a panel missing at level 6-7 in wall 3 on normalized connector forces $(k_v = 10^5 \text{ kips/ft } (14.6 \text{ x } 10^5 \text{ kN/m}))$ | 212 |
| 5.31 | Effect of a panel missing at level 10-11 in wall 3 on normalized connector forces $(k_v = 10^5 \text{ kips/ft } (14.6 \text{ x } 10^5 \text{ kN/m}))$ | 213 |
| 5.32 | Effect of asymmetric floor mass distribution on connector axial to shear force ratios (1 kip/ft = 14.6 kN/m) | 214 |
| 5.33 | Influence of connector axial stiffness $k_a$ on normalized fundamental period (1 kip/ft = 14.6 kN/m) | 215 |
| 5.34 | Influence of connector axial stiffness $k_a$ on normalized connector shear forces and axial-to-shear force ratios $(k_v = 10^4 \text{ kips/ft } (14.6 \text{ x } 10^4 \text{ kN/m}))$ | 216 |
| 5.35 | Comparison of base shears for static and dynamic analyses (NBCC-1977) and force reduction factor $\mu_v$ (1 kips/ft = 14.6 kN/m, 1 kip = 4.45 kN). | 217 |
| 5.36 | Comparison of horizontal storey shears for static and dynamic analyses (NBCC-1977), (1 kip = 4.45 kN) | 218 |
| 5.37 | Comparison of maximum connector shear forces for static and dynamic analyses (NBCC-1977) and associated force reduction factors (1 kip/ft = 14.6 kN/m, 1 kip = 4.45 kN) | 219 |

<!-- page xv -->

| FIGURE | DESCRIPTION | PAGE |
|---|---|---|
| 5.38 | Comparison of connector shear force distributions for dynamic and normalized static analyses (1 kip = 4.45 kN) | 220 |
