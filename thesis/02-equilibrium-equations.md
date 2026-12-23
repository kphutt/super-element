<!-- page idx 31 -->

CHAPTER II

SOLUTION OF EQUILIBRIUM EQUATIONS IN DYNAMIC ANALYSIS USING SUBSTRUCTURING TECHNIQUES

<!-- page 11 -->

# CHAPTER II

## SOLUTION OF EQUILIBRIUM EQUATIONS IN DYNAMIC ANALYSIS USING SUBSTRUCTURING TECHNIQUES

### 2.1 INTRODUCTION

In this Chapter, the theoretical aspects necessary for derivation of a reduced set of dynamic equilibrium equations are discussed. Several methods of substructuring applied for this purpose are summarized in the following Sections, namely static condensation, component mode synthesis and the super finite element technique, where the latter is a procedure based on static condensation. However, for a presentation of the general formulation, a summary of the Rayleigh-Ritz method is given first.

### 2.2 REDUCED EQUILIBRIUM EQUATIONS IN DYNAMIC ANALYSIS

In this Section the equilibrium equations for a discretized system and its equivalent reduced set are identified.

The governing matrix equation for a dynamic finite element system is expressed by [25],[26],[27]

$$[M]\{\ddot{u}\} + [C]\{\dot{u}\} + [K]\{u\} = \{P\} \tag{2.1}$$

This equation states equilibrium of all forces at time t, with $\{u\}$,$\{\dot{u}\}$ and $\{\ddot{u}\}$ being the time-dependent state vectors expressing displacements, velocities and accelerations. Forces consist of inertia forces $\{F_I\} = [M]\{\ddot{u}\}$, viscous

<!-- page 12 -->

damping forces $\{F_D\} = [C]\{\dot{u}\}$, elastic forces $\{F_E\} = [K]\{u\}$ and the time-dependent load vector $\{P\}$. Coefficient matrices $[M]$,$[C]$ and $[K]$ represent mass, damping and stiffness matrices respectively. If the coefficient matrices remain constant the problem is a linear one, and for its solution there exist basically two methods: direct integration and mode superposition. The latter is preceded by a solution of the eigenvalue problem.

The major concern in this work is the reduction of system equation (2.1) prior to its solution. This is generally achieved by creating subregions or substructures, and instead of working with the original finite element assembly, only those degrees of freedom representing boundaries of the subregions enter into the main equation.

A new set of equations which represents the reduced system is written as

$$[\bar{M}]\{\ddot{y}\} + [\bar{C}]\{\dot{y}\} + [\bar{K}]\{y\} = \{\bar{P}\} \tag{2.2}$$

where

$$[\bar{M}] = [T]^T[M][T] \tag{2.3a}$$

$$[\bar{C}] = [T]^T[C][T] \tag{2.3b}$$

$$[\bar{K}] = [T]^T[K][T] \tag{2.3c}$$

and

$$\{\bar{P}\} = [T]^T\{P\} \tag{2.3d}$$

<!-- page 13 -->

Transformation matrix $[T]$, of order n by q, thus transforms the original equation set of order n by n into a new reduced set of order q by q. The nodal displacements $\{y\}$ relating to the reduced set are then expressed by

$$\{u\} = [T]\{y\} \tag{2.4}$$

For a solution of the original system (Eq. (2.1)) by first solving the free vibration problem assuming harmonic time-varying displacements, one arrives at the eigenvalue problem of the original system:

$$[K]\{\phi\} - \omega^2[M]\{\phi\} = \{0\} \tag{2.5}$$

where

$\omega$ is the circular frequency.

and

$\{\phi\}$ represents modal displacement shapes.

Subjecting the coefficient matrices $[K]$ and $[M]$ in Eq. (2.5) to the same constraints as applied in Eqs. (2.3a) and (2.3c) results in the reduced eigenvalue problem

$$[\bar{K}]\{a\} - \rho[\bar{M}]\{a\} = \{0\} \tag{2.6}$$

<!-- page 14 -->

The new eigenpairs $\rho_i$ and $\{a\}_i$ represent approximations to frequencies and mode shapes of the unreduced system. Approximated normalized modal displacements of eliminated degrees of freedom can be retrieved from Eq. (2.4) by inserting $\{a\}_i$ for back substitution.

The reduced eigenvalue problem as stated in Eq. (2.6) is the core equation in dynamic substructuring. The reduced equation set must result in good approximations of the first significant frequencies and mode shapes in order to consider a substructuring technique.

