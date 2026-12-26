<!-- page idx 96 -->

CHAPTER IV

APPLICATIONS USING PANEL ELEMENTS

<!-- page 74 -->

# CHAPTER IV

## APPLICATIONS USING PANEL ELEMENTS

### 4.1 INTRODUCTION

In this Chapter ,the panel element described previously and represented by SUBROUTINE PANEL in Appendix D is applied as a substructure option in conjunction with the general purpose program SAP4. For the examples to be presented, full displacement continuity along boundaries between sub structures is assumed.

Emphasis is placed on structures subjected to membrane action, which includes free vibrations of shear walls. Static loading is also considered, primarily to demonstrate stress recovery. Solutions of membrane problems are compared to the solutions where a fully assembled finite element model is used.

To demonstrate accuracy and limitations of substructuring techniques in out of plane bending problems, cases of plate bending vibration are studied. Results are compared with analytic solutions.

An important aspect in dynamic analysis of structures is the representation of mass or inertia characteristics. In the previous Chapter mass matrices were assumed to be

<!-- page 75 -->

consistent and full. However, in practical applications it may be more desirable to employ a lumped mass model in order to reduce computational effort, particularly for large systems. It has been observed that, for many situations in structural engineering, the lumped mass model results in solutions of sufficient accuracy [26]. A lumped mass option is therefore introduced for the panel element.

Mass lumping is conveniently achieved by distributing the total mass of the substructure along the diagonal of the mass matrix according to the diagonal terms of the consistent mass matrix. This procedure is applied easily when only translational degrees of freedom exist, as in plane stress elements or, more generally in all isoparametric finite elements. However, difficulties arise when rotational degrees of freedom are introduced, as may occur in plate bending. The latter is discussed in Section 4.2.

The predominant influence of mass concentration at floor levels in multi-storey structures may override the refined mass representation of an individual panel substructure. This situation is discussed for a plane stress shear wall model in Section 4.3.

For the solution of the free vibration problem the available eigenvalue routines from SAP4 were applied when lumped mass models were used. For consistent mass representa-

<!-- page 76 -->

tion an in-core solver based on subspace iteration [21] was employed.

### 4.2 PLATE BENDING VIBRATIONS

In this Section free out of plane vibrations are studied for a single panel substructure which may be considered as one structural element. Since only the lowest modes of an individual panel are likely to contribute to overall structural response, only the first 4 modes are examined. The primary point of interest may be formulated thus; to what degree of accuracy can boundary nodes represent the dynamic properties of a substructure?

The following cases are studied using a non-conforming plate bending element [6 ]:

(1) Cantilever plate - investigated for accuracy of frequencies and mode shapes when consistent and lumped mass models are used.

(2) Square free-free plate - studied for accuracy of frequencies when consistent and lumped mass models are used.

(3) Cantilever plate - where internal degrees of freedom are introduced by employing panel assemblies.

<!-- page 77 -->

#### 4.2.1 Single Panel Element as Cantilever Plate

Dimensions, boundary node arrangement and mesh size of the panel element investigated are shown in Fig.4.1(a). Plate thickness is assumed as 0.1 in. (2.54 mm) and material properties are: Young's modulus = 3.0 x $10^4$ ksi (2.07 x $10^5$ MN/m$^2$), Poisson's ratio = 0.3 and mass density = 0.733 x $10^{-6}$ kips-sec$^2$/in$^4$(0.00785 kg/cm$^3$). Results, expressed in terms of the four lowest natural frequencies with corresponding mode shapes, are compared to analytic solutions published by Barton [41]. The latter are based on 18-term Rayleigh-Ritz expansions and agree well with experimental results. Influence of the following parameters on accuracy for the free vibration problem are investigated:

(1) Consistent and lumped mass models using different strategies for lumping of rotary terms.

(2) Influence of variations in boundary nodes and mesh size.

At the basic element level (zero level) the mass matrix can be introduced either as consistent or as diagonally lumped. The final panel mass matrix is in both cases consistent, and in both cases the computational effort is practically the same. A study of plate bending vibrations showed that it is more desirable to start with a consistent mass matrix, for the following reasons: First, a noticeable improvement in accuracy

<!-- page 78 -->

is achieved, assuming a consistent mass matrix is also used for the solution of the eigenvalue problem. Secondly, for some deformation shapes applied during elimination, a lumped mass matrix at the basic element level leads to zero rows and columns in the consistent mass matrix of the panel element, thus resulting in numerical instabilities.

