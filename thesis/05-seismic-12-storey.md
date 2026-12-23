<!-- page idx 139 -->

CHAPTER V

SEISMIC BEHAVIOUR OF A 12-STOREY PRECAST PANEL SHEAR WALL

<!-- page 116 -->

# CHAPTER V

## SEISMIC BEHAVIOUR OF A 12-STOREY PRECAST PANEL SHEAR WALL

### 5.1 INTRODUCTION

In the first part of this study, a panel element was developed using a super finite element technique. Special considerations which are necessary in dynamic substructuring, such as mass representation and adequate distribution of degrees of freedom over the structure, were discussed in detail. Illustrative examples were presented, for plate bending and shear wall problems, representing applications of panel elements as a substructure option for cases where full continuity exists at the interface of substructures.

The real potential of panel elements in the field of structural engineering lies, however, in applications for prefabricated structures or, more precisely, for large-panel structures. Here, panel elements represent prefabricated concrete panels or panels manufactured of other materials, such as corrugated steel. The resulting analysis becomes particularly efficient when panels are connected only at discrete points since a large number of boundary nodes can be eliminated; band width of system matrices, normally increased when applying substructuring techniques, is then significantly decreased.

<!-- page 117 -->

Precast panel structures are generally visualized as three-dimensional panel assemblies where the main difference from conventional construction lies in the existence of connections at joints between panels, introducing discontinuities into the otherwise monolithic structure. Vertical in-plane panel walls maintain their function as shear walls to resist lateral loads; joint discontinuities along vertical or horizontal lines, however, introduce new aspects into shear wall design and analysis.

If full continuity at horizontal joints exists because of governing vertical loads - a commonly used assumption - individual "panel-columns" act as "elementary cantilevers" interconnected at their vertical interfaces. Alternatively, the shear wall as a whole may be described as a "complex cantilever" and belongs to the category of coupled shear walls.

The literature for precast panel structures involves the area of construction with large prefabricates in a more general sense, which includes also behaviour and design of joints and connections across joints. From the analytical viewpoint, and considering lateral load resistance, it encompasses the field of shear wall design with particular emphasis on coupled shear walls.

<!-- page 118 -->

Lewicki [45], followed by others [46,47], reviewed procedures for design as well as analysis of fully-panelized and semi-panelized (i.e., with cast-in-place floors) systems. Vertical continuous shear joints attracted most of the attention in the area of connections in panel structures and were studied and reviewed by Lewicki and Pauw [48], as well as by Cholewicki [49] and Olesen [50]. Shemie [51,52] investigated the strength and slip behaviour of discrete connectors for a particular prefabricated system.

The coupled shear wall problem has been solved mostly for uniform cantilevers by assuming a continuous shear and moment resisting lamina, using differential equations or energy methods. Originally proposed by Rosman [53], numerous investigations have been reported for static loading, while more recent developments have concentrated on dynamic analysis [54,55,56,57]. Paulay [58] presented a comprehensive work on shear wall as well as coupled shear wall design for seismic loading. In a recent study by MacLeod [59] an extensive literature review is given on coupled shear wall analysis.

Analytical work on shear walls, with particular attention to panel structures, was performed by Stafford-Smith and Lau [60] who investigated static stability in panel assemblies including three-dimensional cases. Burnett and Rajendra [61] investigated a panelized wall system coupl-

<!-- page 119 -->

ed by floor slabs and subjected to lateral static loading. Different degrees of fixity in the wall-to-floor connections were assumed with vertical joints either rigid or fully plastic.

Failure sequences were studied by Stafford-Smith and Rahman [62] in order to establish a collapse limit state for precast panel structures, using the finite element method and assuming strength models for joints. Pollner et al [63] analyzed large-panel shear walls with full fixity in horizontal joints, assuming non-linear vertical joint, and lintel beam, characteristics and applying stepwise lateral static loading; a matrix formulation was used in the analysis. A linear dynamic analysis of large precast panel buildings with panels represented by substructures was performed by Frank et al [64]. Horizontal joints, modeled by anisotropic finite elements, were the major parameter in this study.

The present study examines the dynamic behaviour of a large-panel shear wall using response spectrum analysis to account for seismic loading. Horizontal joints are assumed to be rigid (i.e., elementary cantilevers exist) and discrete connectors are located along the vertical joints at floor levels. Elastic behaviour is assumed throughout the structure. The panel structure itself consists of 12 storeys and 3 bays, where panels extend over one storey and one bay. The substructuring technique presented in Chapters III and IV is applied for efficient panel modelling.

<!-- page 120 -->

The first part of the investigation deals with variations in structural response due to connector shear stiffness, where magnitude changes from rigid to fully flexible while full rigidity in the axial direction is assumed. The effect of non-uniform distribution of connector shear stiffness along the height of the structure is examined; this includes the introduction of monolithic storeys.

In the second part of this investigation the effect of horizontal discontinuities is studied, created by a missing panel or by non-uniform floor mass distribution. Assessment of the importance of connector axial stiffness and a comparison of dynamic analysis to a code static loading concludes the investigation.

Response characteristics are evaluated for overall structural behaviour. However, emphasis is placed on forces incurred in connectors since connections represent the major problem in the design of precast panel structures.

### 5.2 COMPONENTS OF PANEL STRUCTURES

#### 5.2.1 Overall Structural Functioning

A precast panel structure must fulfill the same structural functions in terms of vertical and horizontal loading as does a conventional fully monolithic structure. Principal differences lie in the more industrialized fabri-

<!-- page 121 -->

cation and erection procedures, which leads immediately to the problem of joints and connections. The main elements in a panel structure are therefore the panels and the connections or joints between panels. Force transmission across joints can take place in a continuous fashion or through discrete connectors.

An additional consideration, common to conventional monolithic structures as well as to panelized systems but not included in this study, is the interaction between vertical walls and the horizontal slab - or horizontal floor panels - where the slab introduces gravity loads to the walls and performs also the important function of a stiff diaphragm distributing lateral loads to individual resisting walls. The latter are represented in this case by vertical panel assemblies functioning as shear walls.

Stability concepts in panelized systems are generally of a more complex nature than encountered for monolithic structures. Local failure of one panel, e.g., due to failure of connectors at the joints, may lead to partial or overall collapse of the structure, commonly known as progressive collapse.

<!-- page 122 -->

#### 5.2.2 Panels

In a panel shear wall a single panel or several panels, could be used to extend over the wall width; in the case of a single panel no vertical joints exist. In height, a panel extends normally over one or two storeys. Panel thickness can vary according to building height. Very often, however, panel dimensions are governed by practical considerations such as transportation, for example.

Forces in wall panels are mainly due to membrane action. The magnitude and nature of membrane forces depend largely on the location of the panel in the shear wall and on the type of connections introducing these forces. Special provisions (e.g., in reinforcement) may be necessary when force concentrations exist. Ribs, particularly along panel edges, may improve panel performance and overall strength, as well as the detailing of the connections.

#### 5.2.3 Joints

Properties of the connections across joints influence significantly the overall rigidity of concrete panel structures, for lateral as well as vertical loading. Connection properties affecting response are mainly the shear and axial stiffness. If non-linear effects are taken into account, ductility as expressed by the force-displacement characteristics

<!-- page 123 -->

becomes important also. Connections can be classified as vertical joints, functioning predominantly as "shear joints", and as horizontal joints, which are predominantly "compression joints", although tension or shear may become critical in particular cases. Depending upon actual details, different connections may be either of the (1) continuous, or (2) discrete type.

In continuous vertical connections, shear stiffness as well as shear strength depend on the degree of reinforcement and the type of joint (e.g., keyed joints) [48,50]. In the axial direction incompressibility is usually assumed. Horizontal, continuously reinforced joints result normally in monolithic behaviour. This leads to the concept of elementary cantilevers in the analysis of panelized structures [46,50].

For discrete connectors, shear and axial stiffnesses are lumped at a point. Large force concentrations can occur with discrete connectors, resulting in localized strength and ductility requirements. Discrete connectors in a vertical joint, subjected mainly to shear forces, could consist of concrete components such as floor slabs or short shear beams, or they could be represented by mechanical connectors. If a mechanical device is applied, not more than two connectors should be used per side, as close as possible to the panel corners, principally for practical reasons [51]. In analysis, this arrangement allows lumping of connectors

<!-- page 124 -->

from adjacent storeys into one connector at the floor level, provided rigid horizontal joints exist.

Horizontal joints with discrete connectors are generally "drypacked" and a rigid continuity may be preserved due to vertical compressive forces and also to the accompanying frictional resistance (i.e., elementary cantilevers can be assumed in analysis). A drypacked joint should be investigated for tension under lateral loading, since discrete connectors have to accommodate the tension forces. In a tension zone continuity does not exist and non-linear characteristics are introduced into the structure and its analysis.

### 5.3 DESCRIPTION OF STRUCTURE AND ANALYTIC CONSIDERATIONS

#### 5.3.1 Geometric and Material Properties

The structure selected for study consists of the 12-storey 3-bay concrete panel shear wall shown in Fig.5.1. All panels are one storey in height (i.e., 10 ft (3.05 m)), panel width is 12 ft (3.66 m) and panel thickness is 8 inches (0.203 m). Assumed values for material properties, specified in terms of Young's modulus, Poisson's ratio and mass density, are, respectively: E = 4,000 kips/in$^2$.(2.76 x $10^7$ kN/ m$^2$),$\nu$ = 0.17 and $\rho$ = 0.00482 kips-sec$^2$/ft$^4$ (0.0025 kg/cm$^3$). Floor masses are based on a 25 ft (7.63 m) width

<!-- page 125 -->

of tributary floor area. An allowance for a 7-inch (0.178 m) concrete slab; partitions and exterior walls leads to a uniformly distributed dead load of 3.7 kips per ft-width of the wall (54 kN/m) applied at each floor level.* Assumed characteristics and properties for connectors are discussed in Section 5.3.2.

#### 5.3.2 Connector Model and Connector Stiffnesses

The mathematical model of a connector can be described by an idealized two-node spring element with 4 degrees of freedom and zero dimensions in space, as shown in Fig.5.2. The connector element stiffness matrix is then formulated simply as

$$[K]_c = \begin{bmatrix} k_a & 0 & -k_a & 0 \\ 0 & k_v & 0 & -k_v \\ -k_a & 0 & k_a & 0 \\ 0 & -k_v & 0 & k_v \end{bmatrix} \tag{5.1}$$

where $k_a$ and $k_v$ are connector axial and shear stiffness, respectively. This connector element is also described in the literature as the "bond element" [64].

\* For simplicity and to allow for possible roof loads (e.g., mechanical equipment) all storeys, including the roof have a lumped mass corresponding to 36x3.7=133.2 kips (593.o kN).

<!-- page 126 -->

Computer analysis showed that values of shear stiffness $k_v$ must be varied by an order of magnitude to effect significant changes in response. Analysis also showed that, for the present structure, a value of $k_v$ = $10^7$ kips/ft (14.6 x $10^7$ kN/in) results in fully rigid conditions. This means that $k_v$ = $10^7$ kips/ft yields the same results as for a rigid model (i.e., full continuity at connector locations), disregarding minor numerical differences. There was also no noticeable change in the rate of convergence during a subspace iteration for solution of the eigenvalue problem.

It is therefore possible to perform an analysis with values for $k_v$ ranging from $10^7$ kips/ft (14.6 x $10^7$ kN/m) to zero and model the given structure with panel-to-panel connection from full fixity at the connecting points to full flexibility between the individual cantilevers. Since the axial stiffness in vertical joints is generally of much less importance than the shear stiffness, $k_a$ was assumed as fully rigid, i.e., $k_a$ = $10^7$ kips/ft (14.6 x $10^7$ kN/m) in all of the following analyses.