For the solution of a reduced system the following assumption is made: subregions stay linear during solution phase and constant damping exists within a subregion. In this study Rayleigh damping is assumed; damping is therefore excluded in the description and demonstration of reduction procedures.

The external force vector $\{P\}$ is not reduced if nodal forces are applied only at retained degrees of freedom. To retrieve eliminated displacements and hence stresses, after solution Eq. (2.4) can be applied. An alternative method, of retaining stresses more directly, will be presented in Chapter III.

<!-- page 15 -->

Application of substructuring techniques, namely static condensation, component mode synthesis and the super finite element technique,all described in the following Sections, leads to a reduced set of equations, as presented by Eq. (2.2) or (2.6). The theoretical basis of these reduction procedures lies in a Rayleigh-Ritz analysis. A review of this method, therefore, is presented next.

### 2.3 REVIEW OF RAYLEIGH-RITZ ANALYSIS

The deformation-based finite element method, for static as well as for dynamic analysis, is basically recognized as a Rayleigh-Ritz (or Ritz) analysis [28,29]. This applies to a continuum which is reduced to a discrete system, as well as to a discrete system which is further reduced to fewer degrees of freedom. The second case applies to the procedures presented in the following Sections. The Rayleigh Ritz method is therefore discussed for a discrete dynamic system.

The unreduced generalized eigenvalue problem of order n is restated from Section 2.1:

$$[K]\{\phi\} - \omega^2[M]|\phi\} = \{0\} \tag{2.5}$$

In a Ritz analysis approximations are derived for the first p significant solutions $\omega_i$ and $\{\phi\}_i$, i = 1,p, by assuming basis vectors $\{\psi\}_i$, i = 1,q, where p < q < n.

<!-- page 16 -->

The first p approximate solution shapes are then represented by linear combinations as

$$\{v\} = \sum_{i=1}^{q} c_i \{\psi\}_i \tag{2.7}$$

where

$c_i$ are the Ritz coordinates which determine the participation of a basis vector in a deformation shape.

A set of chosen basis vectors must approximate the least dominant subspace spanned by the exact solution vectors.

To arrive at the reduced eigenvalue problem, Rayleigh's quotient $\rho$ is stated as

$$\rho(\phi) = \frac{\{\phi\}^T[K]\{\phi\}}{\{\phi\}^T[M]\{\phi\}} \tag{2.8}$$

where $\rho(\phi)$ is the minimum over all possible vectors $\{\phi\}$ and represents an upper bound on frequencies [13,28,30].Substituting the deformation shapes $\{v\}$ from Eq. (2.7) for $\{\phi\}$in Eq. (2.8); leads to

$$\rho(v) = \frac{\sum_{i=1}^{q} \sum_{j=1}^{q} c_i c_j \bar{k}_{ij}}{\sum_{i=1}^{q} \sum_{j=1}^{q} c_i c_j \bar{m}_{ij}} \tag{2.9}$$

<!-- page 17 -->

with

$$\bar{k}_{ij} = \{\psi\}_i^T[K]\{\psi\}_j \tag{2.10a}$$

and

$$\bar{m}_{ij} = \{\psi\}_i^T[M]\{\psi\}_j \tag{2.10b}$$

Extremizing $\rho(v)$ with respect to the coefficients $c_i$ yields

$$[\bar{K}]\{a\} - \rho[\bar{M}]\{a\} = \{0\} \tag{2.6}$$

which is the reduced eigenvalue problem as stated in Section 2.1.

Coefficient matrices $[\bar{K}]$ and $[\bar{M}]$ consist of elements $\bar{k}_{ij}$ and $\bar{m}_{ij}$, respectively. The reduced system is of order q and is solved for q eigenpairs $\rho_i$,$\{a\}_i$, i = 1,q, where $\rho_i$ represents an upper bound solution for frequencies, and vector $\{a\}_i$ represents the Ritz coordinates. The reduced matrices $[\bar{K}]$ and $[\bar{M}]$ can thus be derived in a congruence transformation from the unreduced matrices:

$$[\bar{K}] = [T]^T[K][T] \tag{2.3c}$$

and

$$[\bar{M}] = [T]^T[M][T] \tag{2.3a}$$

<!-- page 18 -->

where

$$[T] = [\{\psi\}_1 \{\psi\}_2, ..., \{\psi\}_q] \tag{2.11}$$

The transformation matrix $[T]$ thus consists of the chosen basis vectors and is of order n by q.