The lumping procedure for the consistent mass matrix of the panel element was established from the following considerations. Hinton et al [42] derived expressions of lumped mass terms for certain isoparametric elements, an approach equivalent to scaling the diagonal terms according to the consistent mass matrix when the total element mass is preserved. This method, which may be termed "consistent lumping", is applied in this study for the derivation of a lumped mass matrix for the panel element substructure. Figure 4.2 demonstrates lumping of the translational degrees of freedom for the panel element of Fig. 4.1(a), assuming total panel mass of unity. It is shown that consistent lumping (Fig.4.2(a)) results in mass terms that are similar to those for lumping according to assumed tributary areas (Fig.4.2(b)).

For the lumping of rotary terms four possibilities were considered:

<!-- page 79 -->

**Case A**:

Zero rotary terms are assumed.

**Case B**:

The rotary moment of inertia is taken over the thickness of the plate, for unit length, and is then multiplied by the total panel area. This quantity is distributed along the diagonal according to consistent lumping.

**Case C**:

Rotary inertia terms are used directly from the diagonal of the consistent mass matrix.

**Case D**:

The mass moment of inertia about the center of gravity of the panel is distributed according to consistent lumping.

In Table 4.1 frequencies, derived from both consistent as well as lumped models, are compared with values available in [41] using the following expression:

$$\varepsilon_F = \frac{\omega_E-\omega_A}{\omega_E} x 100 \tag{4.1}$$

<!-- page 80 -->

where

$\omega_E$ and $\omega_A$ are frequencies obtained from [41] and from the present study, respectively.

The Table demonstrates good agreement for the consistent model, whereas the use of a lumped model results in large differences for all cases. It is apparent that Cases A to C are very close, thus, the influence of rotary terms lumped according to Cases B and C are of no practical significance. Case D, on the other hand leads to an over-estimation of rotary inertia terms. Therefore, rotary inertia is not included in further investigations (i.e., Case A is used).

Shapes of the four lowest modes are compared in Table 4.2 for consistent and lumped (Case A) models, when maximum amplitudes are normalized to one. Figure 4.3 shows the normalized mode shapes for the symmetric half-plate. As a measure of accuracy the length of the residual $\varepsilon_s$ (i.e., Euklidean norm) is used, expressed as:

$$\varepsilon_s = \|\{\phi_E\} - \{\phi_A\}\|_2 \tag{4.2}$$

where

$\{\phi_E\}$ and $\{\phi_A\}$ represent mode shapes from [41] and from this study, respectively.

<!-- page 81 -->

Table 4.3 contains the corresponding $\varepsilon_s$ values for the consistent and the lumped mass models.

A decrease in the number of boundary nodes, as well as different mesh sizes, compared to the panel element of Fig. 4.1(a), is represented by two cases in Table 4.4. As apparent from the values for $\varepsilon_F$ and $\varepsilon_s$, frequencies and mode shapes are not significantly affected by these changes (compared to Tables 4.1 and 4.3).

#### 4.2.2 Single Panel Element as Free-Free Plate

The plate with free-free boundary conditions presented in Fig. 4.1(b) is investigated for frequency accuracy. Plate thickness and material properties have the same values as used in Section 4.2.1.

A free-free body requires the application of eigenvalue shifting [28] in order to eliminate rigid body modes:

$$([K] - \alpha[M])\{\phi\} - \mu[M]\{\phi\} = \{0\} \tag{4.3}$$

The natural frequencies of the plate are then expressed as $\omega_i^2 = \mu_i-\alpha$. For shift value $\alpha$ an approximation of the lowest frequency was used.

Differences in frequencies $\varepsilon_F$(see Eq. (4.1)) using [43], are presented in Table 4.5. The values of $\varepsilon_F$

<!-- page 82 -->

are in the range of those for the cantilever plate, Table 4.1. A decrease in accuracy for the consistent model in the third mode is due to the particular nature of the third modal configuration, where the maximum amplitude occurs at the center of the plate.

#### 4.2.3 Assembly of Panel Elements as Cantilever Plate

The investigations of the previous Sections have demonstrated that the use of lumped mass models in plate bending problems results in poor approximations of dynamic properties. To improve accuracy, a panel substructure may be composed of an assembly of panel elements, thereby increasing the number of degrees of freedom and at the same time introducing internal nodes.

The cantilever plate of Fig. 4.1(a) (see Section 4.2.1) is chosen for this study. Table 4.6 demonstrates the assemblies of two, four and eight-panel elements. Differences for frequencies as well as mode shapes, compared to [41], are presented for the consistent and the lumped mass model. As expected, improvements are achieved for both mass models with increasing number and distribution of nodal points over the plate. However, the Table demonstrates also that it is difficult to achieve accurate results in plate bending vibrations when lumped mass models are used. Thus, a consistent mass

<!-- page 83 -->

model should be applied for substructures whenever plate bending contributes significantly to the overall structural response, and when a distributed inertia characteristic exists.

### 4.3 STRUCTURAL PROBLEMS IN MEMBRANE ACTION