To relate connector stiffness to practical values, two interpretations are possible. First, in relation to a mathematical panel model, Fig. 5.4 shows a half-panel with fixed conditions on one side and possible vertical displacements on the other. A distributed force results in a "panel

<!-- page 127 -->

stiffness" of k = 1.25 x $10^5$ kips/ft (18.2 x $10^5$ kN/m). Another, more practical, approach consists of distributing the concentrated stiffness of the panel connector and computing an equivalent distributed stiffness per unit area of the joint which can be compared to values reported in the literature [ 48,50] for continuous connections. Table 5.1 shows the relation between panel, distributed joint, and discrete connector stiffnesses.

#### 5.3.3 Summary of Assumptions

Dimensions and material properties of the investigated panel shear wall (see Fig. 5.1) were discussed in Section 5.3.1. The panel mathematical model used in the analysis is derived by applying the substructuring technique described in Chapters III and IV. Connector model and possible connector stiffnesses are presented in Section 5.3.2.

The physical assumptions related to structural behaviour and the approximations made for the finite element analysis are summarized below:

(1) Each wall, or panel column, acts as an elementary cantilever since full continuity is assumed along horizontal joints. Connections across the vertical joints between individual cantilevers exist only at floor levels, thus leading to a

<!-- page 128 -->

coupled shear wall effect.

(2) Panel walls are represented by panels extending over one bay and one storey. The finite element models of panels are shown in Fig. 5.3. Interior nodes are eliminated, whereas vertical boundary nodes may be eliminated or may remain if full continuity is desired (see Sections 5.4.1 and 5.4.2). For the basic four-node element at zero level, plane stress and incompatible displacement modes are assumed. Linear elastic behaviour exists in panel walls.

(3) Nodal points, with 2 degrees of freedom per node, exist only at connection points between panels or between panels and connectors. At the same time, nodal points are located where high mass concentrations occur, i.e., at floor levels.

(4) A lumped mass representation is used, expressed by the retained degrees of freedom. Panel masses are defined by the panel lumped mass matrix (see Sections 4.1 and 4.3), whereas floor masses are inserted separately at each floor level.

(5) The assumed mass lumping, together with the selected number of degrees of freedom, results in solutions of the reduced eigenvalue problem sufficiently

<!-- page 129 -->

accurate for practical purposes, compared to the full finite element model (see Section 4.3.1).

(6) Connection between cantilever walls is maintained by discrete connectors located at floor levels and acting as vertical and horizontal springs (Fig. 5.2(a)). Thus, transmission of shear and axial forces is ensured, while moments are not transmitted by connectors. In the axial direction connectors are assumed to be incompressible (i.e., $k_a$ = $10^7$ kips/ft (14.6 x $10^7$ kN/m)) throughout the investigation. Shear stiffness, however, is varied from rigid to fully flexible (i.e., from $k_v$ = $10^7$ kips/ft (14.6 x $10^7$ kN/m) to $k_v$ = 0). Elastic connector behaviour is assumed.

(7) Response of the structure due to earthquake excitation is predicted by the response spectrum analysis summarized in Section 5.3.4.

#### 5.3.4 Response Spectrum Analysis

All matrices in this Section represent the reduced system. Nevertheless, notations normally assigned to the full finite element model are used, e.g., $[K]$ instead of $[\bar{K}]$ (see Chapter II). For analytical modelling of the panel

<!-- page 130 -->

structure the reduced system stiffness matrix $[K]$ is assembled from panel and connector elements, whereas the reduced diagonal lumped mass matrix $\lceil M \rfloor$ receives contributions directly from floor masses in addition to the panel mass.

Solution of the eigenvalue problem (see Eq. (2.5) or (2.6)) results in frequencies $\omega$ and mode shapes $\{\phi\}$, where it is noted that the shapes are expressed by nodal horizontal and vertical displacements in x- and y-directions, respectively. This results in two different types of mode shapes, some predominantly lateral and others predominantly extensional.

Since response is evaluated for lateral ground excitation, the $i^{\underline{th}}$ modal participation factor $\gamma_i$ is evaluated for inertia forces acting in x-direction only:

$$\gamma_i = \{\phi\}^T_i \lceil M \rfloor \{I_x\} \tag{5.2}$$

where

$\{I_x\}$ is a vector selecting masses only in the x-direction with elements either zero or unity.

It is noted that the $i^{\underline{th}}$ mode shape $\{\phi\}_i$ is orthonormalized with respect to mass matrix $\lceil M \rfloor$:

<!-- page 131 -->

$$\{\phi\}^T_i \lceil M \rfloor \{\phi\}_i = 1 \tag{5.3}$$

For known spectral intensity, response is expressed by the following well known relationships [ 27]. Relative nodal displacements $\{u\}_i$ for the $i^{\underline{th}}$ mode are

$$\{u\}_i = \{\phi\}_i \gamma_i S_d \tag{5.4}$$

where

$S_d$ represents the spectral displacement as a function of natural periods of vibration.

The $i^{\underline{th}}$ modal elastic force vector $\{P\}_i$ is conveniently expressed in terms of inertia forces:

$$\{P\}_i = \lceil M \rfloor \{\phi\}_i \gamma_i S_a \tag{5.5}$$

where

$S_a$ is the spectral acceleration with

$$S_a = \omega^2 S_d \tag{5.6}$$

Modal storey shears at any level are obtained by summation of the elastic forces in x-direction from Eq, (5.5) . The modal base shear $V_i$ is then expressed as

$$V_i = [1]\{P\}_{ix} \tag{5.7}$$

<!-- page 132 -->

where

$[1]$ is a row vector of ones

$\{P\}_{ix}$ contains the lateral components (in x-direction) of $\{P\}_i$

Modal base overturning moment $M_i$ is also derived from Eq. (5.5) as

$$M_i = [x]\{P\}_{ix} \tag{5.8}$$

where

$[x]$ is a row vector with elements $x_j$ representing the height of mass $j$ above the ground.

Modal forces in connectors are computed using the displacement response from Eq. (5.4). Axial and shear forces, $F_a$ and $F_v$ respectively, for the $i^{\underline{th}}$ mode are then computed as

$$\begin{Bmatrix} F_a \\ F_v \end{Bmatrix}_i = [S]\{u\}_i \tag{5.9}$$

where stress-displacement matrix $[S]$ is derived from connector stiffness matrix $[K]_c$ of Eq. (5.1) .

Total response is obtained by combining the first N modal response values in a probabilistic fashion using root-sum-of-squares (RSS). Displacement envelope $\{u\}$, which refers in this Chapter to lateral displacements along the outside of Wall 1 (Fig. 5.1), is derived from modal values as

<!-- page 133 -->

$$u_\ell = \sqrt{u^2_{\ell 1} + u^2_{\ell 2} + \ldots + u^2_{\ell N}} \tag{5.10}$$

where

$u_\ell$ signifies the $\ell^{\underline{th}}$ element in vector $\{u\}$.

The maximum lateral top displacement D is then expressed as

$$D = u_L \tag{5.11}$$

with L representing the lateral degree of freedom on top of the structure, located on the outside of Wall 1.

Relative vertical joint displacement $\delta$ in a connector can be formulated as

$$\delta = \sqrt{(u_{r1}-u_{s1})^2+(u_{r2}-u_{s2})^2+\ldots+(u_{rN}-u_{sN})^2} \tag{5.12}$$

where

r and s signify the vertical degrees of freedom at nodes i and j (Fig.5.2(b)) for the connector under consideration.

<!-- page 134 -->

The total response for the elastic force vector $\{P\}$ is then expressed in terms of the $\ell^{\underline{th}}$ element $P_\ell$ as

$$P_\ell = \sqrt{P^2_{\ell 1}+P^2_{\ell 2}+\ldots+P^2_{\ell N}} \tag{5.13}$$

Horizontal storey shears are derived in a similar manner to that for the modal storey shears. Response for total base shear and overturning moment are expressed as

$$V = \sqrt{V^2_1+V^2_2+\ldots+V^2_N} \tag{5.14}$$

and

$$M = \sqrt{M^2_1+M^2_2+\ldots+M^2_N} \tag{5.15}$$

Connector axial and shear forces, formulated as RSS values, are then written as

$$F_a = \sqrt{F^2_{a1}+F^2_{a2}+\ldots+F^2_{aN}} \tag{5.16}$$

and

$$F_v = \sqrt{F^2_{v1}+F^2_{v2}+\ldots+F^2_{vN}} \tag{5.17}$$

The dynamic response data reported in this study employs the first 12 modes, i.e., N = 12. It was found that approximately 6 to 8 out of the 12 modes are predominently lateral, thus contributing to lateral response. The alternating predominently vertical extensional modes were in some cases recognized to appear in as early as the third location

<!-- page 135 -->

of the modal order.

Modal seismic response values are computed by employing an average spectrum based on the El Centro earthquake of 1940, N-S component, and 5 per cent damping, as given in [66]. All response computations are for this acceleration spectrum normalized to 1 g$^1$peak acceleration. Figure 5.5 shows the El Centro response spectrum as well as that suggested by the 1977 National Building Code of Canada [67] (NBCC-1977), both normalized with respect to peak acceleration.$^2$ The NBCC-1977 spectrum is used in Section 5.4.6 where a comparison of dynamic and code static analyses is presented.

### 5.4 PARAMETRIC INVESTIGATION OF SEISMIC BEHAVIOUR

In the following investigation of seismic behaviour, based on the preceding mathematical representation and response spectrum analysis, overall response of the panel structure is examined with particular emphasis on forces generated in connectors. The analysis was implemented using SAP4 in modified form. The latter involves the introduction of the panel element substructuring, as well as the connector element and computation of the seismic response parameters from Eqs. (5.12) through (5.17). The scheme of the parametric

$^1$g = gravitational constant

$^2$Acceleration response according to NBCC-1977 for 5 per cent damping may be expressed as $S_a$ = 0.433 $T^{-1}$, where $S_a \leq$ 1.0 when normalized to peak response.

<!-- page 136 -->

investigation is intended to evaluate the importance of various parameters on expected earthquake behaviour.

The effect of vertical connector shear stiffness is studied for two situations:

(1) Uniform distribution of connector shear stiffness, and

(2) Non-uniform shear stiffness distribution over the height of the structure, concentrating on structures with monolithic storeys.

The following cases are studied when constant uniformly distributed connector shear stiffness is assumed:

(1) Structures with missing panels,

(2) Asymmetric distribution of floor mass, and

(3) Connectors with varying axial stiffness.

The monolithic shear wall is used as a convenient reference for evaluation of response. The panel element of Fig. 5.3(a) models monolithic behaviour. Use of the panel element of Fig. 5.3(b), with arrangement shown in Fig.5.3(d) and employing connector stiffness $k_v$ = $10^7$ kips/ft (14.6 x $10^7$ kN/m), results, however, in differences noticeable only for higher modes, while basic response parameters remain

<!-- page 137 -->

practically unchanged. Thus, connectors with stiffness of $10^7$ kips/ft (14.6 x $10^7$ kN/m) result in a rigidly connected structure and approximate closely monolithic behaviour. It should be noted that the panel element of Fig. 5.3(b) allows free displacements along the vertical sides, while full continuity is maintained for the element of Fig. 5.3(a). The panel element from Fig. 5.3(c) used in the arrangement of Fig. 5.3(e) is applied to model monolithic storeys (Section 5.4.2.2).

Table 5.2 shows the dynamic properties and maximum response values for the monolithic or homogeneous shear wall, denoted by subscript M and based on the El Centro spectrum of Fig. 5.5 normalized to 1 g. Results, presented and discussed in the following Subsections, are normalized to the corresponding values in Table 5.2.

#### 5.4.1 Effect of Uniform Connector Shear Stiffness

With the magnitude of connector shear stiffness, uniformly distributed along the height of the structure, as the only parameter subjected to variation, the following dynamic properties and seismic response are evaluated for the panel structure when connector shear stiffness $k_v$ varies from rigid (i.e., $k_v$ = $10^7$ kips/ft (14.6 x $10^7$ kN/m)) to zero:

(1) Natural periods and modal participation factors for the four lowest lateral modes.

<!-- page 138 -->

(2) Base shear, base overturning moment, top displacement and connector maximum relative displacement.

(3) Envelopes of maximum horizontal storey shears and maximum lateral displacement over the height of the structure.

(4) Shear and axial forces in connectors - their magnitude and distribution over the height of the structure.

(5) Magnitude and distribution of stresses in horizontal joints at different floor levels.

##### 5.4.1.1 Overall Structural Response

In Fig. 5.6 lateral natural periods T and corresponding modal participation factors $\gamma$ are plotted for the four lowest lateral modes as functions of connector stiffness $k_v$, normalized, respectively, to $T_M$ and $\gamma_M$ from Table 5.2.

The diagrams show the transition from a monolithic shear wall to three individual cantilevers as connector stiffness $k_v$ decreases. Stiffness smaller than $10^2$ kips/ft (14.6 x $10^2$ kN/m) leads to the situation of free vibrating cantilevers linked only by axially stiff springs. Natural periods for the three linked cantilevers with zero shear

<!-- page 139 -->

coupling are identical to those of a single cantilever.*

Noticeable changes in modal participation factors, for modal order as well as magnitude, within the transition $k_v$ = $10^6$ to $10^2$ kips/ft(14.6 x $10^6$ to 14.6 x $10^2$ kN/m) indicate the different nature of the mode shapes caused by shear coupling (Fig. 5.6(b)).

Total response, based on the first twelve modes and using RSS modal summation, is presented in Figs. 5.7 through 5.12. Figures 5.7(a), 5.7(b) and 5.8(a) show the influence of connector stiffness $k_v$ on base shear V, base overturning moment M and top displacement D, respectively. All values are normalized as indicated.

Figure 5.8(b) shows a diagram for connector relative displacement $\delta$ at top and mid-height of the structure, normalized to $\delta_s$, the maximum relative displacement for independent cantilevers (Table 5.2). It should be noted that all response data are influenced by the form of the acceleration response spectrum, particularly since the structure (with $T_M$ = 0.55 sec) falls into the short period range.

\* This fact was verified by a separate analysis for one cantilever 12 ft (3.66 m) wide and 120 ft (36.6 m) high.

<!-- page 140 -->

The diagrams of Fig. 5.7 indicate that base shear and base overturning moment decrease by 35 and 50 per cent, respectively, as connector stiffness decreases from rigid ($k_v$ = $10^7$ kips/ft (14.6 x $10^7$ kN/m)) to zero. Assuming a panel structure with relatively soft shear connectors, e.g., $k_v$ between $10^4$ and $10^3$ kips/ft (14.6 x $10^4$ and 14.6 x $10^3$ kN/m) corresponding decreases are still in the magnitude of 20 per cent and 30 per cent. Similarly, Fig. 5.8(a) shows that top deflection is nearly four times as large for zero connector shear stiffness compared to fully monolithic behaviour. For stiffnesses between $10^4$ and $10^3$ kips/ft, increases are still as large as 80 per cent. Connector relative displacements, zero for a monolithic wall, indicate similar increases shown in Fig. 5.8(b).

Horizontal storey shears, normalized with respect to $V_M$, are shown in Fig. 5.9(a). Differences in distribution along structure height, demonstrated in Fig. 5.9(b), are more evident for normalization with respect to corresponding base shears. It is apparent that changes in storey shear distribution are noticeable only in the upper part of the structure, provided soft shear connectors are used.

Envelopes of maximum lateral displacements for different connector shear stiffness are presented in Fig.5.10, with normalization to top deflection $D_M$ of the monolithic wall in Fig. 5.10(a), and to corresponding top deflection D

<!-- page 141 -->

in Fig. 5.10(b). As for horizontal storey shears, Fig.5.10(b) shows no significant changes for deflection distributions along the height for varying stiffness $k_v$. This fact is attributable to the assumption of continuous elementary cantilevers.

On the basis of the above observations, it may be concluded that the distribution of overall structural response parameters - namely storey shears and lateral deflections - is little affected by variation of magnitude of shear stiffness in the vertical joints, provided the panel structure consists of elementary cantilevers.

##### 5.4.1.2 Forces in Connectors

Magnitude and distribution of connector forces are of particular interest in a panel structure. Figure 5.11 shows the effect of connector shear stiffness $k_v$ on connector shear force $F_v$ and on axial force $F_a$. Shear forces are normalized to $F_R$ from Table 5.2, the maximum connector shear force in the structure with rigid connectors (i.e., $k_v$ = $10^7$ kips/ft (14.6 x $10^7$ kN/m)), which occurs at the second floor level.

Figure 5.11(a) shows that maximum connector shear force decreases rapidly for decreasing shear stiffness and assumes zero values as $k_v$ approaches zero. However, locations of maximum values shift; this results in more uniform distribution of connector forces for small values of $k_v$. It

<!-- page 142 -->

is noted that stiffnesses of magnitude $k_v$ = $10^4$ and $10^3$ kips/ft (14.6 x $10^4$ and 14.6 x $10^3$ kN/m) lead to decreases in connector maximum shear force of as much as 40 per cent and 80 per cent, respectively, compared to a structure with rigid connectors.

Connector axial force $F_a$ is shown in Fig. 5.11(b), expressed as the ratio of corresponding shear force $F_v$. The magnitude of the axial force is seen to be generally small relative to the shear force. The ratio increases significantly only at the top and bottom of the structure, where corresponding shear forces are small.

It can therefore be concluded that axial connector forces in vertical joints of a panel structure are generally of minor importance if uniform cantilevers exist. Thus, shear force is the major design criterion unless soft connectors are used. Use of the latter, however, implies large deflections (Fig. 5.10).

##### 5.4.1.3 Stresses in Horizontal Joints

The valid use of the concept of elementary cantilevers, where horizontal panel connections are continuous and rigid, requires that seismic forces do not cause excessive opening or slippage in horizontal joints. Hence, the behaviour remains basically elastic. This implies that (1) the seismic axial tension does not exceed the existing axial gravity stress, and

<!-- page 143 -->

(2) the seismic shear forces do not exceed the frictional joint forces due to gravity. For the second case a coefficient of friction of $\mu$ = 0.3 was chosen which represents a conservative value for the present investigation [47]. To examine the above conditions according to the loadings of this study, stresses on horizontal joints are computed at different floor levels. These stresses are obtained in analysis by inserting fully rigid connector elements at nodal points along the horizontal joints.

In Fig. 5.12 distribution of normal force is examined at the base of the structure and at floor levels 3,6 and 9, for various values of connector shear stiffness $k_v$. The magnitude of these stresses corresponds to 1 g maximum acceleration for the El Centro spectrum. It is noticed that the maximum stress is not affected significantly by different values of shear stiffness. As expected, the stress distribution changes from the rigid case to independent panel-column resistance as connector shear stiffness varies from $10^7$ to $10^2$ kips/ft (14.6 x $10^7$ to 14.6 x $10^2$ kN/m).

The maximum normal forces, as well as maximum shear forces for different seismic intensities, are compared to dead load forces in Table 5.3. The Table compares, for each floor level, two situations for seismic loading. Case 1 is computed for a peak spectral acceleration of 0.12 g whereas Case 2 is due to 0.24 g, corresponding to magnitudes suggested in NBCC-1977 for Zones II and III, respectively, when 5 per

<!-- page 144 -->

cent damping exists.*

The comparison demonstrates that, for Case 1, seismic stresses in horizontal joints remain always smaller than the corresponding dead load stresses. For Case 2, however, it is observed that seismic axial tension exceeds gravity axial tension at the lowest three to four floor levels for $k_v \geq$ $10^4$ kips/ft (14.6 x $10^4$ kN/m), and at the lowest nine floor levels for $k_v \leq$ $10^2$ kips/ft (14.6 x $10^2$ kN/m). Also, seismic shear stresses exceed dead load stresses only in the upper two to three storeys and only if $k_v \geq$ $10^4$ kips/ft (14.6 x $10^4$ kN/m).

Thus, the assumption of elementary cantilevers is valid for the present 12-storey structure for seismic intensity up to Zone II. In areas of seismic intensity corresponding to Zone III, the assumption may be maintained provided horizontal joints are designed for adequate transmission of tensile as well as shear forces.

##### 5.4.1.4 Final Remarks

The preceding results show the transition from rigidly coupled shear walls to independent cantilevers - for all response parameters involved - when vertical shear stiffness is varied from rigid to fully flexible. Figures 5.6 through 5.8 show that

\* Peak spectral accelerations 0.12 g and 0.24 g, correspond to the ground accelerations of 0.04 g and 0.08 g, respectively.

<!-- page 145 -->

a noticeable loss in stiffness of the structure as a whole does not occur unless vertical connector shear stiffness $k_v$ decreases below values between $10^6$ and $10^5$ kips/ft (14.6 x $10^6$ and 14.6 x $10^5$ kN/m).

This was observed also by Lewicki and Pauw [48] for continuous joints between concrete panels, where a decrease in stiffness from fully rigid to approximately 25 $\text{kips/in.}^3$ (1821.0 kN/cm$^3$), (corresponding to lumped connector stiffness $k_v$ = 2.82 x $10^5$ kips/ft (41.2 x $10^5$ kN/m)) produced a decrease in rigidity of the total structure of about 5 per cent. Further decrease in connector shear stiffness, however, results in a significant loss in structural rigidity, as evident in Figs. 5.6, 5.7 and 5.8.

The 12-storey building of this study falls into the short period range, which means an increase in period of vibration - caused by softening of connector stiffness - leads to substantially reduced force attraction, in terms of base shear and overturning moment (Fig. 5.7). A designer can take advantage of this fact by using soft connectors if large deflections, particularly in the joints, can be accommodated. For severe earthquakes the structural damage can then deliberately be attracted to the vertical joints, allowing the panels themselves to remain elastic.

<!-- page 146 -->

#### 5.4.2 Effect of Irregular Distribution of Connector Shear Stiffness, Including Monolithic Storeys

The effect on structural response of the magnitude of connector shear stiffness in vertical joints, when uniformly distributed, was examined in Section 5.4.1. Variation in the distribution of shear stiffness along the height of the structure may be contemplated in practical applications. This aspect is now studied as a separate parameter. The effect of monolithic or rigid storeys on structural response is considered to be of particular interest; typical example for structures with monolithic storeys are shown in Fig. 5.13.

In this section, the following variations and discontinuities in shear stiffness distribution are investigated:

(1) Non-uniform distribution of shear stiffness over the height of the structure,

(2) Structures with a monolithic top storey, as shown in Fig. 5.13(a) , and

(3) Structures with a monolithic storey at top and at mid-height as shown in Fig. 5.13(b).

The introduction of a transition in stiffness reduces connector peak forces and is investigated for:

<!-- page 147 -->

(1) Structures with monolithic top storey (Fig. 5.13(a)), and

(2) Structures with monolithic mid-height storey (Fig. 5.13(c)).

##### 5.4.2.1 Non-Uniform Distribution of Connector Stiffness