Matrices $[\bar{K}]$ and $[\bar{M}]$ may be visualized as projected operators on q-dimensional space, represented by $[T]$, or alternatively in a physical interpretation their elements may be seen as energy terms, expressed by Eq. (2.10). If transformation matrix $[T]$ of Eq. (2.11) is also applied to damping matrix and load vector, the complete dynamic equilibrium equation is reduced, as expressed by Eq. (2.2).

Static condensation and component mode synthesis, discussed in the following Sections, are both Ritz transformations and differ only in the choice of basis vectors in matrix $[T]$. It should be mentioned that the subspace iteration technique [21,24] used for the solution of the generalized eigenvalue problem, consists of a sequence of Ritz transformations, applied in an iterative manner.

### 2.4 STATIC CONDENSATION

In order to derive Ritz transformation shapes used in static condensation, Eq. (2.5) which may in this case represent the full system or only a substructure is rewritten in partitioned form [31,32]:

<!-- page 19 -->

$$\left(\begin{bmatrix} [K_{11}][K_{12}] \\ {[K_{21}]}[K_{22}] \end{bmatrix} - \omega^2 \begin{bmatrix} [M_{11}][M_{12}] \\ {[M_{21}]}[M_{22}] \end{bmatrix}\right) \begin{Bmatrix} \{x_1\} \\ \{x_2\} \end{Bmatrix} = \{0\} \tag{2.12}$$

This system of equations consists of two sets, unknown in displacement vectors $\{x_1\}$ and $\{x_2\}$, where $\{x_2\}$ defines displacements which are to be eliminated. Using the second equation set, subvector $\{x_2\}$ can be expressed in terms of subvector $\{x_1\}$ in the following manner:

$$\begin{aligned} \{x_2\} = - ([K_{22}] - \omega^2[M_{22}])^{-1}([K_{21}] - \\ - \omega^2[M_{21}])\{x_1\} \end{aligned}$$

or

$$\{x\} = \begin{Bmatrix} \{x_1\} \\ \{x_2\} \end{Bmatrix} = [T(\omega)]\{x_1\} \tag{2.13}$$

with

$$[T(\omega)] = \begin{bmatrix} [I] \\ - ([K_{22}] - \omega^2[M_{22}])^{-1}([K_{21}] - \omega^2[M_{21}]) \end{bmatrix} \tag{2.14}$$

Equation (2.13) is equivalent to Eq.(2.4); however, transformation matrix $[T]$ is expressed as a function of $\omega$ (Eq.(2.14)). Since frequency $\omega$ is not known prior to the solution, Eq.(2.14) can only be applied in an iterative fashion and is impractical for large systems [31]. A common convention in static condensation, therefore, is to

<!-- page 20 -->

assume $\omega = 0$. This results in the simplified transformation matrix

$$[T(0)] = [T] = \begin{bmatrix} [I] \\ -[K_{22}]^{-1}[K_{21}] \end{bmatrix} \tag{2.15}$$

Inertia forces inside subregions, discussed in more detail in Sections 2.5 and 2.6, are neglected in Eq. (2.15). In physical terms, transformation matrix $[T]$ from Eq. (2.15) represents deformation shapes generated by unit displacements at the retained nodes when degrees of freedom to be eliminated are released.

Applying Eq. (2.15) to stiffness and mass matrices, according to Eqs. (2.3a) and (2.3c), results in the reduced stiffness matrix

$$[\bar{K}] = [K_{11}] - [K_{12}][K_{22}]^{-1}[K_{21}] \tag{2.16}$$

and in the reduced mass matrix

$$\begin{aligned} [\bar{M}] = [M_{11}] - [M_{12}][K_{22}]^{-1}[K_{21}] - [K_{12}][K_{22}]^{-1}[M_{21}] \\ + [K_{21}][K_{22}]^{-1}[M_{22}][K_{22}]^{-1}[K_{12}] \end{aligned} \tag{2.17}$$

This simultaneous reduction of stiffness and mass matrices was first derived by Guyan [11] and was subsequently described and applied by several authors as a technique for dynamic substructuring [6,7,15,23].

<!-- page 21 -->

If a lumped mass model is used, i.e., $[M_{12}] = [M_{21}]^T = [0]$,Eq.(2.17) may be simplified to

$$[\bar{M}] = [M_{11}] + [K_{21}][K_{22}]^{-1}[M_{22}][K_{22}]^{-1}[K_{12}] \tag{2.18}$$