In this Section applications in the field of structural engineering are presented. Dynamic properties of the total structure are studied, rather than for the substructure only. A single panel element may represent an actual panel or a substructure, where full continuity along the boundaries between substructures is assumed.

In the following examples plane stress elements are used which include incompatible modes, unless mentioned otherwise. The mass matrix at zero element level is represented by a lumped model. For the panel element the mass matrix is derived by consistent lumping as described in Section 4.2.

The applications to follow concentrate primarily on shear wall structures and are:

(1) Free vibration analysis of a single bay shear wall where floor mass intensity is varied.

(2) Free vibration analysis of a coupled shear wall.

<!-- page 84 -->

(3) Stress recovery, demonstrated for static analysis of a coupled shear wall and a beam bending problem.

#### 4.3.1 Single Bay Shear Wall With Varied Floor Mass Intensity

The 5-storey shear wall shown in Fig. 4.4 is analyzed using the three different panel elements labelled Model A, B and C. Solutions derived for these models are compared to the full finite element assembly of Fig. 4.4(a). The models are studied for homogeneously distributed mass, as well as for mass concentrated at floor levels. Material properties are as follows: Young's modulus = 5.76 x $10^5$ kips/ft$^2$ (2.76 x $10^4$ MN/m$^2$), Poisson's ratio = 0.20 and mass density = 0.00482 kips - sec$^2$/ft$^4$ (0.0025 kg/cm$^3$). The wall thickness is assumed as 0.667 ft (0.203 m).

Differences in the periods of vibration with respect to the full finite element model, presented for the first 12 modes, are expressed as

$$\varepsilon_P = \frac{T_E-T_A}{T_A} \text{ x } 100 \tag{4.4}$$

with $T_E$ and $T_A$ representing the periods of the full model and of the models using panel elements, respectively. Values for $\varepsilon_p$, derived for homogeneous mass distribution, are shown in Table 4.7. Differences become quite large for higher modes, increasing from Model A to C. Thus, a lumped mass representa-

<!-- page 85 -->

tion for panel elements may not result in satisfactory solutions for the homogeneous shear wall. Improvement in accuracy could be achieved using a consistent mass model.

Introduction of a concentrated mass at floor levels, however, results in a more realistic situation for practical applications. Figure 4.5 presents differences in frequencies, $\varepsilon_p$, for the first 12 modes as a function of floor level mass intensity. Floor mass intensity, or "concentrated mass intensity", is expressed in terms of multiples of the total homogeneous shear wall mass, equally distributed over storey degrees of freedom. It is noted that for a concentrated mass intensity of 10 all periods up to the twelfth mode are approximated within or very close to one per cent, relative to those of the full finite element model. It was also observed that vertical extensional modes (e.g., modes 3 and 6) experience a higher rate of convergence.

Table 4.8 compares the mode shapes of Models A, B and C to those of the full model, for a concentrated mass intensity of 10. The mode shapes are represented by the displacements of five characteristic nodes (left side node at each floor level). Equation (4.2) is applied to derive the length of the residual $\varepsilon_S$, with $\{\phi_E\}$ and $\{\phi_A\}$ representing mode shapes of the full model and the model using panel elements, respectively. The magnitudes of $\varepsilon_S$ demonstrate good approximations for all 12 modes.

<!-- page 86 -->

The preceding observations indicate that degrees of freedom representing concentrated masses may become predominant in the system equation, thus resulting in close agreement of the lowest eigenpairs for the shear wall models of Fig. 4.4. For concentrated mass intensity less than 1.0, however, good agreement is achieved only for some of the lowest modes. Additionally, the curves in Fig. 4.5 may become discontinuous for higher modes (see for example the dotted lines for modes 9 and 10). This characteristic is due to changes in the sequence of modal configurations.

The application of substructuring techniques does not necessarily lead to savings in execution time, since a large bandwidth may be introduced into the system equation. In addition matrices tend to lose their sparsity due to high connectivity of substructure degrees of freedom. Thus, more iteration steps are necessary (although with fewer degrees of freedom) when subspace iteration is applied for the solution of the eigenvalue problem.

In the preceding examples, approximate execution times expressed as percentages of the full model time were:

(a) Model A.- 100 per cent

(b) Model B - 50 per cent

(c) Model C - 30 per cent.

<!-- page 87 -->

Therefore, it can be concluded that no savings in computing time can be expected when all boundary nodes of the substructure are retained. However, if some of the boundary nodes are eliminated, considerable savings can be achieved.

The results presented and evaluated in this Section can give representative guidelines for possible savings in computing time, but even more so for the range of accuracy when similar shear wall examples are analyzed using substructuring techniques. For cases with approximately the same number of degrees of freedom, adequately distributed and with concentrated mass intensity of magnitude 10 or higher, satisfactory accuracy should be obtained. If the number of degrees of freedom is increased (i.e., increase in number of storeys or bays), similar accuracy can be expected for lower concentrated mass intensity.