The effect of different non-uniform distributions of connector stiffness $k_v$ on connector forces $F_v$ is studied in Fig. 5.14. Situations are examined where $k_v$ varies in a linear or a stepwise manner along the height of the structure. Linear refers, in this case, to the distribution of exponent n, where $k_v$ = $10^n$ kips/ft (14.6 x $10^n$ kN/m). From bottom to top of the structure, stiffness $k_v$ increases (Fig.5.14(b) or decreases (Fig. 5.14(a)) over the range from $10^6$ to $10^2$ kips/ft (14.6 x $10^6$ to 14.6 x $10^2$ kN/m).

For convenience, change of stiffness may be expressed in terms of "stiffness multiple" m = $k_i/k_{i+1}$ or $k_{i+1}/k_i$ with m always greater than 1; $k_i$ and $k_{i+1}$ are connector stiffnesses at floor levels i and (i+1), respectively. Stiffness changes in Fig. 5.14 are of magnitude m = 10 for stepwise variation every third floor, and m = 2.31 for linear variation at every floor. For the latter stiffness exponent n changes by 0.364 at each floor level.

<!-- page 148 -->

Figure 5.14 shows that connector forces differ significantly for linear and stepwise variations of connector shear stiffness $k_v$. It is observed that peak force characteristics are replaced by smooth distributions as the rate of change in stiffness $k_v$, over the height of the structure is decreased. Thus, it can be concluded that shear connector forces in vertical joints are sensitive to shear stiffness distribution. It is demonstrated that change of stiffness given by multiple m $\approx$ 2 produces smooth shear force distributions, whereas m $\approx$ 10 leads to the development of high peak forces. Other properties and response parameters, not shown here, do not differ appreciably for linear or stepwise distribution.

##### 5.4.2.2 Monolithic Storeys

Rigid zones, or regions of high stiffness, are generally visualized as being undesirable. Experience of structural damage during earthquakes indicates that large forces are attracted to areas of stiffness concentration. On the other hand, in panelized buildings with discrete connectors it may be advantageous to introduce fully monolithic storeys for reasons of stability. This is particularly true for highrise buildings. Introduction of rigid storeys in the panel structure considered in this study may also be understood as the stiffening of a coupled shear wall, since elementary cantilevers are assumed.

<!-- page 149 -->

In monolithic storeys no shear deformation takes place at the vertical joint lines. For the analytical representation full panel continuity is therefore required, obtained by the panel arrangement shown in Fig. 5.3(e). The latter is assembled from the panel elements of Fig. 5.3(c). A comparison of the panel arrangement of Fig. 5.3(e) with that of Fig. 5.3(d), however, indicates negligible differences in computed response when $k_v$ = $10^7$ kips/ft (14.6 x $10^7$ kN/m). Hence, the rigidly connected panel arrangement of Fig. 5.3(d) is used to approximate monolithic behaviour, since it allows forces transmitted through rigid storeys to be expressed in terms of connector forces.

Results which demonstrate the influence of monolithic storeys on fundamental period T, as well as seismic response parameters V, M and D, are presented in Figs. 5.15 through 5.17. Corresponding curves for the uniform structure without monolithic storeys were discussed separately in Section 4.1 (Figs. 5.6 through 5.8). Using the example of a structure with shear stiffness $k_v$ = $10^3$ kips/ft (14.6 x $10^3$ kN/m) allows the following quantitative evaluation of the effect of introducing the monolithic storeys:

(1) Stiffness gain of the total structure is measured directly by decrease in fundamental period. Figure 5.15 shows that reduction of T, compared to the

<!-- page 150 -->

uniform structure, are (a) 20 per cent when a monolithic top storey is introduced, and (b) 45 per cent when monolithic top and mid-height storeys are introduced.

(2) Higher force attraction, however, is reflected in Figure 5.16 by increases in base shear V in the order of (a) 15 per cent, and (b) 35 per cent, and by corresponding increases in overturning moment M, of (a) 30 per cent, and (b) 55 per cent, when rigid top and rigid top and mid-height storeys are introduced respectively.

(3) Corresponding decreases for top deflection D, shown in Fig. 5.17, are (a) 30 per cent, and (b) 80 per cent.

The influence of monolithic storeys on envelopes of maximum lateral displacements are shown in Fig. 5.18(a) for shear stiffness $k_v$ = $10^4$ kips/ft (14.6 x $10^4$ kN/m) and in Fig. 5.18(b) for shear stiffness $k_v$ = $10^3$ kips/ft (14.6 x $10^3$ kN/m). Differences from the uniform structure become pronounced only for structures with soft shear connectors (i.e., $k_v \leq$ $10^3$ kips/ft (14.6 x $10^3$ kN/m)). Normalized distribution curves of maximum horizontal storey shears, on the other hand, were found to differ little from those of a uniform structure.

<!-- page 151 -->

##### 5.4.2.3 Connector Forces in Structures With Monolithic Storeys

Figure 5.19 shows the effect of rigid storeys on connector shear force distribution, when connector stiffness in the non-rigid zones is varied from $k_v$ = $10^7$ to $10^2$ kips/ft (14.6 x $10^7$ to 14.6 x $10^2$ kN/m).

If a monolithic storey exists only at top, Fig.5.19(a) shows that forces in the lower half of the structure differ little from those for the corresponding uniform structure. However, as expected, a large peak shear force develops in the rigid storey(for the cases presented 10 $\leq$ m $\leq$ $10^5$). A "peak force ratio" may conveniently be introduced to define the ratio between peak force in the rigid storey and the maximum connector shear force in the non-rigid zone. For example, the curves of Fig. 5.19(a) yield peak force ratios of 1.7 and 13.5 for connector shear stiffness $k_v$ = $10^4$ and $10^3$ kips/ft (14.6 x $10^4$ and 14.6 x $10^3$ kN/m), respectively. Ratios increase significantly as $k_v$ decreases.

The structures with monolithic top and mid-height storeys, presented in Fig. 5.19(b), show the predominant influence of a rigid storey at mid-height on the shear force distribution. High peak force ratios of 4.8 and 41.0, for $k_v$ = $10^4$ and $10^3$ kips/ft (14.6 x $10^4$ and 14.6 x $10^3$ kN/m) respectively, lead to the conclusion that a structure with soft connectors relies almost entirely on the strength of a

<!-- page 152 -->

few monolithic storeys. This is also apparent from the large stiffness increase due to introduction of rigid storeys observed in Figs. 5.15 through 5.17. Importance of axial connector forces, not presented here, remains similar to that for structures with uniform shear stiffness distribution, (see Section 5.4.1).

From the preceding observations, it can be concluded that the introduction of rigid or monolithic storeys increases significantly the stiffness of the structure as a whole. This leads to increased seismic base shear and base overturning moment, and to a corresponding decrease in top deflection (Figs. 5.15 through 5.17). A particular characteristic is the appearance of high peak shear forces, at locations of rigid storeys, of increasing intensity for decreasing connector shear stiffness (Fig. 5.19).

##### 5.4.2.4 Transition in Stiffness

In Figure 5.14 it was demonstrated that irregular peak forces disappear as the rate of change in stiffness $k_v$ decreases. Thus to avoid the large force concentrations of Fig. 5.19 stiffness transitions extending over several storeys are introduced.

For the study which follows connector shear stiffness $k_v$ in the non-rigid zones is assumed as $10^4$ kips/ft (14.6 x $10^4$ kN/m). The transition therefore, must accommo-

<!-- page 153 -->

date a change in stiffness from $10^4$ kips/ft to fully rigid conditions (i.e., $k_v$ = $10^7$ kips/ft (14.6 x $10^7$ kN/m)). For the present panel wall, transitions are considered for two cases: a structure with rigid top storey and one with rigid mid-height storey.

The procedure for selecting an appropriate transition is purely trial and error. The stiffness transitions indicated in Tables 5.4 and 5.5 are expressed in terms of exponent n and stiffness multiple m. A transition extends over either three or four storeys and is "linear" or "smooth". Linear implies a storey-to-storey change in n (as in Fig. 5.14); smooth denotes a more gradual change in connector stiffness $k_v$ as expressed by both n as well as m.

The case of a structure with monolithic top storey is demonstrated in Fig. 5.20. The diagrams show that a linear transition is significantly less effective in reducing force concentration compared to one that is smooth. The latter is seen to lead to decrease of peak force and a more uniform distribution. For a smooth transition over four storeys, peak force decreases by approximately 33 per cent (Fig. 5.20(b)). These curves demonstrate also that a stiffness transition tends to draw peak forces in the direction where maximum shear force would occur in a structure with uniform shear stiffness distribution (see Fig. 5.11(a)).

<!-- page 154 -->

A structure with monolithic storey at mid-height and smooth stiffness transitions above and below is presented in Fig. 5.21. Peak force is decreased by approximately 30 per cent; however, no major difference is noticed between the transitions over three or four storeys.

The above two examples demonstrate the possibility of avoiding, or at least controlling, peak forces due to the presence of rigid storeys by introducing stiffness transitions. To bridge effectively large stiffness differences the transition should be of the smooth type, beginning slowly (m = 1.5 to m = 2) after which a high stiffness can be approached rapidly as apparent from Figs. 5.20 and 5.21 together with Table 5.5.

#### 5.4.3 Effect of Missing Panels

Structural discontinuities produced by soft zones where local concentration of flexibility occurs may be introduced into the panelized system by missing panels. Local panel failure during an earthquake could be the cause or, alternatively, architectural requirements at the design stage may dictate such openings. Consequently, the magnitude as well as the nature of force concentrations associated with missing panels requires study.

Considering the structural model of Fig. 5.1, situations are studied where panels are missing in (1) interior

<!-- page 155 -->

wall 2, and (2) exterior wall 3 between floor levels 2-3, 6-7 and 10-11. Figures 5.22 and 5.23 show the resulting structures. For this study nearly rigid shear connectors were chosen using $k_v$ = $10^5$ kips/ft (14.6 x $10^5$ kN/m). It is assumed that connectors at locations where panels are missing maintain full shear and axial stiffness, i.e., $k_v$ = $10^5$ kips/ft (14.6 x $10^5$ kN/m) and $k_a$ = $10^7$ kips/ft (14.6 x $10^7$ kN/m). If half stiffnesses are used for these connectors, (i.e., if stiffness multiple m = 2 exists), the resulting effect on force distribution is not significant.

The influence of missing panels on fundamental period and on top deflection is summarized in Table 5.6. The data indicate that missing interior panels have little effect on overall structural response, whereas missing exterior panels result in significant softening. For example fundamental period and top deflection both increase by approximately 50 per cent when a panel is removed in wall 3 at level 2-3.

Horizontal storey shears for missing exterior panels, normalized to monolithic base shear $V_M$,are shown in Fig. 5.24. Except for decreased magnitude, distribution along the height is not particularly sensitive to the introduction of a wall opening. Envelopes of maximum lateral displacements are shown in Fig. 5.25(a) for missing interior panels and in Fig.5.25(b) for missing exterior panels. Only the latter indicates significant differences compared to the uniform structure.

<!-- page 156 -->

##### 5.4.3.1 Connector Forces

Figures 5.26 through 5.28 show connector force distributions when panels are missing in the interior bay (Wall 2). It is observed that the discontinuity effect is confined mainly to the vicinity of the opening, with only small increases in shear forces $F_v$ (a maximum of 15 per cent when a panel is removed at level 2-3, Fig. 5.26(a)).

However, a large increase in axial force $F_a$ in the connectors immediately adjacent to the missing panel is to be expected since a concentration of normal stress trajectories takes place next to the opening. Figures 5.26(b), 5.27(b) and 5.28(b) demonstrate this increase which can amount to as much as 20 times the corresponding values for the uniform structure. This maximum occurs when a panel is removed at level 2-3 (Fig. 5.26(b)). The magnitude of peak axial force decreases for panels missing at higher levels (Figs. 5.27(b) and 5.28(b)). The curves for axial-to-shear force ratios indicate similar localized effects, as shown by Figs. 5.26(c), 5.27(c) and 5.28(c).

A large increase in axial force $F_a$ in the connectors immediately adjacent to the missing panel is the most important result, as seen in Figs. 5.26(b), 5.27(b) and 5.28(b). Axial forces increase to as much as 20 times the correspond-

<!-- page 157 -->

ing values for the uniform structure. This maximum occurs when a panel is removed at level 2-3 (Fig. 5.26(b)). The magnitude of peak axial force decreases for panels missing at higher levels (Figs. 5.27(b) and 5.28(b)). The curves for axial-to-shear force ratios indicate similar localized effects, as shown by Figs. 5.26(c), 5.27(c) and 5.28(c).

Thus, it may be concluded that the redistribution of internal forces, accomplished by large increases of axial connector forces, allows a structure with missing interior panels to maintain the overall response characteristics of the full structure without openings (see Table 5.6, Wall 2).

Figures 5.29 through 5.31 present connector force distributions for panels missing in the exterior bay (Wall 3). Force concentrations are not as localized as for missing centre panels. Also, peak forces tend to assume much larger values. Shear force $F_v$ increases by as much as 50 to 150 per cent compared to the uniform structure, depending on the floor level where panels are missing (Figs. 5.29(a) through 5.31(a)). Axial forces $F_a$ experience extremely large increases, not only immediately adjacent to the missing panel but also well beyond. Peak axial forces reach values up to 40 times those for the corresponding uniform structure (Figs. 5.29(b) through 5.31(b)).

<!-- page 158 -->

##### 5.4.3.2 Final Remarks

Shear, rather than axial, forces usually govern the design for connectors in vertical joints of panelized structures. Introduction of perforations due to missing panels, however, results in high axial forces. The diagrams in Figs.5.26(c) through 5.31(c) demonstrate that the ratios between axial and shear force can assume values approaching 2 for certain cases. Connector design must therefore incorporate both shear and axial forces.

The preceding observations indicate that a panel missing in an outer bay results in a major reduction in panel wall overall rigidity, while the corresponding effect from an interior bay is small. It is realized that the softening of one panel shear wall leads, in a complete structure, to a force redistribution to other lateral resisting walls. A three-dimensional analysis is to be carried out in this case.

#### 5.4.4 Asymmetric Floor Mass Distribution

For a panel structure, it is generally assumed that elementary cantilevers possess identical dynamic properties. This assumption is not valid when, for example, non-uniform floor mass distribution exists. To study the effect of the latter, a situation is assumed where 50 per cent of the total

<!-- page 159 -->

floor mass is assigned to Wall 3, while Walls 1 and 2 carry 25 per cent each. Three cases of uniform connector shear stiffness are considered: $k_v$ = $10^7$ (14.6 x $10^7$), $10^4$(14.6 x $10^4$) and $10^2$(14.6 x $10^2$) kips/ft (kN/m).

For all three of the above cases, no appreciable difference is evident for nearly all response values including connector shear forces, compared to the structure with uniform floor mass distribution. Changes reflecting non-uniformly distributed mass occur only in connector axial forces, as apparent from Fig. 5.32 where axial-to-shear force ratios are shown for $k_v$ = $10^7$(14.6 x $10^7$) and $10^4$ kips/ft(14.6 x $10^4$ kN/m). These ratios indicate a noticeable increase in connector axial force of Joint 2 (Fig.5.1), adjacent to the higher intensity of floor mass. Axial forces in Joint 1, on the other hand, differ little from those for uniform floor mass distribution.

Thus, changes in axial forces, though generally small in magnitude, allow the panel structure to maintain its response characteristics completely when non-uniform floor mass distribution exists.

The discussions of this Section, as well as those of Section 5.4.3, lead to the conclusion that discontinuities in the horizontal direction within the structure, such as

<!-- page 160 -->

non-uniform floor mass distribution or a missing panel, result in a redistribution of internal forces, apparent mainly through axial force increase. Thus, the structure as a whole preserves its dynamic properties and response characteristics close to, or in some cases completely identical with, those of the uniform structure (except for panels missing in Wall 3).

#### 5.4.5 Connector Axial Stiffness

In the design of vertical joints and connectors for precast panel shear walls one generally assumes that in the axial direction sufficient strength and adequate stiffness exist. In results previously discussed in this study axial connections, even when fully rigid, do not attract axial forces of significant magnitude (Fig.5.11(b)), except under special conditions, such as with missing panels, for example. The question then arises: what is the required order of magnitude for axial stiffness sufficient to maintain the same structural response as for axially rigid connectors?

Figure 5.33 shows the influence of connector axial stiffness on fundamental period, when shear stiffness is kept constant at $k_v$ = $10^7$ and $10^4$ kips/ft(14.6 x $10^7$ and 14.6 x $10^4$ kN/m). A transition to independent cantilevers, similar to shear stiffness variation of Fig. 5.6(a), is observed. However, in the present case of varying axial stiffness structural softening begins at much lower stiffness,

<!-- page 161 -->

i.e.,

$$k_a \approx 10^2 \text{ kips/ft } (14.6 \text{ x } 10^2 \text{ kN/m})$$

Also, significant changes in modal configurations take place (not presented here), as is apparent from the reordering of modal participation factors as axial stiffness decreases below $10^2$ kips/ft(14.6 x $10^2$ kN/m). This is attributable to shear coupling which continues to exist even when $k_a$ approaches zero.

Distribution of connector shear and axial forces are shown in Fig. 5.34, where shear stiffness is kept constant at $k_v$ = $10^4$ kips/ft (14.6 x $10^4$ kN/m). The curves of Fig. 5.34(a) demonstrate that no significant change in shear force becomes apparent with variation of axial stiffness $k_a$. Axial forces, however, are more sensitive to change in connector stiffness $k_a$, although remaining small in magnitude. Irregular peaks in axial force distribution, at top and bottom of the structure, tend to disappear and smooth distributions develop, decreasing in magnitude from top to bottom, as axial connectors become very flexible (Fig. 5.34(b)).

It appears, therefore, that changes in structural response of only minimal significance occur when axial stiffness varies from fully rigid to very soft, i.e., from $10^7$ to $10^2$ kips/ft (14.6 x $10^7$ to 14.6 x $10^2$ kN/m). Assuming that adequate axial stiffness is provided (i.e., $k_a$ > $10^2$ kips/ft

<!-- page 162 -->

(14.6 x $10^2$ kN/m)), use, in analysis, of axially rigid connectors is justified.

In spite of the constraints imposed by shear coupling, the structure reaches the same fundamental period as independent cantilevers (Fig. 5.33). This result is due to particular kinematic conditions which exist when connector axial stiffness is nearly absent. Large axial displacements allow corresponding vertical displacements and an uncoupled first bending mode can develop. Corresponding shear forces computed from stiffness values satisfy merely numerical conditions and have no practical implications. For periods higher than the fundamental, however, the change in direction of mode shape curvature prevents large axial displacements; hence, shear coupling is activated. Figure 5.33 shows the corresponding increase in the values of the higher periods.

Axial strength as well as axial stiffness for connections across joints are little discussed in the literature on panel structures. Considering the above discussion, further experimental data, particularly for discrete connectors, are necessary to establish a practical range for axial stiffness.

#### 5.4.6 Comparison With Code Static Loading

For economical design of structures, acceptance of non-linear deformation under severe seismic loading is re-

<!-- page 163 -->

quired. Thus, aseismic codes [67] allow plastic deformation by specifying lateral static loads which result in corresponding computed response only a fraction of that derived in an elastic dynamic analysis. Ductility requirements are consequently established to guarantee structural functioning when plastic deformation takes place. Overall plastic behaviour is often expressed by horizontal storey shear ratios (i.e., dynamic storey shear/design static storey shear) [27,68], representing an estimated average ductility factor, which in this study is referred to as the "force reduction factor".

Panel structures with rigid horizontal joints experience yielding predominantly in the vertical joints, i.e., of vertical shear connectors. However, if flexible shear connectors exist, shear forces and hence the energy absorbed in connectors assume small values, i.e., zero values for the extreme case of independent cantilever action. In such cases panels or the connections across horizontal joints, are expected to participate increasingly in plastic deformation. As shear connector stiffness decreases in magnitude, emphasis on ductility requirements may thus shift from the vertical joints to the panel walls.

In this Section a code equivalent static analysis is compared to a linear dynamic analysis, according to NBCC-1977 specifications, in deriving force reduction factors. The following response parameters are studied:

<!-- page 164 -->

(1) Base shear intensity with variation of connector shear stiffness,

(2) Horizontal storey shear distribution for a rigid panel shear wall ($k_v$ = $10^7$ kips/ft (14.6 x $10^7$ kN/m)) and for independently acting cantilevers ($k_v$ = 0),

(3) Maximum connector shear force for varying connector shear stiffness, and

(4) Distribution of connector shear force along the height of the structure.

Base shear V, from dynamic analysis, is shown in Fig. 5.35(a) as a function of shear stiffness $k_v$. The dynamic base shear is based on the NBCC-1977 spectrum from Fig. 5.5, assuming a ground acceleration of 0.08g which results in 0.24 g peak spectral acceleration when 5 per cent damping exists. Computed values for total base shear are 268 kips and 133 kips for the monolithic shear wall and for independent cantilever action, respectively; intermediate values represent the characteristic transition (see Fig. 5.7(a)).

Code [67] static base shear, also shown in Fig. 5.35(a), is obtained from the expression

$$V = ASKW$$

where

<!-- page 165 -->

A represents ground acceleration

S is a seismic response factor

K denotes the structural system, and

W is the total weight of the structure.

Importance and foundation factors, also specified in the code, have here been taken as equal to unity. Assumed values are: A = 0.08g and W = 2030 kips. Value K is taken as 1.0 since continuity does not exist in vertical joints and also to account for a more ductile system (for precast concrete construction with spliced reinforcement the code recommends K=1.3). Seismic response factor, specified as S = 0.5/$\sqrt[3]{T}$ with fundamental period T = 0.05 H/$\sqrt{D}$ (H = building height, D = building width), has values 0.50 and 0.41 for the monolithic wall and independent cantilevers, respectively. Corresponding base shears are V = 81.0 kips and V = 65.0 kips. The transition between these two values is not available from the code and interpolation following the dynamic analysis curve is employed, which leads to the static curve presented in Fig. 5.35(a).

To express possible plastic action, force reduction factor $\mu_v$ may be introduced as the ratio of dynamic to static horizontal storey shear. From the two curves for base shear of Fig. 5.35(a), this factor assumes values ranging from 2.0 to 3.3, as depicted by the curve of Fig. 5.35(b).

Distributions of horizontal storey shears corresponding to $k_v$ = $10^7$ kips/ft(14.6 x $10^7$ kN/m),(i.e., monolithic shear wall) and to $k_v$ = 0 (i.e., independent cantilever

<!-- page 166 -->

action) are compared in Fig. 5.36, both for dynamic analysis, and for static loading. The code static loading is triangular, with a top force $F_t$ = 0.004(H/$D_s$)$^2$, ($D_s$ = dimension of the lateral force-resisting system in a direction parallel to the applied forces). For the present case $F_t$ is 4.4 per cent of the base shear. The static and dynamic storey shear distributions result in force reduction factor $\mu_v$ varying along the building height. Values ranging from 1.3 to 3.3 are listed in Table 5.7.

Maximum connector shear force, max $F_v$ is plotted in Fig. 5.37(a) as a function of shear stiffness $k_v$. Static connector shear forces are computed from a static analysis (i.e., using code triangular loading with top force) for magnitudes of base shear given by the static curve of Fig. 5.35(a). The curve for the force reduction factor for maximum connector shear force, defined as

$$\mu_c = \max F_v(\text{Dynamic})/\max F_v(\text{Static})$$

is shown in Fig.5.37(b). For small values of stiffness $k_v$,$\mu_c$ has little meaning since shear forces approach zero (shown as dashed line). The corresponding curve for base shear, also shown in Fig. 37(b), indicates that a redistribution of ductility demand from connectors to walls is expected to take place as shear connectors become increasingly more flexible.

<!-- page 167 -->

Distributions of connector shear force over the height of the structure are compared in Fig. 5.38 for dynamic analysis and code static loading, with static base shears normalized to corresponding dynamic base shears. Close agreement exists for all cases of connector shear stiffness. Agreement, similar to that indicated in Fig. 5.38, was also observed for non-uniform shear stiffness distributions (not presented).

From the preceding comparison of dynamic and static seismic analyses for the 12-storey panel structure, it may be concluded that force reduction factors (i.e., ductility requirements) fall into the range from 1.3 to 3.3, depending on floor level and on connector stiffness $k_v$, (Fig. 5.35 and Table 5.7). Plastic deformation is expected to take place mainly in the vertical joints,but it may be transferred to the panel walls themselves when connector shear stiffness is small.

#### 5.4.7 Extension to Non Linear Analysis

The preceding linear dynamic analysis of a panel structure which includes structural discontinuities such as non uniform stiffness distribution and missing panels, is directly applicable only for elastic response. If non linear behaviour is introduced, where local plastification leads to force redistributions, the preceding results can be employed to identify zones of increased ductility and

<!-- page 168 -->

strength demands, as well as zones where progressive yielding is to be expected. Thus, initial assumptions for a non linear analysis can be deduced.

To initiate a non linear analysis of large panel structures a thorough study of the actual physical behaviour is necessary. A short summary thereof follows mainly References [71,72]. Generally one assumes that the non linearities are restricted to the planes of weakness represented by vertical and horizontal joints [73]. As for vertical joints, knowledge of realistic stress displacement relationships for shear and axial action as well as their coupling effect can be sufficient. However, stiffness degradation due to repeated loading may also need to be considered.

In horizontal joints two types of movements predominate: (1) rocking or tilting, and (2) slippage in the joint. The first movement is created by alternating normal tensile forces causing separation or opening at the edges of the horizontal joints. The second movement is caused by horizontal shear forces which overcome the gravitational friction. The coupling of rocking and slippage results in a concentration of shear as well as compressive forces. Of the two actions, slippage gains major importance with respect to energy dissipation.

<!-- page 169 -->

Finite element procedures to model these rather complex joint characteristics are also suggested in References [71,72]. Four different element types are described: (1) spring connector element for vertical joints, (2) four-node horizontal connection element, and (3), (4) horizontal gap and stop elements. The latter two are to model opening of joints and limited slip due to dowel action, respectively. Since the panels themselves remain elastic they may be represented by substructures; thus, the super finite element technique of the present study may be implemented effectively.

For the solution of the incremental, non linear dynamic equilibrium equation,

$$[M]\,\Delta\ddot{x} + [C_t]\,\Delta\dot{x} + [K_t]\,\Delta x = \Delta P \tag{5.18}$$

a step by step integration has to be applied. The incremental values $\Delta\ddot{x},\Delta\dot{x},\Delta x$ and $\Delta P$ represent acceleration, velocity, displcaement and applied force, respectively; $[C_t]$ and $[K_t]$ are tangent damping and stiffness matrices; $[M]$ is the mass matrix. Many procedures have been applied for solution of the equilibrium equation [74,75] which are either explicit [76] or implicit schemes [69]. The two schemes differ in using the equilibrium conditions at the beginning, or at the end of the time step, respectively. The time step to be chosen depends largely on the highest significant frequency. For large panel structures an explicit scheme can be used

<!-- page 170 -->

effectively [71]; particularly, since repetitive element groups are present and provided mass as well as damping matrices can be applied in diagonal form [28].

### 5.5 SUMMARY OF RESULTS

A 12-storey 3-bay precast panel structure has been analyzed for lateral seismic loading using response spectrum analysis and the finite element method. Rigid horizontal joints were assumed; at vertical joints flexible connectors are located at floor levels. Assumptions made in the application of the substructuring technique for panel modelling were summarized in Section 5.3.3. Connector model and range of possible connector stiffness were discussed in Section 5.3.2. The results were primarily expressed in terms of

(1) Overall structural response, and

(2) Distribution and magnitude of connector forces in vertical joints.

The conclusions from the parametric study in Section 5.4 are summarized below. Although the conclusions are directly applicable only to the 12-storey structure considered, it is believed, that additional studies would indicate a wider application of the results.

<!-- page 171 -->

(A) The effect on structural response of the magnitude of connector shear stiffness $k_v$, uniformly distributed along the height of the structure, is summarized as follows:

(1) Values for dynamic properties and maximum response - for natural period T, modal participation factors $\gamma$, base shear V, base overturning moment M and lateral top defection D - pass through a transition as vertical connector shear stiffness is varied from rigid ($k_v$ = $10^7$ kips/ft (14.6 x $10^7$ kN/m)) to fully flexible ($k_v$ = 0). Values correspond to those of a monolithic wall and of individual cantilevers for rigid and for fully flexible shear connectors, respectively (Figs.5.6 through 5.8).

(2) The normalized distribution of maximum response - horizontal storey shear and maximum lateral deflections - along the height of the structure are not significantly affected by change in shear stiffness $k_v$ (Figs.5.9(b) and 5.10(b)).

(3) Shear forces in vertical connectors change significantly, in magnitude as well as in distribution along the height, as shear stiffness $k_v$

<!-- page 172 -->

is varied (Fig. 5.11(a)). Axial forces, however, are of considerably less importance, since they remain small in magnitude (Fig. 5.11(b)).

(4) Horizontal joints, assumed as fully continuous in this study, are subjected to net tensile forces in the first three to four storeys in areas of Zone III seismicity (Table 5.3.)

(B) For structures with monolithic storeys the following observations were noted:

(1) Overall structural stiffness increases significantly when rigid storeys are introduced. These changes are apparent from (a) decreases in fundamental period T, and (b) decreases in top deflection D; however, larger forces are attracted, reflected by (c) increases in base shear V and base overturning moment M (Figs. 5.15 through 5.17).

(2) Shear force distribution in vertical joints is sensitive to the rate of change in connector shear stiffness $k_v$ along the height of the structure (Fig. 5.14). Introduction of monolithic storeys results in large shear force concentra-

<!-- page 173 -->

tions at the monolithic level, with magnitude depending on connector shear stiffness $k_v$ in the non-rigid zone (Fig. 5.19).

(3) Stiffness transitions, introduced to control connector peak shear forces, need to be of a "smooth" type (Table 5.4) in order to be effective (Figs.5.20 and 5.21).

(C) Panels missing at different storey levels in Walls 2 and 3 (Figs. 5.22 and 5.23) affect structural response as follows:

(1) Removal of an interior panel (in Wall 2) does not alter structural overall behaviour significantly (Table 5.6 and Fig. 5.25(a)); the accompanying local redistribution of internal forces is characterized by large increases of connector axial forces (Figs. 5.26 (b) through 5.28 (b)).

(2) For missing exterior panels (in Wall 3) extensive change in structural response is encountered (Table 5.5 and Fig. 5.25(b)). Large increases in maximum values and significant redistributions take place for shear and axial forces in vertical connectors (Figs. 5.26 through 5.31).

<!-- page 174 -->

(D) Asymmetric floor mass distribution, simulating non-identical dynamic properties of the elementary cantilevers results only in a redistribution in connector axial forces (Fig. 5.32); other response parameters remain unchanged.

(E) Variation of connector axial stiffness shows that the magnitude of this parameter is of little importance to structural response, unless relatively small values are involved, i.e., $k_a$ < $10^2$ kips/ft (14.6 x $10^2$ kN/m), (Figs.5.33 and 5.34).

(F) A comparison of elastic dynamic analysis with response to code static loading, using NBCC-1977 results in the following observations:

(1) Force reduction factor $\mu_v$, derived from a comparison of static and dynamic storey shears, ranges from 1.3 to 3.3, decreasing with height along the structure and with connector shear stiffness $k_v$ (Table 5.7 and Fig. 5.35(b), respectively).

(2) Force reduction factor $\mu_c$, derived from static and dynamic connector shear forces, ranges from 3.3 to approximately 1 and indicates a transfer of ductility requirement from vertical joints to walls in the panel structure, as connector shear stiffness $k_v$ decreases to small values (Fig.5.37(b)).

<!-- page 175 -->

(3) The distribution of connector shear forces along the height of the structure obtained from code static loading agrees closely with that from dynamic analysis.

<!-- page 176 -->

TABLE 5.1  COMPARISON OF CONNECTOR SHEAR STIFFNESS DEFINITION

| CONNECTOR STIFFNESS, kips/ft | EQUIVALENT DISTRIBUTED JOINT STIFFNESS,kips/in^3 | CONNECTOR STIFFNESS PANEL STIFFNESS |
|---|---|---|
| 10^7 | 868.0 | 80.0 |
| 10^6 | 86.8 | 8.0 |
| 10^5 | 8.68 | 0.8 |
| 10^4 | 0.868 | 0.08 |

**Note**: 1 kip/ft = 14.6 kN/m

1 kip/in$^3$= 2.72 x $10^5$ kN/m

<!-- page 177 -->

TABLE 5.2  ABSOLUTE RESPONSE VALUES

| VALUES FOR MONOLITHIC WALL Lateral Mode No. | VALUES FOR MONOLITHIC WALL Lateral Natural Periods,T_M(sec) | VALUES FOR MONOLITHIC WALL Lateral Modal Participation Factors γ_M |
|---|---|---|
| 1 (1)* | 0.546 | 6.33 |
| 2 (2) | 0.112 | 3.72 |
| 3 (4) | 0.0497 | 2.11 |
| 4 (6) | 0.0315 | 1.44 |

Base shear: $V_M$ = 798.6 kips

Base overturning moment: $M_M$ = 6.55 x $10^6$ kips-ft

Top deflection: $D_M$ = 0.193 ft

VALUES FOR WALL WITH RIGID CONNECTORS

Maximum connector shear force: $F_R$ = 283.4 kips

VALUES FOR SINGLE WALLS

Relative joint displacement: $\delta_s$ = 0.103 ft at top

$\delta_s$ = 0.077 ft at mid-height

All response values are for 1 g peak acceleration (El Centro spectrum.

\* Numbering in brackets corresponds to the actual modal order.

**Note:** 1 kip = 4.45 kN; 1kip-ft = 1.36 kN m; 1 ft = 0.305 m

<!-- page 178 -->

Table 5.3  FORCES IN HORIZONTAL JOINTS DUE TO VERTICAL DEAD LOAD AND LATERAL SEISMIC LOAD FOR DIFFERENT CONNECTOR SHEAR STIFFNESS, $k_v$ = $10^n$ kips/ft.

|  | Floor Level | Maximum Forces from Seismic Loads, Kips/ft n = 7 CASE 1 | Maximum Forces from Seismic Loads, Kips/ft n = 7 CASE 2 | Maximum Forces from Seismic Loads, Kips/ft n = 4 CASE 1 | Maximum Forces from Seismic Loads, Kips/ft n = 4 CASE 2 | Maximum Forces from Seismic Loads, Kips/ft n = 2 CASE 1 | Maximum Forces from Seismic Loads, Kips/ft n = 2 CASE 2 | Forces from Dead Load kips/ft |
|---|---|---|---|---|---|---|---|---|
| NORMAL FORCES | 11 | 1.8 | 3.5 | 1.1 | 2.1 | 1.8 | 3.5 | 4.7 |
| NORMAL FORCES | 10 | 2.3 | 4.5 | 1.8 | 3.6 | 4.7 | 9.3 | 9.4 |
| NORMAL FORCES | 9 | 4.3 | 8.6 | 3.5 | 7.0 | 8.0 | 16.0 | 14.1 |
| NORMAL FORCES | 8 | 6.8 | 13.5 | 5.6 | 11.2 | 11.0 | 22.0 | 18.8 |
| NORMAL FORCES | 7 | 8.8 | 17.6 | 8.1 | 16.2 | 13.9 | 27.8 | 23.5 |
| NORMAL FORCES | 6 | 12.5 | 25.0 | 10.9 | 21.7 | 16.6 | 33.2 | 28.2 |
| NORMAL FORCES | 5 | 15.7 | 31.4 | 13.9 | 27.8 | 19.3 | 38.5 | 32.9 |
| NORMAL FORCES | 4 | 19.1 | 38.1 | 17.3 | 34.6 | 22.5 | 45.0 | 37.6 |
| NORMAL FORCES | 3 | 22.6 | 45.1 | 21.4 | 42.7 | 25.5 | 51.0 | 42.3 |
| NORMAL FORCES | 2 | 26.3 | 52.6 | 26.3 | 52.6 | 30.2 | 60.3 | 47.0 |
| NORMAL FORCES | 1 | 30.6 | 61.1 | 32.5 | 65.0 | 35.3 | 70.5 | 51.7 |
| NORMAL FORCES | 0 | 40.5 | 81.0 | 42.5 | 85.0 | 41.3 | 82.5 | 56.4 |
| SHEAR FORCES FOR μ = 0.3 | 11 | 1.1 | 2.1 | 1.2 | 2.3 | 0.6 | 1.1 | 1.4 |
| SHEAR FORCES FOR μ = 0.3 | 10 | 1.6 | 3.2 | 1.7 | 3.3 | 0.8 | 1.5 | 2.8 |
| SHEAR FORCES FOR μ = 0.3 | 9 | 2.3 | 4.5 | 2.0 | 3.9 | 1.0 | 1.9 | 4.2 |
| SHEAR FORCES FOR μ = 0.3 | 8 | 2.6 | 5.2 | 2.2 | 4.4 | 1.0 | 1.9 | 5.6 |
| SHEAR FORCES FOR μ = 0.3 | 7 | 3.0 | 6.0 | 2.5 | 5.0 | 1.0 | 1.9 | 7.0 |
| SHEAR FORCES FOR μ = 0.3 | 6 | 3.4 | 6.7 | 2.7 | 5.4 | 1.1 | 2.1 | 8.4 |
| SHEAR FORCES FOR μ = 0.3 | 5 | 3.7 | 7.4 | 2.9 | 5.8 | 1.2 | 2.4 | 9.8 |
| SHEAR FORCES FOR μ = 0.3 | 4 | 3.9 | 7.7 | 3.1 | 6.2 | 1.4 | 2.8 | 11.3 |
| SHEAR FORCES FOR μ = 0.3 | 3 | 4.1 | 8.1 | 3.2 | 6.3 | 1.6 | 3.2 | 12.7 |
| SHEAR FORCES FOR μ = 0.3 | 2 | 4.3 | 8.5 | 3.3 | 6.5 | 1.8 | 3.6 | 14.1 |
| SHEAR FORCES FOR μ = 0.3 | 1 | 4.5 | 9.0 | 3.3 | 6.5 | 2.0 | 3.9 | 15.5 |
| SHEAR FORCES FOR μ = 0.3 | 0 | 5.6 | 11.1 | 3.6 | 7.2 | 2.6 | 5.2 | 16.9 |

NOTE: 1 kip/ft = 14.6 kN/m

<!-- page 179 -->

TABLE 5.4  LINEAR STIFFNESS TRANSITIONS

| Transition Over 3-Storeys Exponent n | Transition Over 3-Storeys Multiples m | Transition Over 4-Storeys Exponent n | Transition Over 4-Storeys Multiples m |
|---|---|---|---|
| 7.00 |  | 7.00 |  |
|  | 5.62 |  | 3.98 |
| 6.25 |  | 6.40 |  |
|  | 5.62 |  | 3.98 |
| 5.50 |  | 5.80 |  |
|  | 5.62 |  | 3.98 |
| 4.75 |  | 5.20 |  |
|  | 5.62 |  | 3.98 |
| 4.00 |  | 4.60 |  |
|  |  |  | 3.98 |
|  |  | 4.00 |  |

<!-- page 180 -->

TABLE 5.5  SMOOTH STIFFNESS TRANSITIONS

| Transition Over 3-Storeys Exponent n | Transition Over 3-Storeys Multiples m | Transition Over 4 Storeys Exponent n | Transition Over 4 Storeys Multiples m |
|---|---|---|---|
| 7.00 |  | 7.00 |  |
|  | 39.8 |  | 25.1 |
| 5.40 |  | 5.60 |  |
|  | 6.31 |  | 6.31 |
| 4.60 |  | 4.80 |  |
|  | 2.51 |  | 2.51 |
| 4.20 |  | 4.40 |  |
|  | 1.58 |  | 1.58 |
| 4.00 |  | 4.20 |  |
|  |  |  | 1.58 |
|  |  | 4.00 |  |

<!-- page 181 -->

TABLE 5.6  RATIOS FOR FUNDAMENTAL PERIOD AND TOP DEFLECTION FOR STRUCTURE WITH PANELS MISSING AT DIFFERENT FLOOR LEVELS

| Floor Level | WALL (2) Period Ratio T/T_5 | WALL (2) Top Deflection Ratio D/D_5 | WALL (3) Period Ratio T/T_5 | WALL (3) Top Deflection Ratio D/D_5 |
|---|---|---|---|---|
| 10-11 | 1.00 | 1.00 | 1.00 | 1.02 |
| 6-7 | 1.01 | 1.02 | 1.11 | 1.17 |
| 2-3 | 1.02 | 1.03 | 1.47 | 1.58 |

$T_5$ = 0.580 sec; Fundamental period for uniform stiffness distribution with $k_v$ = $10^5$ kips/ft.

$D_5$ = 0.213 ft; Top deflection for uniform stiffness distribution with $k_v$ = $10^5$ kips/ft and 1 g peak acceleration (El Centro spectrum).

**Note**: 1 ft = 0.305 m 1 kip/ft = 14.6 kN/m

<!-- page 182 -->

TABLE 5.7  FORCE REDUCTION FACTORS $\mu_v$ ALONG STRUCTURE HEIGHT

| Storey Level | Force Reduction Factor μ_v Monolithic Shear Wall | Force Reduction Factor μ_v Single Shear Walls |
|---|---|---|
| 12 | 2.2 | 1.4 |
| 11 | 2.5 | 1.4 |
| 10 | 2.6 | 1.3 |
| 9 | 2.6 | 1.3 |
| 8 | 2.7 | 1.3 |
| 7 | 2.8 | 1.5 |
| 6 | 2.8 | 1.6 |
| 5 | 2.9 | 1.8 |
| 4 | 3.1 | 1.9 |
| 3 | 3.1 | 2.0 |
| 2 | 3.2 | 2.0 |
| 1 | 3.3 | 2.0 |

<!-- page 183 -->

![FIG. 5.1 — Elevation of panel structure](../figures/fig-5-1.png)

FIG. 5.1  ELEVATION OF PANEL STRUCTURE

<!-- page 184 -->

![FIG. 5.2 — Connector element: (a) idealization, and (b) degrees of freedom](../figures/fig-5-2.png)

FIG. 5.2  CONNECTOR ELEMENT: (a) IDEALIZATION, AND (b) DEGREES OF FREEDOM

<!-- page 185 -->

![FIG. 5.3 — Panel elements and storey arrangements ((a) TYPE(101); (b) TYPE(120); (c) TYPE(101,100/2))](../figures/fig-5-3.png)

FIG. 5.3  PANEL ELEMENTS AND STOREY ARRANGEMENTS ((a) TYPE(101); (b) TYPE(120); (c) TYPE(101,100/2))

<!-- page 186 -->

![FIG. 5.4 — Definition of panel stiffness](../figures/fig-5-4.png)

FIG. 5.4  DEFINITION OF PANEL STIFFNESS

<!-- page 187 -->

![FIG. 5.5 — Acceleration response spectra for 5 per cent damping](../figures/fig-5-5.png)

FIG. 5.5  ACCELERATION RESPONSE SPECTRA FOR 5 PER CENT DAMPING

<!-- page 188 -->

![FIG. 5.6 — Normalized natural periods and modal participation factors as functions of connector shear stiffness (1 kip/ft = 14.6 kN/m)](../figures/fig-5-6.png)

FIG. 5.6  NORMALIZED NATURAL PERIODS AND MODAL PARTICIPATION FACTORS AS FUNCTIONS OF CONNECTOR SHEAR STIFFNESS (1 kip/ft = 14.6 kN/m)

<!-- page 189 -->

![FIG. 5.7 — Normalized base shear and overturning moment as functions of connector shear stiffness (1 kip/ft = 14.6 kN/m)](../figures/fig-5-7.png)

FIG. 5.7  NORMALIZED BASE SHEAR AND OVERTURNING MOMENT AS FUNCTIONS OF CONNECTOR SHEAR STIFFNESS (1 kip/ft = 14.6 kN/m)

<!-- page 190 -->

![FIG. 5.8 — Normalized top and connector vertical displacements as functions of connector shear stiffness (1 kip/ft = 14.6 kN/m)](../figures/fig-5-8.png)

FIG. 5.8  NORMALIZED TOP AND CONNECTOR VERTICAL DISPLACEMENTS AS FUNCTIONS OF CONNECTOR SHEAR STIFFNESS (1 kip/ft = 14.6 kN/m)

<!-- page 191 -->

![FIG. 5.9 — Distribution of horizontal storey shears for different connector stiffness k_v normalized to; (a) base shear of monolithic wall, and (b) actual base shear (1 kip/ft = 14.6 kN/m)](../figures/fig-5-9.png)

FIG. 5.9  DISTRIBUTION OF HORIZONTAL STOREY SHEARS FOR DIFFERENT CONNECTOR STIFFNESS $k_v$ NORMALIZED TO; (a) BASE SHEAR OF MONOLITHIC WALL, AND (b) ACTUAL BASE SHEAR (1 kip/ft = 14.6 kN/m)

<!-- page 192 -->

![FIG. 5.10 — Envelopes of lateral displacements for different connector stiffnesses k_v normalized to; (a) top displacement of monolithic wall, and (b) actual top displacement (1 kip/ft = 14.6 kN/m)](../figures/fig-5-10.png)

FIG. 5.10  ENVELOPES OF LATERAL DISPLACEMENTS FOR DIFFERENT CONNECTOR STIFFNESSES $k_v$ NORMALIZED TO; (a) TOP DISPLACEMENT OF MONOLITHIC WALL, AND (b) ACTUAL TOP DISPLACEMENT (1 kip/ft = 14.6 kN/m)

<!-- page 193 -->

![FIG. 5.11 — Normalized connector shear forces and axial-to-shear force ratios for different stiffness k_v (1 kip/ft = 14.6 kN/m)](../figures/fig-5-11.png)

FIG. 5.11  NORMALIZED CONNECTOR SHEAR FORCES AND AXIAL-TO-SHEAR FORCE RATIOS FOR DIFFERENT STIFFNESS $k_v$ (1 kip/ft = 14.6 kN/m)

<!-- page 194 -->

![FIG. 5.12 — Normal forces in horizontal joints for 1 g-peak acceleration (El Centro spectrum) and different connector shear stiffness k_v (1 kip/ft = 14.6 kN/m)](../figures/fig-5-12.png)

FIG. 5.12  NORMAL FORCES IN HORIZONTAL JOINTS FOR 1 g-PEAK ACCELERATION (El Centro Spectrum) AND DIFFERENT CONNECTOR SHEAR STIFFNESS $k_v$(1 kip/ft = 14.6 kN/m)

<!-- page 195 -->

![FIG. 5.13 — Structures with monolithic storeys: (a) monolithic top storey (b) monolithic top and mid-height storey, and (c) monolithic mid-height storey](../figures/fig-5-13.png)

FIG. 5.13  STRUCTURES WITH MONOLITHIC STOREYS: (a) MONOLITHIC TOP STOREY (b) MONOLITHIC TOP AND MID-HEIGHT STOREY, AND (c) MONOLITHIC MID-HEIGHT STOREY

<!-- page 196 -->

![FIG. 5.14 — Effect of distribution of connector stiffness k_v on normalized connector shear forces (1 kip/ft = 14.6 kN/m)](../figures/fig-5-14.png)

FIG. 5.14  EFFECT OF DISTRIBUTION OF CONNECTOR STIFFNESS $k_v$ ON NORMALIZED CONNECTOR SHEAR FORCES (1 kip/ft = 14.6 kN/m)

<!-- page 197 -->

![FIG. 5.15 — Effect of monolithic storeys at top and mid-height on normalized fundamental period (1 kip/ft = 14.6 kN/m)](../figures/fig-5-15.png)

FIG. 5.15  EFFECT OF MONOLITHIC STOREYS AT TOP AND MID-HEIGHT ON NORMALIZED FUNDAMENTAL PERIOD (1 kip/ft = 14.6 kN/m)

<!-- page 198 -->

![FIG. 5.16 — Effect of monolithic storeys at top and mid-height on normalized base shear and overturning moment (1 kip/ft = 14.6 kN/m)](../figures/fig-5-16.png)

FIG. 5.16  EFFECT OF MONOLITHIC STOREYS AT TOP AND MID-HEIGHT ON NORMALIZED BASE SHEAR AND OVERTURNING MOMENT (1 kip/ft = 14.6 kN/m)

<!-- page 199 -->

![FIG. 5.17 — Effect of monolithic storeys at top and at top and mid-height on normalized top deflection (1 kip/ft = 14.6 kN/m)](../figures/fig-5-17.png)

FIG. 5.17  EFFECT OF MONOLITHIC STOREYS AT TOP AND AT TOP AND MID-HEIGHT ON NORMALIZED TOP DEFLECTION (1 kip/ft = 14.6 kN/m)

<!-- page 200 -->

![FIG. 5.18 — Effect of monolithic storeys at top and at top and mid-height on deflection envelopes (1 kip/ft = 14.6 kN/m)](../figures/fig-5-18.png)

FIG. 5.18  EFFECT OF MONOLITHIC STOREYS AT TOP AND AT TOP AND MID-HEIGHT ON DEFLECTION ENVELOPES (1 kip/ft = 14.6 kN/m)

<!-- page 201 -->

![FIG. 5.19 — Normalized connector shear forces in structures with monolithic storeys for different connector stiffness k_v (1 kip/ft = 14.6 kN/m)](../figures/fig-5-19.png)

FIG. 5.19  NORMALIZED CONNECTOR SHEAR FORCES IN STRUCTURES WITH MONOLITHIC STOREYS FOR DIFFERENT CONNECTOR STIFFNESS $k_v$ (1 kip/ft = 14.6 kN/m)

<!-- page 202 -->

![FIG. 5.20 — Comparison of linear and smooth stiffness transitions for normalized connector shear forces in structures with monolithic top storey; (a) transition over 3 storeys, and (b) transition over 4 storeys (k_v = 10⁴ kips/ft (14.6 x 10⁴ kN/m))](../figures/fig-5-20.png)

FIG. 5.20  COMPARISON OF LINEAR AND SMOOTH STIFFNESS TRANSITIONS FOR NORMALIZED CONNECTOR SHEAR FORCES IN STRUCTURES WITH MONOLITHIC TOP STOREY; (a) TRANSITION OVER 3 STOREYS, AND (b) TRANSITION OVER 4 STOREYS ($k_v$ = $10^4$ kips/ft (14.6 x $10^4$ kN/m))

<!-- page 203 -->

![FIG. 5.21 — Effect of length of smooth stiffness transition on normalized connector shear forces in structure with monolithic mid-height storey (k_v = 10⁴ kips/ft (14.6 x 10⁴ kN/m))](../figures/fig-5-21.png)

FIG. 5.21  EFFECT OF LENGTH OF SMOOTH STIFFNESS TRANSITION ON NORMALIZED CONNECTOR SHEAR FORCES IN STRUCTURE WITH MONOLITHIC MID-HEIGHT STOREY ($k_v$ = $10^4$ kips/ft (14.6 x $10^4$ kN/m))

<!-- page 204 -->

![FIG. 5.22 — Structures with a panel missing at different levels in wall 2](../figures/fig-5-22.png)

FIG. 5.22  STRUCTURES WITH A PANEL MISSING AT DIFFERENT LEVELS IN WALL 2

<!-- page 205 -->

![FIG. 5.23 — Structures with a panel missing at different levels in wall 3](../figures/fig-5-23.png)

FIG. 5.23  STRUCTURES WITH A PANEL MISSING AT DIFFERENT LEVELS IN WALL 3

<!-- page 206 -->

![FIG. 5.24 — Effect of the level of panels missing in wall 3 on normalized horizontal storey shears (k_v = 10⁵ kips/ft (14.6 x 10⁵ kN/m))](../figures/fig-5-24.png)

FIG. 5.24  EFFECT OF THE LEVEL OF PANELS MISSING IN WALL 3 ON NORMALIZED HORIZONTAL STOREY SHEARS ($k_v$ = $10^5$ kips/ft (14.6 x $10^5$ kN/m))

<!-- page 207 -->

![FIG. 5.25 — Effect of the level of missing panels on normalized lateral displacements (k_v = 10⁵ kips/ft(14.6 x 10⁵ kN/m))](../figures/fig-5-25.png)

FIG. 5.25  EFFECT OF THE LEVEL OF MISSING PANELS ON NORMALIZED LATERAL DISPLACEMENTS ($k_v$ = $10^5$ kips/ft(14.6 x $10^5$ kN/m))

<!-- page 208 -->

![FIG. 5.26 — Effect of a panel missing at level 2-3 in wall 2 on normalized connector forces (k_v = 10⁵ kips/ft(14.6 x 10⁵ kN/m))](../figures/fig-5-26.png)

FIG. 5.26  EFFECT OF A PANEL MISSING AT LEVEL 2-3 IN WALL 2 ON NORMALIZED CONNECTOR FORCES ($k_v$ = $10^5$ kips/ft(14.6 x $10^5$ kN/m))

<!-- page 209 -->

![FIG. 5.27 — Effect of a panel missing at level 6-7 in wall 2 on normalized connector forces (k_v = 10⁵ kips/ft (14.6 x 10⁵ kN/m))](../figures/fig-5-27.png)

FIG. 5.27  EFFECT OF A PANEL MISSING AT LEVEL 6-7 IN WALL 2 ON NORMALIZED CONNECTOR FORCES ($k_v$ = $10^5$ kips/ft (14.6 x $10^5$ kN/m))

<!-- page 210 -->

![FIG. 5.28 — Effect of a panel missing at level 10-11 in wall 2 on normalized connector forces (k_v = 10⁵ kips/ft (14.6 x 10⁵ kN/m))](../figures/fig-5-28.png)

FIG. 5.28  EFFECT OF A PANEL MISSING AT LEVEL 10-11 IN WALL 2 ON NORMALIZED CONNECTOR FORCES ($k_v$ = $10^5$ kips/ft (14.6 x $10^5$ kN/m))

<!-- page 211 -->

![FIG. 5.29 — Effect of a panel missing at level 2-3 in wall 3 on normalized connector forces (k_v = 10⁵ kips/ft (14.6 x 10⁵ kN/m))](../figures/fig-5-29.png)

FIG. 5.29  EFFECT OF A PANEL MISSING AT LEVEL 2-3 IN WALL 3 ON NORMALIZED CONNECTOR FORCES ($k_v$ = $10^5$ kips/ft (14.6 x $10^5$ kN/m))

<!-- page 212 -->

![FIG. 5.30 — Effect of a panel missing at level 6-7 in wall 3 on normalized connector forces (k_v = 10⁵ kips/ft (14.6 x 10⁵ kN/m))](../figures/fig-5-30.png)

FIG. 5.30  EFFECT OF A PANEL MISSING AT LEVEL 6-7 IN WALL 3 ON NORMALIZED CONNECTOR FORCES ($k_v$ = $10^5$ kips/ft (14.6 x $10^5$ kN/m))

<!-- page 213 -->

![FIG. 5.31 — Effect of a panel missing at level 10-11 in wall 3 on normalized connector forces (k_v = 10⁵ kips/ft (14.6 x 10⁵ kN/m))](../figures/fig-5-31.png)

FIG. 5.31  EFFECT OF A PANEL MISSING AT LEVEL 10-11 IN WALL 3 ON NORMALIZED CONNECTOR FORCES ($k_v$ = $10^5$ kips/ft (14.6 x $10^5$ kN/m))

<!-- page 214 -->

![FIG. 5.32 — Effect of asymmetric floor mass distribution on connector axial to shear force ratios (1 kip/ft = 14.6 kN/m)](../figures/fig-5-32.png)

FIG. 5.32  EFFECT OF ASYMMETRIC FLOOR MASS DISTRIBUTION ON CONNECTOR AXIAL TO SHEAR FORCE RATIOS (1 kip/ft = 14.6 kN/m)

<!-- page 215 -->

![FIG. 5.33 — Influence of connector axial stiffness k_a on normalized fundamental period (1 kip/ft = 14.6 kN/m)](../figures/fig-5-33.png)

FIG. 5.33  INFLUENCE OF CONNECTOR AXIAL STIFFNESS $k_a$ ON NORMALIZED FUNDAMENTAL PERIOD (1 kip/ft = 14.6 kN/m)

<!-- page 216 -->

![FIG. 5.34 — Influence of connector axial stiffness k_a on normalized connector shear forces and axial-to-shear force ratios (k_v = 10⁴ kips/ft (14.6 x 10⁴ kN/m))](../figures/fig-5-34.png)

FIG. 5.34  INFLUENCE OF CONNECTOR AXIAL STIFFNESS $k_a$ ON NORMALIZED CONNECTOR SHEAR FORCES AND AXIAL-TO-SHEAR FORCE RATIOS ($k_v$ = $10^4$ kips/ft (14.6 x $10^4$ kN/m))

<!-- page 217 -->

![FIG. 5.35 — Comparison of base shears for static and dynamic analyses (NBCC-1977) and force reduction factor μ_v (1 kips/ft = 14.6 kN/m, 1 kip = 4.45 kN)](../figures/fig-5-35.png)

FIG. 5.35  COMPARISON OF BASE SHEARS FOR STATIC AND DYNAMIC ANALYSES (NBCC-1977) AND FORCE REDUCTION FACTOR $\mu_v$ (1 kips/ft = 14.6 kN/m, 1 kip = 4.45 kN)

<!-- page 218 -->

![FIG. 5.36 — Comparison of horizontal storey shears for static and dynamic analyses (NBCC-1977), (1 kip = 4.45 kN)](../figures/fig-5-36.png)

FIG. 5.36  COMPARISON OF HORIZONTAL STOREY SHEARS FOR STATIC AND DYNAMIC ANALYSES (NBCC-1977), (1 kip = 4.45 kN)

<!-- page 219 -->

![FIG. 5.37 — Comparison of maximum connector shear forces for static and dynamic analyses (NBCC-1977) and associated force reduction factors (1 kip/ft = 14.6 kN/m, 1 kip = 4.45 kN)](../figures/fig-5-37.png)

FIG. 5.37  COMPARISON OF MAXIMUM CONNECTOR SHEAR FORCES FOR STATIC AND DYNAMIC ANALYSES (NBCC-1977) AND ASSOCIATED FORCE REDUCTION FACTORS (1 kip/ft = 14.6 kN/m, 1 kip = 4.45 kN)

<!-- page 220 -->

![FIG. 5.38 — Comparison of connector shear force distributions for dynamic and normalized static analyses (1 kip = 4.45 kN)](../figures/fig-5-38.png)

FIG. 5.38  COMPARISON OF CONNECTOR SHEAR FORCE DISTRIBUTIONS FOR DYNAMIC AND NORMALIZED STATIC ANALYSES (1 kip = 4.45 kN)