The reduced mass matrix $[\bar{M}]$ in Eqs. (2.17) and (2.18) will always be consistent and full, where consistent is meant in the sense of energy consistent with stiffness matrix $[\bar{K}]$, since identical deformation shapes are used for reduction of both matrices. In mathematical terms the procedure is equivalent to a Gauss elimination on stiffness matrix $[K]$. Numerical aspects for efficient application of Eqs. (2.16) through (2.18) are discussed in Chapter III.

For many engineering applications it is common practice to assume masses of eliminated degrees of freedom as zero. The complete equation set (Eq.2.12)) is then written as:

$$\left(\begin{bmatrix} [K_{11}][K_{12}] \\ {[K_{21}]}[K_{22}] \end{bmatrix} - \omega^2 \begin{bmatrix} \lceil M \rfloor & [0] \\ {[0]} & [0] \end{bmatrix}\right) \begin{Bmatrix} \{x_1\} \\ \{x_2\} \end{Bmatrix} = \{0\} \tag{2.19}$$

Applying the reduction leads to

$$([\bar{K}] - \omega^2\lceil M \rfloor) \{x_1\} = \{0\} \tag{2.20}$$

where $[\bar{K}]$ is stated in Eq. (2.16) and $\lceil M \rfloor$ represents diagonal mass terms associated with the retained degrees of

<!-- page 22 -->

freedom. Assumption of zero masses at eliminated degrees of freedom is the only case where the reduced system leads to exactly the same results as the original system.

Internal inertia forces, related to eliminated degrees of freedom and neglected in Eq. (2.15), will be considered in the component mode synthesis, summarized in the following section.

### 2.5 COMPONENT MODE SYNTHESIS

The component mode synthesis [16,17,33], leads to an improved representation of mass characteristics of a substructure. A short summary of the method, mainly according to [34] is given below. Formulations presented for one component, use the following subscripts: B refers to retained boundary nodes, I represents eliminated interior nodes and N represents a transformation by normal modes.

The unreduced component matrices are partitioned according to boundary and interior degrees of freedom

$$[K] = \begin{bmatrix} [K_{BB}][K_{BI}] \\ {[K_{IB}]}[K_{II}] \end{bmatrix} \tag{2.21a}$$

and

<!-- page 23 -->

$$[M] = \begin{bmatrix} [M_{BB}][M_{BI}] \\ {[M_{IB}]}[M_{II}] \end{bmatrix} \tag{2.21b}$$

A transformation is then performed using Eqs.(2.3a) and (2.3c) with transformation matrix