#### 4.3.2 Free Vibration of a Coupled Shear Wall

Figure 4.6 shows a coupled shear wall, represented by a full finite element model and by the corresponding model using panel elements. The following properties are assumed: E = 5.76 x $10^5$ kips/ft$^2$(2.76 x $10^4$ MN/m$^2$), $\nu$ = 0.20, $\rho$ = 0.00482 kips-sec$^2$/ft$^4$ (0.0025 kg/cm$^3$), and wall thickness = 1 ft (0.305 m).

<!-- page 88 -->

The modularity of this structure allows the use of panel elements in an effective way. Figure 4.6(b) shows that three different types of panel elements are created, leading to fairly even distribution of nodal points. Thus, good approximation to the full model can be expected, even for low concentrated mass intensity. It is noted that additional nodes are introduced at the two piers and in connecting beams, to improve mass representation.

In Table 4.9 the first 12 periods for the 2 models are compared. Values for $\varepsilon_p$, derived from Eq. (4.4), indicate only small differences between the periods of the two models when mass distribution is homogeneous. Accuracy, however, is still noticeably improved when concentrated floor masses are introduced. For this example, only the weight of floor slabs is considered (slab thickness = 7 in. (0.178 m), span = 24 ft (7.36 m)), leading to a concentrated mass intensity of 3.2.

Execution time for the model using the panel element representation was 85 to 90 per cent that of the full finite element model. The real advantage for using panel elements in this case, however, was demonstrated by a simple and short formulation of the input data.

<!-- page 89 -->

#### 4.3.3 Static Analysis of a Coupled Shear Wall

A coupled shear wall, similar to the one discussed in the previous Section, is taken from [44]. The full model, as applied in [44], and its panel representation are shown in Figs. 4.7(a) and 4.7(b), respectively. Material properties are: E = 4.0 x $10^6$ psi (2.76 x $10^4$ MN/$m^2$), and $\nu$ = 0.4. Wall thickness is assumed as 1 ft (0.305 m). Lateral loading is indicated in Fig. 4.7(a) and corresponds to [44]. For this analysis plane stress elements, without incompatible modes, are used.

Distribution of nodal points is not important in a static analysis. Thus, when applying panel elements, only those nodes are retained which are needed for connectivity and symmetry, together with nodes where displacement output is desired. Figure 4.7(b) demonstrates the use of four different panel elements.

Lateral displacements of the left wall are plotted in Fig. 4.8. Results obtained using panel elements are identical to [44]. A stress recovery is performed for the lower left pier. Corresponding to Fig. 3.9(a), two stress points are introduced for the basic element: $\xi_1$ = 0.25, $\eta_1$ = 0.5 and $\xi_2$ = 0.75, $\eta_2$ = 0.5. This arrangement gives full information for normal stress $\sigma_y$ in the y-direction, inside the basic

<!-- page 90 -->

4-node element. Figure 4.9 shows the isobars of $\sigma_y$. These are in good agreement with [44].

#### 4.3.4 Stress Recovery for Cantilever Beam

A cantilever beam represented by one panel element (Type (140)) and the corresponding full model are shown in Figs. 4.10(b) and 4.10(a), respectively. Material properties are: E = 3.0 x $10^4$ ksi(2.07 x $10^5$ MN/$m^2$) and $\nu$ = 0.3. Beam width is assumed as 0.5 in. (1.27 cm). The total load of 1 kip(4.45 kN) is applied at nodal points according to a parabolic distribution.

This example demonstrates stress recovery within the substructure. Two stress points are selected in the same manner as in Section 4.3.3; thus, full information is available for normal stresses $\sigma_y$ and shear stresses $\sigma_{xy}$, along $\eta$ = 0.5 in each basic element. Magnitudes of $\sigma_y$ and $\sigma_{xy}$ are plotted for several sections along the y-axis, as shown in Fig. 4.11. These stresses were compared with an analysis using the full model and one stress point per basic element. The results obtained agreed to machine precision.

<!-- page 91 -->

### 4.4 SUMMARY

The panel element derived in Chapter III and attached to the element library of SAP4 was, in the previous Chapter, applied as an effective substructure option. Accuracy achieved and effectiveness with respect to execution time, as well as general applicability, were discussed for examples in plate bending vibrations, plane stress vibrations and in stress recovery. The observations noted are summarized below:

(a) Free vibration analyses for a cantilever plate and a free-free plate, both consisting of a single panel element (Fig. 4.1), were compared to analytic solutions. Studies of mass representation resulted in the following conclusions:

(i) A consistent mass model leads to good approximations of frequencies and associated mode shapes (Fig. 4.3 and Tables 4.1 through 4.6).

(ii) Lumped mass models derived by "consistent lumping" (see Section 4.2.1) did not result in satisfactory solutions (Tables 4.1 and 4.4 through 4.5). Different strategies for lumping of rotational degrees of freedom indicated that inclusion of lumped rotary inertia terms

<!-- page 92 -->

is not necessary. Improvement can be achieved by introducing internal nodes using panel assemblies (Table 4.6).

(b) For free vibration of a one-bay shear wall (Fig.4.4) and a coupled shear wall (Fig. 4.6), comparison with the equivalent full finite element model provided the following conclusions:

(i) A lumped mass representation for panel element substructures leads to accurate results, provided (1) nodal points are adequately distributed, or (2) concentrated masses are introduced which are of predominant influence relative to panel masses (Fig.4.5).

(ii) Execution time can be significantly reduced when panel elements are applied (Models B and C of Fig. 4.4). However, if all boundary nodes are retained, no savings can be expected (Model A in Fig.4.4).

(iii) Use of panel elements as a substructure option results in significant savings in data preparation.

(c) A static analysis of a coupled shear wall (Fig.4.7) and a cantilever beam (Fig.4.10) demonstrated the

<!-- page 93 -->

effectiveness of the stress recovery scheme (Figs. 4.9 and 4.11).

<!-- page 94 -->

TABLE 4.1  COMPARISON OF FREQUENCIES - CANTILEVER PLATE

| Mode | Frequencies (cps) Ref. [44] | Frequencies (cps) Consistent Mass | ε_F Consistent Mass | ε_F Lumped Mass CASE A | ε_F Lumped Mass CASE B | ε_F Lumped Mass CASE C | ε_F Lumped Mass CASE D |
|---|---|---|---|---|---|---|---|
| 1 | 840 | 838 | 0.20 | 7.7 | 7.8 | 9.0 | 58.0 |
| 2 | 3613 | 3614 | -0.03 | 34.0 | 34.0 | 34.0 | 62.0 |
| 3 | 5350 | 5350 | -2.3 | 19.5 | 20.0 | 21.0 | 65.0 |
| 4 | 11930 | 11930 | -1.2 | 36.6 | 37.0 | 38.0 | 62.0 |

<!-- page 95 -->

TABLE 4.2  COMPARISON OF NORMALIZED MODE SHAPES - CANTILEVER PLATE

| Mode | Node No. | Ref. [41] | Consistent Mass | Lumped Mass CASE A |
|---|---|---|---|---|
|  | 1 | 0.089 | 0.087 | 0.084 |
|  | 2 | 0.328 | 0.327 | 0.321 |
| 1 | 3 | 0.651 | 0.649 | 0.644 |
|  | 4 | 0.997 | 0.997 | 0.997 |
|  | 5 | 0.998 | 0.999 | 0.999 |
|  | 6 | 1.0 | 1.0 | 1.0 |
|  | 1 | 0.234 | 0.245 | 0.264 |
|  | 2 | 0.609 | 0.600 | 0.639 |
| 2 | 3 | 0.845 | 0.864 | 0.889 |
|  | 4 | 1.0 | 1.0 | 1.0 |
|  | 5 | 0.504 | 0.505 | 0.505 |
|  | 6 | 0.0 | 0.0 | 0.0 |
|  | 1 | 0.432 | 0.439 | 0.502 |
|  | 2 | 0.758 | 0.803 | 1.0 |
| 3 | 3 | 0.192 | 0.247 | 0.490 |
|  | 4 | -0.952 | -0.935 | -0.771 |
|  | 5 | -0.972 | -0.982 | -0.875 |
|  | 6 | -1.0 | -1.0 | -0.917 |
|  | 1 | 0.592 | 0.580 | 0.477 |
|  | 2 | 0.681 | 0.715 | 0.532 |
| 4 | 3 | -0.133 | -0.113 | -0.278 |
|  | 4 | -1.0 | -1.0 | -1.0 |
|  | 5 | -0.530 | -0.540 | -0.539 |
|  | 6 | 0.0 | 0.0 | 0.0 |

<!-- page 96 -->

TABLE 4.3  MODE SHAPES COMPARED TO REF. [41] - CANTILEVER PLATE

| Mode | ε_s Consistent Mass | ε_s Lumped Mass CASE A |
|---|---|---|
| 1 | 0.001 | 0.005 |
| 2 | 0.011 | 0.026 |
| 3 | 0.018 | 0.234 |
| 4 | 0.025 | 0.158 |

<!-- page 97 -->

TABLE 4.4  FREQUENCIES AND MODE SHAPES COMPARED TO REF. [41] - CANTILEVER PLATE AND DIFFERENT PANEL ELEMENTS