$$[T'] = \begin{bmatrix} [I] & [0] \\ {[T_S]} & [T_N] \end{bmatrix} \tag{2.22}$$

Matrix $[T']$ is composed of submatrix

$$[T_I] = \begin{bmatrix} [I] \\ {[T_S]} \end{bmatrix} = \begin{bmatrix} [I] \\ -[K_{II}]^{-1}[K_{IB}] \end{bmatrix} \tag{2.23}$$

which corresponds to Eq. (2.15) and represents a static condensation, with $[T_S] = -[K_{II}]^{-1}[K_{IB}]$. The submatrix

$$[T_N] = [\{\phi_I\}_1,\{\phi_I\}_2,...,\{\phi_I\}_p] \tag{2.24}$$

contains the first p normal modes, derived from the solution of the eigenvalue problem:

$$([K_{II}] - \omega^2[M_{II}])\{\phi_I\} = \{0\} \tag{2.25}$$

represented by the internal degrees of freedom.

<!-- page 24 -->

Applying the congruence transformation to $[K]$ and $[M]$, using $[T']$ (and Eqs. 2.3a,c), leads to the reduced matrices

$$[\bar{K}] = \begin{bmatrix} [\bar{K}_{BB}] & [0] \\ {[0]} & [\bar{K}_{NN}] \end{bmatrix} \tag{2.26}$$

and

$$[\bar{M}] = \begin{bmatrix} [\bar{M}_{BB}] & [\bar{M}_{BN}] \\ {[\bar{M}_{NB}]} & [\bar{M}_{NN}] \end{bmatrix} \tag{2.27}$$

The submatrices in $[\bar{K}]$ are defined as follows:

$$\begin{aligned} [\bar{K}_{BB}] &= [T_I]^T[K][T_I] \\ &= [K_{BB}] - [K_{IB}][K_{II}]^{-1}[K_{BI}] \end{aligned}$$

and

$$[\bar{K}_{NN}] = [T_N]^T[K_{II}][T_N]$$

Due to the special nature of $[T']$, the off-diagonal matrices in $[\bar{K}]$ are zero. Submatrices in $[\bar{M}]$ are:

$$[\bar{M}_{BB}] = [T_I]^T[M][T_I]$$

which, when expanded corresponds to Eq. (2.17), and

<!-- page 25 -->

$$\begin{aligned} [\bar{M}_{BN}] = [\bar{M}_{NB}]^T &= [T_S]^T[M_{II}][T_N] + [M_{BI}][T_N] \\ &= -[K_{BI}][K_{II}]^{-1}[M_{II}][T_N] + [M_{BI}][T_N] \end{aligned}$$

representing mixed modes.

If the mode shapes of the constrained component are orthonormalized with respect to $[M_{II}]$; i.e.,

$$\{\phi_I\}_i [M_{II}]\{\phi_I\}_j = \delta_{ij}$$

with

$$\delta_{ij} = \begin{cases} 0, \text{ for } i \neq j \\ 1, \text{ for } i = j \end{cases}$$

the reduced equations are simplified to

$$[\bar{K}] = \begin{bmatrix} [\bar{K}_{BB}] & & \\ & \omega_1^2 & \\ & & \ddots \\ & & & \omega_p^2 \end{bmatrix} \tag{2.28a}$$

and

$$[\bar{M}] = \begin{bmatrix} [\bar{M}_{BB}] & [\bar{M}_{BN}] \\ {[\bar{M}_{NB}]} & [I] \end{bmatrix} \tag{2.28b}$$

Component frequencies $\omega_1$ to $\omega_p$ were derived from the internal eigenvalue problem (Eq.(2.25)). The fact that $[\bar{M}_{BN}] = [\bar{M}_{NB}]^T \neq [0]$,creates a "generalized inertia coupling"

<!-- page 26 -->

[35] which leads to a higher occupancy in the mass matrix as compared to the stiffness matrix.

Matrices $[\bar{K}]$ and $[\bar{M}]$ are assembled into the system equation for solution. Internal degrees of freedom can be visualized as p internal nodal points with one degree of freedom each, representing generalized coordinates or amplitudes of the normal modes.

In summary, the component mode synthesis consists basically of a static condensation and additionally imposed generalized displacements represented by the p lowest normal modes of the constrained components. These additional degrees of freedom allow a good approximation of internal inertia forces. A component or a substructure can therefore be of any dimension, as long as all significant normal modes are included in the analysis. Selection of the p lowest modes, however, may involve difficulties [36]. It is also noted that during the solution of the eigenvalue problem of Eq. (2.25) all interior degrees of freedom need to be kept in core. Component mode synthesis, therefore, fails when advantage is taken of repetitive patterns inside the component, as is done in multilevel substructuring.

<!-- page 27 -->

### 2.6 SUPER FINITE ELEMENT TECHNIQUE

The super finite element technique can be applied for static as well as for dynamic analysis. [7,15,28] In a static analysis this method may be regarded as straightforward, whereas in a dynamic analysis several considerations concerning internal inertia forces are necessary, partially discussed in Sections 2.3 and 2.4.

A super element is a multilevel substructure subjected to a series of static condensations. A first-level element, for example, is initially composed of basic elements (i.e., zero level elements) which were derived by assuming continuous displacement fields. The displacement fields of a first level element are then described by a linear combination of (discrete) nodal displacements at eliminated degrees of freedom originally introduced by zero level elements. First level degrees of freedom are now the basis for a second level element. The procedure is continued to any multilevel stage and can thus be described as a series of transformations from one set of variables to a reduced set of super variables [7]. In Fig. 2.1, typical examples for multilevel substructuring are given for one - and two - dimensional finite elements.

<!-- page 28 -->

#### 2,6.1 Reduction of Static Equilibrium Equations

Static condensation of stiffness matrix $[K]$ applied in a multilevel scheme implies the creation of transformation matrix $[T]$ (Eq. (2.15)) at each level. The series of transformations, beginning with zero level and ending with the $m^{\underline{th}}$ level equation may be summarized as

$$\begin{aligned} [K_0]\{X_0\} &= \{P_0\} \\ &\vdots \\ {[\bar{K}_m]}\{\bar{X}_m\} &= \{\bar{P}_m\} \end{aligned} \tag{2.29}$$

The procedure is initiated by a transformation from zero to first level equations; i.e.,

$$[\bar{K}_1] = [T_0]^T[K_0][T_0] \tag{2.30a}$$

$$\{\bar{P}_1\} = [T_0]^T\{P_0\} \tag{2.30b}$$

and

$$\{\bar{X}_1\} = [T_0]^T\{X_0\} \tag{2.30c}$$

It can be shown that the $m^{\underline{th}}$ level assembly furnishes exactly the same results as the fully assembled equation set. A formal mathematical proof is given in [7]. A short proof, which also provides insight into the numerical procedure, is given by the following reasoning: static condensation on stiffness matrix $[K]$ is equivalent to a Gauss elimin-

<!-- page 29 -->

ation; thus, elimination of the $s^{\underline{th}}$ equation has the following effect on the $j^{\underline{th}}$ element in the $i^{\underline{th}}$ equation:

$$\bar{k}_{ij} = k_{ij} - k_{sj} k_{is}/k_{ss}$$

and for the RHS

$$\bar{P}_i = P_i - P_s k_{is}/k_{ss}$$

It is important to realize that the sequence of eliminations is arbitrary in order. In the super finite element technique the sequence is chosen such that repeating blocks of identical equation formations are eliminated only once. Or in physical terms, constraints in equivalent subregions are released simultaneously.

#### 2.6.2 Reduction of Dynamic Equilibrium Equations

A dynamic analysis using super finite elements can be considered as an extension of the static analysis since the mass matrix is reduced in a parallel fashion; i.e.,

$$[\bar{M}_1] = [T_0]^T[M_0][T_0] \tag{2.31}$$

thus leading to an extension of equation set (2.30). A simultaneous elimination of internal inertia terms in repeating subregions, or equation blocks, takes place by imposing static deflection shapes as constraints. The $m^{\underline{th}}$

<!-- page 30 -->

level matrices $[\bar{K}_m]$ and $[\bar{M}_m]$ representing stiffness and mass properties of a substructure are assembled into the overall system equation.

Whereas the reduced matrix $[\bar{K}_m]$ stores the exact stiffness properties, mass matrix $[\bar{M}_m]$, derived by energy consistent transformations, represents only approximations of the original inertia properties, unless reduced to massless degrees of freedom only (see Section 2.3). Thus, solutions are always approximate, however, they possess the favourable features of a Ritz solution, namely convergence to the lowest frequencies and mode shapes with a higher convergence rate for lower modes, as well as upper bound solutions if complete and consistent deformation shapes are used in the basic elements.

Internal forces are not known in advance as in a static analysis. Inertia forces which are activated by the natural frequencies of the structure are therefore not taken into account (only those created by static deformation-shapes). Magnitude of the inertia forces inside the subregion or component, due to dynamic deformation $\{X\}$, is estimated by the product $\{X\}^T\{m\}$, [7]. Deformation vector $\{X\}$ can be expressed as a superposition of normal modes of the component. Vector $\{m\}$ represents internal nodal masses.

<!-- page 31 -->

Large internal masses and/or large dynamic internal deformations, lead to large values of $\{X\}^T\{m\}$. Thus, errors are introduced into the analysis unless component modes are used. It is therefore vital to limit the size of the super-elements in regions of high mass concentration. Or more generally, the size of the super element should be such that the lowest natural frequencies of the constrained super-element are higher in magnitude than the highest significant natural frequencies of the total structure.

### 2.7 CONCLUDING REMARKS

Component mode synthesis and static condensation, both based on a Ritz analysis, are two different approaches in dynamic substructuring. It should be mentioned here that the component mode method is quite popular in aerospace work where, for example, one aeroplane wing is represented by one component and obviously normal component modes cannot be neglected in this case. On the other hand, in multi-storey structures - the field of interest in this study - one component such as a panel will not have a significant modal contribution to the total structure. This is one main reason why component modes are not taken into account in the present study. At the same time advantage can be taken of multilevel substructuring, since it is impractical to use multilevel substructuring and component modes in one proce-

<!-- page 32 -->

dure (Section 2.4). The use of deformation shapes other than the static ones, for the reduction of the mass matrix, was studied but not applied in this work.

Multilevel substructuring is implemented in the next Chapter, in the derivation of a panel element. Emphasis is placed on numerical considerations and on an efficient growth scheme.

<!-- page 33 -->

![FIG. 2.1 — Typical examples of super finite elements (a) line elements, (b) rectangular elements, and (c) trapezoidal elements](../figures/fig-2-1.png)

FIG. 2.1 TYPICAL EXAMPLES OF SUPER FINITE ELEMENTS (a) LINE ELEMENTS, (b) RECTANGULAR ELEMENTS, AND (c) TRAPEZOIDAL ELEMENTS