| Panel Element Type | Mode | Consistent Mass ε_F | Consistent Mass ε_s | Lumped Mass CASE A ε_F | Lumped Mass CASE A ε_s |
|---|---|---|---|---|---|
| (100,101/2) — [data](../elements/elem-100-101-2.json) · [svg](../elements/elem-100-101-2.svg) | 1 | 0.10 | 0.002 | 7.5 | 0.007 |
| (100,101/2) | 2 | -0.30 | 0.003 | 35.0 | 0.018 |
| (100,101/2) | 3 | -2.8 | 0.022 | 19.6 | 0.239 |
| (100,101/2) | 4 | -0.40 | 0.020 | 39.7 | 0.126 |
| (3,100,110,110/1,2,2) — [data](../elements/elem-3-100-110-110-1-2-2.json) · [svg](../elements/elem-3-100-110-110-1-2-2.svg) | 1 | 0.20 | 0.001 | 8.1 | 0.006 |
| (3,100,110,110/1,2,2) | 2 | -0.20 | 0.004 | 35.2 | 0.027 |
| (3,100,110,110/1,2,2) | 3 | -2.8 | 0.018 | 21.7 | 0.222 |
| (3,100,110,110/1,2,2) | 4 | -2.7 | 0.022 | 38.3 | 0.147 |

<!-- page 98 -->

TABLE 4.5  COMPARISON OF FREQUENCIES - FREE-FREE PLATE

| Mode | Frequencies (cps) Ref. [43] | Frequencies (cps) Consistent Mass | ε_F Consistent Mass | ε_F Lumped Mass (CASE A) |
|---|---|---|---|---|
| 1 | 3257 | 3302 | -1.4 | 23.1 |
| 2 | 4738 | 4807 | -1.4 | 38.0 |
| 3 | 5900 | 6642 | -9.1 | 11.0 |
| 4 | 8500 | 8585 | -1.0 | 38.0 |

<!-- page 99 -->

TABLE 4.6  FREQUENCIES AND MODE SHAPES COMPARED TO REF. [41] - CANTILEVER PLATE AS PANEL ASSEMBLIES

| Panel Element Type | Mode | Consistent Mass ε_F | Consistent Mass ε_s | Lumped Mass CASE A ε_F | Lumped Mass CASE A ε_s |
|---|---|---|---|---|---|
| 2 x (1,101/1,1) | 1 | 0.3 | 0.0008 | 5.4 | 0.005 |
| 2 x (1,101/1,1) | 2 | 0.1 | 0.005 | 23.4 | 0.003 |
| 2 x (1,101/1,1) | 3 | -0.5 | 0.010 | 18.2 | 0.018 |
| 2 x (1,101/1,1) | 4 | -0.2 | 0.024 | 25.0 | 0.039 |
| 2 x (102) | 1 | 0.1 | 0.001 | 3.6 | 0.004 |
| 2 x (102) | 2 | -0.03 | 0.011 | 15.6 | 0.012 |
| 2 x (102) | 3 | -0.7 | 0.011 | 10.8 | 0.116 |
| 2 x (102) | 4 | -0.4 | 0.021 | 20.0 | 0.041 |

<!-- page 100 -->

TABLE 4.6 (continued)

| Panel Element Type | Mode | Consistent Mass ε_F | Consistent Mass ε_s | Lumped Mass CASE A ε_F | Lumped Mass CASE A ε_s |
|---|---|---|---|---|---|
| 4 x (1,101/2,2) | 1 | 0.2 | 0.001 | 2.1 | 0.002 |
| 4 x (1,101/2,2) | 2 | 0.08 | 0.004 | 14.1 | 0.003 |
| 4 x (1,101/2,2) | 3 | -0.4 | 0.011 | 7.7 | 0.063 |
| 4 x (1,101/2,2) | 4 | 0.05 | 0.022 | 15.6 | 0.035 |
| 4 x (1,101/2,2) | 1 | 0.3 | 0.001 | 2.3 | 0.002 |
| 4 x (1,101/2,2) | 2 | 0.2 | 0.011 | 14.9 | 0.012 |
| 4 x (1,101/2,2) | 3 | 0.0 | 0.008 | 6.5 | 0.054 |
| 4 x (1,101/2,2) | 4 | 0.1 | 0.023 | 15.7 | 0.053 |
| 8 x (101) | 1 | 0.2 | 0.001 | 1.5 | 0.002 |
| 8 x (101) | 2 | 0.1 | 0.011 | 10.4 | 0.011 |
| 8 x (101) | 3 | -0.3 | 0.011 | 4.8 | 0.039 |
| 8 x (101) | 4 | 0.2 | 0.021 | 9.1 | 0.026 |

<!-- page 101 -->

TABLE 4.7  NATURAL PERIODS COMPARED TO FULL FINITE ELEMENT MODEL - HOMOGENEOUS SINGLE BAY SHEAR WALL

| Mode | Period (sec) FULL MODEL | ε_p MODEL A | ε_p MODEL B | ε_p MODEL C |
|---|---|---|---|---|
| 1 | 0.1455 | 1.1 | 1.2 | 1.6 |
| 2 | 0.0268 | 3.8 | 3.8 | 5.0 |
| 3 | 0.0183 | 0.2 | 0.3 | 0.4 |
| 4 | 0.0111 | 5.8 | 6.1 | 8.1 |
| 5 | 0.0067 | 8.3 | 9.1 | 12.9 |
| 6 | 0.0061 | 2.1 | 2.5 | 3.4 |
| 7 | 0.0047 | 11.9 | 13.7 | 20.6 |
| 8 | 0.0037 | 5.8 | 7.0 | 10.8 |
| 9 | 0.0036 | 0.7 | 0.3 | 8.9 |
| 10 | 0.0030 | 10.8 | 17.3 | 11.9 |
| 11 | 0.0028 | 15.3 | 17.7 | 14.7 |
| 12 | 0.0027 | 17.3 | 18.6 | 16.7 |

<!-- page 102 -->

TABLE 4.8  MODE SHAPES COMPARED TO FULL FINITE ELEMENT MODEL - SINGLE BAY SHEAR WALL WITH CONCENTRATED FLOOR MASSES

| Mode | ε_s MODEL A | ε_s MODEL B | ε_s MODEL C |
|---|---|---|---|
| 1 | 0.0001 | 0.0001 | 0.0002 |
| 2 | 0.0025 | 0.0029 | 0.0043 |
| 3 | 0.0005 | 0.0004 | 0.0003 |
| 4 | 0.0042 | 0.0049 | 0.0072 |
| 5 | 0.0047 | 0.0060 | 0.0096 |
| 6 | 0.0100 | 0.0083 | 0.0097 |
| 7 | 0.0059 | 0.0087 | 0.0150 |
| 8 | 0.0072 | 0.0047 | 0.0059 |
| 9 | 0.0084 | 0.0038 | 0.0046 |
| 10 | 0.0690 | 0.0770 | 0.0640 |
| 11 | 0.0640 | 0.0770 | 0.0790 |
| 12 | 0.0062 | 0.0160 | 0.0670 |

<!-- page 103 -->

TABLE 4.9  NATURAL PERIODS COMPARED TO FULL FINITE ELEMENT MODEL - COUPLED SHEAR WALL

|  | Mode | Period (sec) FULL MODEL | Period (sec) USING PANEL ELEMENTS | ε_p |
|---|---|---|---|---|
| Homogeneous Wall | 1 | 0.1895 | 0.1902 | 0.50 |
| Homogeneous Wall | 2 | 0.0420 | 0.0414 | 1.50 |
| Homogeneous Wall | 3 | 0.0330 | 0.0329 | 0.40 |
| Homogeneous Wall | 4 | 0.0314 | 0.0312 | 0.84 |
| Homogeneous Wall | 5 | 0.0186 | 0.0185 | 1.50 |
| Homogeneous Wall | 6 | 0.0185 | 0.0181 | 2.10 |
| Homogeneous Wall | 7 | 0.0174 | 0.0175 | 0.56 |
| Homogeneous Wall | 8 | 0.0150 | 0.0149 | 0.65 |
| Homogeneous Wall | 9 | 0.0138 | 0.0136 | 0.88 |
| Homogeneous Wall | 10 | 0.0130 | 0.0127 | 2.20 |
| Homogeneous Wall | 11 | 0.0128 | 0.0124 | 2.90 |
| Homogeneous Wall | 12 | 0.0127 | 0.0123 | 3.10 |
| Including Floor Masses | 1 | 0.4390 | 0.4386 | 0.09 |
| Including Floor Masses | 2 | 0.0932 | 0.0935 | 0.28 |
| Including Floor Masses | 3 | 0.0734 | 0.0734 | 0.14 |
| Including Floor Masses | 4 | 0.0691 | 0.0692 | 0.20 |
| Including Floor Masses | 5 | 0.0430 | 0.0430 | 0.17 |
| Including Floor Masses | 6 | 0.0400 | 0.0400 | 0.08 |
| Including Floor Masses | 7 | 0.0389 | 0.0391 | 0.66 |
| Including Floor Masses | 8 | 0.0363 | 0.0364 | 0.25 |
| Including Floor Masses | 9 | 0.0340 | 0.0342 | 0.44 |
| Including Floor Masses | 10 | 0.0332 | 0.0334 | 0.53 |
| Including Floor Masses | 11 | 0.0330 | 0.0332 | 0.56 |
| Including Floor Masses | 12 | 0.0329 | 0.0331 | 0.59 |

<!-- page 104 -->

![FIG. 4.1 — Panel element models for free vibration in plate bending; (a) cantilever plate, and (b) free-free plate](../figures/fig-4-1.png)

FIG. 4.1  PANEL ELEMENT MODELS FOR FREE VIBRATION IN PLATE BENDING; (a) CANTILEVER PLATE, AND (b) FREE-FREE PLATE

<!-- page 105 -->

![FIG. 4.2 — Lumping of panel mass in lateral direction; (a) consistent lumping, and (b) lumping by tributary areas](../figures/fig-4-2.png)

FIG. 4.2  LUMPING OF PANEL MASS IN LATERAL DIRECTION; (a) CONSISTENT LUMPING, AND (b) LUMPING BY TRIBUTARY AREAS

<!-- page 106 -->

![FIG. 4.3 — Comparison of mode shapes for cantilever plate](../figures/fig-4-3.png)

FIG. 4.3  COMPARISON OF MODE SHAPES FOR CANTILEVER PLATE

<!-- page 107 -->

![FIG. 4.4 — Single bay shear wall; (a) full finite element model, and (b) - (d) using panel elements (1 ft = 0.305 m)](../figures/fig-4-4.png)

FIG. 4.4  SINGLE BAY SHEAR WALL; (a) FULL FINITE ELEMENT MODEL, AND (b) - (d) USING PANEL ELEMENTS (1 ft = 0.305 m)

<!-- page 108 -->

![FIG. 4.5 — Effect of floor mass intensity on difference in natural periods compared to the full finite element model](../figures/fig-4-5.png)

FIG. 4.5  EFFECT OF FLOOR MASS INTENSITY ON DIFFERENCE IN NATURAL PERIODS COMPARED TO THE FULL FINITE ELEMENT MODEL

<!-- page 109 -->

![FIG. 4.5 — (continued)](../figures/fig-4-5-continued.png)

FIGURE 4.5  (continued)

<!-- page 110 -->

![FIG. 4.6 — Coupled shear wall for dynamic analysis; (a) full finite element model, and (b) panel substructure representation (1 ft = 0.305 m)](../figures/fig-4-6.png)

FIG. 4.6  COUPLED SHEAR WALL FOR DYNAMIC ANALYSIS; (a) FULL FINITE ELEMENT MODEL, AND (b) PANEL SUBSTRUCTURE REPRESENTATION (1 ft = 0.305 m)

<!-- page 111 -->

![FIG. 4.7 — Coupled shear wall for static analysis; (a) full finite element model (from [44]), and (b) panel substructure representation (1 ft = 0.305 m)](../figures/fig-4-7.png)

FIG. 4.7  COUPLED SHEAR WALL FOR STATIC ANALYSIS; (a) FULL FINITE ELEMENT MODEL (FROM [44]), AND (b) PANEL SUBSTRUCTURE REPRESENTATION (1 ft = 0.305 m)

<!-- page 112 -->

![FIG. 4.8 — Lateral deflection under static loading; left wall (1 ft = 0.305 m)](../figures/fig-4-8.png)

FIG. 4.8  LATERAL DEFLECTION UNDER STATIC LOADING; LEFT WALL (1 ft = 0.305 m)

<!-- page 113 -->

![FIG. 4.9 — Isobars of σ_y stresses due to static loading in lower left pier (1 kip/ft² = 47.9 kN/m²)](../figures/fig-4-9.png)

FIG. 4.9  ISOBARS OF $\sigma_y$ STRESSES DUE TO STATIC LOADING IN LOWER LEFT PIER (1 kip/ft$^2$ = 47.9 kN/m$^2$)

<!-- page 114 -->

![FIG. 4.10 — Cantilever beam under static loading; (a) full finite element model, and (b) panel substructure (1 in = 2.54 cm, 1 kip = 4.45 kN)](../figures/fig-4-10.png)

FIG. 4.10  CANTILEVER BEAM UNDER STATIC LOADING; (a) FULL FINITE ELEMENT MODEL, AND (b) PANEL SUBSTRUCTURE (1 in = 2.54 cm, 1 kip = 4.45 kN)

<!-- page 115 -->

![FIG. 4.11 — Normal stress σ_y and shear stress σ_xy at different cross - sections of cantilever beam (1 in = 2.54 cm, 1 ksi = 6.9 MN/m²)](../figures/fig-4-11.png)

FIG. 4.11  NORMAL STRESS $\sigma_y$ AND SHEAR STRESS $\sigma_{xy}$ AT DIFFERENT CROSS - SECTIONS OF CANTILEVER BEAM (1 in = 2.54 cm, 1 ksi = 6.9 MN/m$^2$)
