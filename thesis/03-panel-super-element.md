<!-- page idx 55 -->

CHAPTER III

DEVELOPMENT OF A PANEL SUPER ELEMENT

<!-- page 34 -->

# CHAPTER III

## DEVELOPMENT OF A PANEL SUPER ELEMENT

### 3.1 INTRODUCTION

The objective of this Chapter is the derivation of a homogeneous rectangular super finite element which allows an efficient dynamic analysis of shear wall type or box-type multistorey structures. One super element could represent a substructure in a continuous model or an actual physical panel such as a prefabricated panel connected to a structural system in a discrete or continuous manner.

Following the concepts of the previous Chapter, one panel is considered as a substructure where all interior nodes are eliminated, leaving only boundary nodes. Considerations which result in the development of a fourth level super element, in the following called "panel super element" or simply "panel element", are listed below:

(1) Flexibility in boundary node arrangement is desired, mainly to avoid unnecessary boundary degrees of freedom in the system equation.

(2) Minimization of eliminated internal nodes and of storage requirements, achieved by multilevel substructuring.

<!-- page 35 -->

(3) An efficient and simple reduction algorithm.

(4) The scheme should allow simple coding procedures as well as practical input.

In terms of computer program development, SUBROUTINE PANEL is created to furnish stiffness, mass and stress-displacement matrices for a panel element or a desired rectangular substructure. This Subroutine is meant to be attached to the element library of a multipurpose program. The present version of SUBROUTINE PANEL, listed in Appendix D, is compatible with SAP4 [24]. The latter is a structural analysis program for linear static and dynamic analysis. Corresponding input instructions for the panel element are included in Appendix C.

Major development steps necessary to establish the Subroutine are discussed in the following Sections. The presentation is best understood by considering one coupling step in a multilevel substructuring procedure, consisting of:

(a) creation of connectivity arrays,

(b) assembly into the higher level element, and

(c) reduction of the matrices to the chosen boundary nodes.

<!-- page 36 -->

The manner in which connectivity arrays are created depends largely on the "growth pattern" of the super element. This aspect is discussed in Section 3.3, with emphasis on the pattern used in this development. For the assembly, reference is made to standard finite element texts.since assembly is straightforward once the connectivity is known. In this study, major consideration is given to the reduction procedure. Whereas in the previous Chapter the theoretical background of a reduction, or static condensation, is formulated, the following Section discusses purely numerical aspects. Two reduction procedures are considered and presented in detail. An in-core solution during the reduction is chosen; thus an efficient storage scheme, discussed in Section 3.5, is an additional requirement in the overall performance of the Subroutine. A procedure for stress recovery adapted to the multilevel substructuring scheme is discussed separately in Section 3.4.

### 3.2 NUMERICAL CONSIDERATIONS FOR THE REDUCTION PROCEDURE

Since an in-core solution is applied, panel element matrices - namely, stiffness matrix $[K]$, mass matrix $[M]$ as well as stress-displacement matrix $[S]$ - are stored and operated on simultaneously. Load vector $\{P\}$ is not included in the procedure. Consequently, external loads

<!-- page 37 -->

may be applied only at retained boundary nodes.

In the following discussion of numerical aspects, only matrices $[K]$ and $[M]$ are considered. The reduction procedure itself is presented for one typical transformation step from, level i to level (i+1). Thus, $[K]$ and $[M]$ are assumed to be full. It should be noted that, during the first reduction step, $[K]$ could be banded whereas $[M]$ could be either banded or diagonally lumped.

In order to demonstrate a typical transformation, matrices $[K]$ and $[M]$ (both of order n), representing an assembly from the $i^{\underline{th}}$ level, are partitioned as follows:

$$[K] = \begin{bmatrix} [K_{11}] & [K_{12}] \\ {[K_{21}]} & [K_{22}] \end{bmatrix} \tag{3.1a}$$

and

$$[M] = \begin{bmatrix} [M_{11}] & [M_{12}] \\ {[M_{21}]} & [M_{22}] \end{bmatrix} \tag{3.1b}$$

where subscripts 1 and 2 indicate degrees of freedom to be retained and to be eliminated, respectively. Applying a congruence transformation using matrix $[T]$ from Eq.(2.15), of order n by (n-r), leads to reduced matrices $[\bar{K}]$ and $[\bar{M}]$ of Eqs.(2.16) and (2.17), representing level (i+1). The reduced system is then of order (n-r), where n is the order of the unreduced system, and r represents the

<!-- page 38 -->

number of degrees of freedom to be eliminated.

A congruence transformation or a reduction procedure implies a numerical algorithm for the evaluation of Eqs.(2.16) and (2.17). In this study two algorithms are compared, which may be termed "block elimination", and "step elimination". In a block elimination a Cholesky decomposition is applied [19], whereas the step elimination is based on an algorithm presented by Wilson [37] and extended in this study to include mass effects.

#### 3.2.1 Block Elimination

To demonstrate the operations necessary in this procedure, reduced stiffness and mass matrices are restated from Eqs. (2.16) and (2.17):

$$[\bar{K}] = [K_{11}] - [K_{12}][K_{22}]^{-1}[K_{21}] \tag{2.16}$$

and

$$\begin{aligned} [\bar{M}] = [M_{11}] - [M_{12}][K_{22}]^{-1}[K_{21}] - \\ {[K_{12}]}[K_{22}]^{-1}[M_{21}] + \\ {[K_{21}]}[K_{22}]^{-1}[M_{22}][K_{22}]^{-1}[K_{12}] \end{aligned} \tag{2.17}$$

Evaluation of the two equations is initiated by Cholesky decomposition of submatrix $[K_{22}]$

$$[K_{22}] = [\tilde{L}][\tilde{L}]^T \tag{3.2}$$

<!-- page 39 -->

where it should be noted that the formulation $[\tilde{L}] = [L][D]^{\frac{1}{2}}$ with $[K_{22}] = [L][D][L]^T$ is slightly more efficient [4]. Matrices $[\tilde{L}]$ and $[L]$ are of a lower triangular form, whereas $[D]$ is diagonal.

Proceeding with a forward substitution

$$[\tilde{L}][R] = [K_{12}] \tag{3.3}$$

yields $[R]$, used for composition of the reduced stiffness matrix

$$[\bar{K}] = [K_{11}] - [R]^T[R] \tag{3.4}$$

which is equivalent to Eq.(2.16). To reduce the mass matrix, $[R]$ is applied in a backward substitution

$$[\tilde{L}]^T[Y] = [R] \tag{3.5}$$

where it can be shown that $[Y] = [K_{22}]^{-1}[K_{21}]$. The reduced mass matrix is then expressed as

$$\begin{aligned} [\bar{M}] = [M_{11}] - [M_{12}][Y] - [Y]^T([M_{21}] - \\ {[M_{22}]}[Y]) \end{aligned} \tag{3.6}$$

a formulation which is equivalent to Eq. (2.17).

<!-- page 40 -->

#### 3.2.2 Step Elimination

In order to discuss this procedure, the partitioned matrices from Eq. (3.1) are rewritten as

$$[K] = \begin{bmatrix} [K_{11}] & \{g\} \\ \{g\}^T & k_{nn} \end{bmatrix} \tag{3.7a}$$

and

$$[M] = \begin{bmatrix} [M_{11}] & \{h\} \\ \{h\}^T & m_{nn} \end{bmatrix} \tag{3.7b}$$

where $\{g\}$ and $\{h\}$ are vectors of order (n-1) by 1, corresponding to submatrices $[K_{12}]$ and $[M_{12}]$ of Eq.(3.1). Transformation matrix $[T]$ from Eq. (2.15) is now of order n by (n-1) and is expressed as

$$[T] = \begin{bmatrix} [I] \\ - \frac{\{g\}^T}{k_{nn}} \end{bmatrix} \tag{3.8}$$

Equations (3.7a) and (3.7b) are thus transformed into

$$[\bar{K}] = [K_{11}] - \frac{1}{k_{nn}} \{g\}\{g\}^T \tag{3.9}$$

and

<!-- page 41 -->

$$\begin{aligned} [\bar{M}] = [M_{11}] - \frac{1}{k_{nn}}\{h\}\{g\}^T - \frac{1}{k_{nn}}\{g\}\{h\}^T + \\ + \frac{m_{nn}}{k_{nn}}\{g\}\{g\}^T \end{aligned} \tag{3.10}$$

reducing $[K]$ and $[M]$ by rank one. Applying this step r times leads to the reduced system which is of order (n-r). A prerequisite for this procedure is a numbering scheme which assigns the highest numbers to the degrees of freedom to be eliminated.

This stepwise elimination procedure is applied in an elegant algorithm, described by Wilson [37] for the reduction of stiffness matrix, stress-displacement matrix and force vector. For this study the mass matrix as expressed by Eq.(3.10) is incorporated into the algorithm. A formulation similar to Eqs. (3.9) and (3.10) was presented by Irons [38] using energy expressions which lead to development of the frontal solution method [39] for reducing the stiffness matrix.

In order to assess block elimination and step elimination in an appropriate manner, a comparison of the two algorithms is included in Section 3.2.3.

<!-- page 42 -->

#### 3.2.3 Comparison of the Two Procedures

To compare two numerical procedures effectively, it is best to perform an operation count and compute storage raquirements [40]. This is demonstrated in Appendix A, while in this Section only the results are discussed. The basic assumption under which the two methods are compared is that both matrices $[K]$ and $[M]$ are full and are reduced simultaneously.

In the operation count, only higher terms of the number of multiplications and divisions are retained according to generally accepted conventions. In Appendix A the following expressions are derived for operation counts:

$$OB = \frac{3}{2} n^2r - nr^2 - \frac{1}{3} r^3 \tag{3.11}$$

and

$$OS = 2n^2r - 2nr^2 + \frac{2}{3} r^3 \tag{3.12}$$

where OB and OS are the number of operations for block elimination and step elimination, respectively, and n and r denote total and reduced number of degrees of freedom (see Section 3.2). For comparison, it is convenient to divide both equations by $n^3$ and to use the substitution: z = r/n, where z < 1.

<!-- page 43 -->

Then,

$$O\bar{B} = OB/n^3 = \frac{3}{2} z - z^2 - \frac{1}{3} z^3 \tag{3.13}$$

and

$$O\bar{S} = OS/n^3 = 2z - 2z^2 + \frac{2}{3} z^3 \tag{3.14}$$

Evaluation of these equations for z leads to ratios $O\bar{B}/O\bar{S}$ as a useful criteria for comparison. Variation of z results in the following $\overline{OB}/\overline{OS}$ ratios:

z $\overline{OB}/\overline{OS}$

0.1 0.77

0.2 0.79

0.3 0.80

0.4 0.80

0.5 0.79

0.6 0.75

0.7 0.69

0.8 0.59

0.9 0.45

This shows that for most practical cases, i.e., for z = r/n = 0.1 to 0.7, a block elimination executes only 70 to 80 percent as many operations as are performed in a step elimination.

<!-- page 44 -->

Considering storage requirements, the following approximate expressions are derived in Appendix A:

Block elimination : $n^2 + (n-r)r$

Step elimination : $n^2$

The above comparison shows that step elimination is less favorable according to an operation count, but more favorable with regard to storage requirements. Since an in-core reduction scheme is chosen, the storage requirement is considered of higher priority. In addition, for most of the applications in this study the reduction process for a substructure requires only a fraction of the computing time consumed during the solution of the system equations. Thus, application of block elimination would lead to only negligible savings. A step elimination is therefore used in the multilevel reduction scheme. It should be emphasized that a step elimination algorithm is conveniently attached to a computer program, assuming degrees of freedom are labelled as discussed in Section 3.2.2.

A flow chart of the algorithm is attached in Appendix B. Reduction of the stress-displacement matrix, also included in the flow chart, is discussed in Section 3.4. A FORTRAN listing of the step elimination is included in Appendix D (see SUBROUTINE STAR). It is noted that matrices

<!-- page 45 -->

are stored as one-dimensional arrays, which requires that stiffness and mass matrices be stored in Mode 1, shown in Fig. 3.1(a).

### 3.3 THE MULTILEVEL GROWTH SCHEME

#### 3.3.1 General Scheme

The general concept of the super finite element technique or multilevel substructuring is discussed in Chapter II,and examples are presented in Fig. 2.1.

Rectangular structural components allow the application of multilevel schemes (Fig. 2.1(b)); however, the growth should be directed so as to allow arbitrary aspect ratios and reasonable flexibility for the retained boundary nodes. Important additional requirements to influence selection of a growth scheme are listed in Section 3.1.

Rectangular growth patterns are possible in two fashions:

(1) Using double progression, and

(2) Using single progression, as demonstrated in Table 3.1.

<!-- page 46 -->

Inspection of the patterns shows that a double progression results in fewer eliminations. However, it is also apparent that a variation of aspect ratio is more difficult and, additionally, more complicated coding procedures are to be expected compared to a single progression.

Thus, a single progression scheme was chosen for the formation of a panel element. In the multilevel scheme described in the following Section, levels from zero to four are included, leading to a doubly symmetric substructure or panel element.

#### 3.3.2 Description of the Suggested Scheme

The applied growth scheme demonstrated in Fig. 3.2 follows the principle of single progression. Hence, the dimension in the horizontal direction (x-direction) remains constant, whereas expansion takes place in the vertical direction (in negative y-direction). The stepwise growth pattern leading to a fourth level panel element can be visualized in three stages:

(1) Creation of the basic 4-node element (zero level).

<!-- page 47 -->

(2) Creation of separate super element formations as shown in Fig. 3.2(a), namely end element, and level one and level two elements. These super elements can assume any of the formations demonstrated in Table 3.1 for single progression. Sequence of creation is indicated in Fig. 3.2(a) by the "growth direction".

(3) Coupling of the created super elements, which leads to level three (Fig. 3.2(b))or to level four (Fig. 3.2(c))in an additional symmetric coupling.

Levels from zero to four are presented below, referring to Figs. 3.3 through 3.7 and to Tables 3.2 and 3.3. The presentation discusses the different possibilities for boundary node arrangements and demonstrates type identifications necessary for input.

##### 3.3.2.1 Level zero

The basic finite element is created. Any type of 4-node, preferably rectangular, finite element is acceptable. Length A and height B for the element, indicated in Fig. 3.3(a), are determined by panel dimensions and by the desired mesh size. Stiffness and mass properties of the 4-node element determine the properties of the panel element.

<!-- page 48 -->

It should be noted that element mass matrix may be consistent or of a semi-definite nature (diagonal with possible zero terms along the diagonal, see Chapter IV). Considerations necessary for the basic stress-displacement matrix are discussed in Section 3.4.

The sequence of nodal numbering for the 4-node basic element is counter-clockwise, starting with the node on the lower left-hand corner, as shown in Fig. 3.3(a). This numbering convention remains the same for all higher level elements. Figures 3.2(b) and 3.2(c) show the numbering of degrees of freedom for the membrane element and the plate bending element used in this study.

##### 3.3.2.2 Level one

Two types of super elements are created, start element and end element. Both are assembled in a horizontal manner from the basic 4-node finite element as shown in Table 3.2. The panel dimension as well as mesh size in horizontal direction (x-direction), both defined at this level, are expressed by XL, and by NHN the number of horizontal nodal points, respectively (see Table 3.2 and Appendix C).

The start element is basically supplied for the creation of level two elements. For dimensions in vertical direction two possibilities are indicated in Table 3.2, namely B1 or B2, thus allowing a certain flexibility for boundary node arrangement along the vertical side of the

<!-- page 49 -->

panel element. Three-digit type identification numbers are used for input, i.e., (100)* and (200) when B1 or B2 are applied, respectively. After assembly, start elements are directly carried into level two, or through tape writing into level three.

An end element defines the boundary node arrangement along the upper horizontal side. Six different types (symmetric) are included in the present version of the program, identified by one-digit numbers, ranging from (1) to (6) (see Table 3.2). It is noted that end elements are always of height B1. The matrices for an end element are written on tape, retrieved either in level three or level four.

##### 3.3.2.3 Level two

A single progression using start elements from level one is generated in this level. Two options for level two elements are possible, as apparent from Table 3.3:

(1) boundary nodes on vertical sides are retained, or

(2) boundary nodes on vertical sides are eliminated.

\* Input identification or the type of super elements is within brackets in Figures, Tables and in the text.

<!-- page 50 -->

In addition, a level two element may be composed of B1 or B2 start elements.

For input identification the 3-digit number from level one is applied, with the first digit indicating if B1 or B2 is used. The boundary node option is determined by specifying the number of coupling steps with the second or third digit as follows: for eliminated boundary nodes the second location is used (e.g., type (120)) and for retained boundary nodes the third location is used (e.g., type (102)).

For retained boundary nodes at vertical edges, the generation of connectivity arrays can be based on the following observation: the number of boundary nodes increases by $2(2^{NSP}-1)$, where NSP gives the number of coupling steps.

Generated level two elements are stored on tape in order to be coupled in level three. Or, alternatively, level two elements are used directly as output elements, or substructures.

##### 3.3.2.4 Level three

Level three is identified by a coupling procedure of level one and level two elements, both retrieved from tape. Each coupling step leaves the two possibilities:

<!-- page 51 -->

(1) Boundary nodes are eliminated (NCOPL = 1), or

(2) Boundary nodes are retained (NCOPL = 2).

Coupling may be demonstrated by the following two examples.

**Example 1**

Three elements of level one and two, i.e., types (2), (100) and (210), as shown in Fig.3.4(a) are to be coupled. Two coupling steps are necessary, chosen as NCOPL(1) = 1, and NCOPL(2) = 2, thus leaving one boundary node in each of the vertical sides. The new level three element shown in Fig. 3.4(b) may be written in short form as (2,100,210/1,2).

**Example 2**

For the panel element shown in Fig. 3.5, all boundary nodes on the vertical sides are retained. The type of the coupled element is identified as (3,201/2).

A level-three element may be written on tape to be used in level-four, or it could be used for output.

<!-- page 52 -->

##### 3.3.2.5 Level four

In this level a symmetric coupling is provided for a level-three element or for an end element. A symmetric coupling can be achieved by a rotation about the x-axis, or by an in-plane rotation about the z'-axis, as demonstrated in Fig. 3.6(a). The in-plane rotation was chosen for this procedure.

The two coupling options - namely, boundary nodes, are to be retained or eliminated - are in level four determined by NCOP4 = 1 and NCOP4 = 2, respectively. In Fig.3.6 symmetric coupling is demonstrated for a level three element of type (2,110/1). Figures 3.6(b) and 3.6(c) show corresponding level four elements, types (2,110/1,1) and (2,110/1,2), respectively. It is noted that the short form of level three is extended by the value for NCOP4.

An example which demonstrates the connectivity arrays necessary for a symmetric coupling is given by Fig.3.7 and Table 3.4. Connectivity arrays are listed for a membrane case (ND = 2) and for a bending case (ND = 3) (see Table 3.4). Numbering conventions follow those established in level zero (Fig.3.3).

<!-- page 53 -->

### 3.4 STRESS RECOVERY

In this work a procedure for stress recovery is used, following the multilevel scheme of Section 3.3.2. Thus, a reduced stress-displacement matrix is created, which relates internal stresses to the remaining boundary degrees of freedom. Whereas assembly and reduction of stiffness and mass matrix take place in a closely related manner, separate considerations are necessary for the stress-displacement matrix. A reduction of the stress-displacement matrix is usually performed in finite element analysis when internal nodes in a basic element are eliminated (see also [37]). The same concept is, in the following, adapted to the super finite element technique.

An alternate procedure, normally applied in substructuring, is the complete retrieval of internal displacements and, consequently, any desired stress recovery is possible [ 7]. In a multilevel scheme this would necessitate a series of back substitutions using Eq. (2.30c). As a result complicated coding procedures are to be expected. For the stress recovery described below a back substitution is therefore not applied. This results, however, in the limitation that displacement output is only available for the retained super nodes. This restriction should be acceptable for most practical applications.

<!-- page 54 -->

The theoretical aspects which follow are an extension of the concepts presented in Section 2.5, as expressed by Eqs. (2.29) through (2.31).

On element level (level zero) the relationship between stresses and displacements can be stated as

$$\{\sigma\} = [S]\{u\}$$

where $\{\sigma\}$ is the stress vector, $\{u\}$ represents the nodal displacement and $[S]$ is the stress-displacement matrix of order NS by ND, with NS the number of stress components and ND the number of degrees of freedom. The stress-displacement matrix is reassembled and transformed through several levels in an analog manner as demonstrated in Eqs. (2.29) and (2.30) for stiffness and mass matrix, i.e.,

$$\begin{aligned} [\bar{S}_1] &= [S_0][T_0] \\ &\vdots \\ {[\bar{S}_m]} &= [\bar{S}_{m-1}][\bar{T}_{m-1}] \end{aligned} \tag{3.15}$$

The final stress vector for the subregion, $[\sigma_m]$, is then expressed as

$$[\sigma_m] = [\bar{S}_m]\{\bar{x}_m\} \tag{3.16}$$

<!-- page 55 -->

where

$\{\bar{x}_m\}$ are displacements of the super nodes.

Equation (3.15) represents a series of coordinate transformations; stresses from Eq. (3.16) are therefore exact to machine precision compared to those which are derived from an equivalent fully assembled finite element model.

To conform the reduction of the stress-displacement matrix with the step elimination algorithm from Section 3.2.2, matrix $[S]$ is stored according to the scheme of Fig.3.8 and is then partitioned as follows

$$[S] = [[S_1]\{w\}] \tag{3.17}$$

where

$\{w\}$ represents the last column and

$[S_1]$ represents the remaining submatrix of $[S]$ .

Applying now the transformation using $[T]$ from Eq. (3.8) results in the reduced stress-displacement matrix

$$[\bar{S}] = [S_1] - \frac{1}{k_{nn}} \{g\}\{w\}^T \tag{3.18}$$

which is compatible with stiffness and mass matrices from Eqs. (3.9) and (3.10). The algorithm requires the eliminated degrees of freedom to be labelled with the highest

<!-- page 56 -->

numbers in the numbering sequence (see also Section 3.2.2).

The incorporation of Eq. (3.18) into the reduction algorithm is demonstrated by the flow-chart of Appendix B and by SUBROUTINE STAR in Appendix D.

The stress-displacement matrix of the $m^{\underline{th}}$ level, $[\bar{S}_m]$, is produced in an accumulative way during several reduction steps (see Equation Set (3.15)). Thus, if matrix $[S_0]$ for the basic zero level element represents NS stress components, matrix $[\bar{S}_m]$ for the panel element represents NS*M stress components, where M is the number of basic elements of which the panel element is composed. Locations of stress points, specified in the basic element, determine therefore the distribution of stress points over the whole panel element, as demonstrated in the example of Fig. 3.8. For an assumed situation of plane stress with NS = 3 (i.e., $\sigma_x$,$\sigma_y$,$\sigma_{xy}$). and two degrees of freedom per node, the order for the stress-displacement matrix in the example presented would be of 24 by 20.

The above example indicates that stress-displacement matrices can be of a large order. On the other hand, the nature of the accumulative procedure does not allow a more selective stress computation which would result in lower order matrices. Core storage is therefore more likely to be exceeded when a stress computation is included in the analysis.

<!-- page 57 -->

### 3.5 STORAGE SCHEME

An in-core solution requires that stiffness, mass and stress-displacement matrices as well as those matrices from the previous level used for assembly be kept in high speed storage simultaneously. Computation of starting locations and length of the dynamic arrays, as well as total storage requirement, is therefore necessary at the beginning of the procedure.

The scheme outlined in Table 3.5 indicates 3 in-core storage phases:

(1) Storage of elements from level zero to level two,

(2) storage of level-three elements, and

(3) storage of level-four elements.

Tape storage is used to transfer the arrays from one storage phase to another. The scheme in Table 3.5 gives starting locations for stiffness matrices only (L0 to L5); mass and stress-displacement matrices are stored in a parallel manner, as apparent from the general arrangement.

During all stages the matrices are stored as one-dimensional arrays, stiffness and mass matrices in Mode 1 during reduction phase and in Mode 2 during output phase

<!-- page 58 -->

(Fig.3.1) , stress-displacement matrices are stored according to Fig. 3.9.

### 3.6 DISCUSSION AND CONCLUDING REMARKS

A rectangular substructure or panel element is derived where internal nodes are eliminated and which allows flexibility in locations of nodes along the boundaries. A multilevel scheme is developed and a reduction procedure is used which operates efficiently for the scheme presented. The panel element is created in stages from level zero to level four and may be either symmetric (level three) or doubly symmetric (level two and four),as demonstrated in Figs. 3.4 through 3.7 and Table 3.3. Stress recovery is consistent with the multilevel scheme and allows a complete stress computation within the substructure.

Applications in Chapter IV demonstrate the efficient use of the panel element as well as its limitations, in vibration analysis of structures. Examples are also presented for static analysis and stress recovery.

The scheme presented in this Chapter may be considered as the necessary basic development. Extensions to the present version, which may lead to a more general panel element, are possible with little effort.

<!-- page 59 -->

Suggested additions for the start element (level one) are the following:

(1) An irregular pattern for the start element allows different spacing of vertical grid lines.

(2) Allowance of different material properties in the start element could simulate ribs or openings.

(3) Creation of more than two possible start elements (i.e., introduction of height B3 and B4).

More variations for boundary node arrangement could be achieved by:

(1) More arbitrary selection for retained nodes in the end element.

(2) Option of retaining boundary nodes only on one vertical side.

Rotations of the element as a rigid body are independent of the above-mentioned developments and may be included through:

(1) In-plane rotations

(2) Out-of-plane rotations, thus allowing a three-dimensional analysis

(3) Mirror image.

<!-- page 60 -->

TABLE 3.1  GROWTH PATTERNS

| DOUBLE PROGRESSION | DOUBLE PROGRESSION | SINGLE PROGRESSION |
|---|---|---|
| 19 Eliminations in 3 Stages | 15 Eliminations in 5 Stages | 21 Eliminations in 4 Stages |
| NOTE: Boundary Nodes are not shown. | | |

<!-- page 61 -->

TABLE 3.2  LEVEL ONE ELEMENTS

| IDENTIFICATION (FOR NHN = 5) | IDENTIFICATION (FOR NHN = 5) | TYPE |
|---|---|---|
| START ELEMENTS | | (100) |
| | | (200) |
| END ELEMENTS | | (1) or (100) |
| | | (2) |
| | | (3) |
| | | (4) |
| | | (5) |
| | | (6) |
| • Retained Nodes | ○ Eliminated Nodes | |
| NOTES TO END ELEMENTS: | | |
| TYPE (3): Corner and midside nodes are retained (NHN ≥ 5) | | |
| TYPE (4): Midside node is retained (NHN ≥ 3) | | |
| TYPE (6): Nodes next to corner nodes are retained (NHN ≥ 5) | | |

<!-- page 62 -->

TABLE 3.3  LEVEL TWO ELEMENTS

| IDENTIFICATION (FOR NHN = 5) | TYPE USING B1 | TYPE USING B2 | REMARKS |
|---|---|---|---|
| | (100) | (200) | vertical boundary nodes are retained |
| | (101) | (201) | |
| | (102) | (202) | |
| etc. | | | |
| | (100) | (200) | vertical boundary nodes are eliminated |
| | (110) | (210) | |
| | (120) | (220) | |
| etc. | | | |
| • Retained nodes | | | |
| Eliminated nodes are not shown. | | | |

<!-- page 63 -->

TABLE 3.4  COUPLING IN LEVEL FOUR (EXAMPLE 2) NUMBERING OF DEGREES OF FREEDOM

| Number of Degrees of Freedom | ND = 2 Element (1) | ND = 2 Element (2) | ND = 3 Element (1) | ND = 3 Element (2) |
|---|---|---|---|---|
| 1 | 11 | -5 | 16 | 7 |
| 2 | 12 | -6 | 17 | -8 |
| 3 | 15 | -13 | 18 | -9 |
| 4 | 16 | -14 | 22 | 19 |
| 5 | 13 | -15 | 23 | -20 |
| 6 | 14 | -16 | 24 | -21 |
| 7 | 5 | -11 | 19 | 22 |
| 8 | 6 | -12 | 20 | -23 |
| 9 | 7 | -1 | 21 | -24 |
| 10 | 8 | -2 | 7 | 16 |
| 11 | 9 | -3 | 8 | -17 |
| 12 | 10 | -4 | 9 | -18 |
| 13 | | | 10 | 1 |
| 14 | | | 11 | -2 |
| 15 | | | 12 | -3 |
| 16 | | | 13 | 4 |
| 17 | | | 14 | -5 |
| 18 | | | 15 | -6 |

<!-- page 64 -->

TABLE 3.5  DYNAMIC STORAGE ARRAYS FOR MATRICES

| GENERAL ARRANGEMENT FOR ARRAYS | LOCATIONS DURING LEVEL ZERO TO LEVEL TWO | LOCATIONS DURING LEVEL THREE | LOCATIONS DURING LEVEL FOUR |
|---|---|---|---|
| | Level Remarks | | |
| LO =1 | LO | LO | LO |
| stiffness matrices | zero for B1 | element before last coupling step | end element or level three element |
| | L1 | L10 | L100 |
| | zero for B2 | final level three element | level four element |
| | L2 | | |
| | one start element for B1 | | |
| | L3 | | |
| | one start element for B2 | | |
| | L4 | | |
| | two second last coupling step | | |
| | L5 | | |
| | one and two end element last step | | |
| KO | KO | KO | KO |
| mass matrices | | | |
| MO | | | |
| stress-displacement matrices | | | |
| MTOT | | | |
| of same length | | | |

<!-- page 65 -->

![FIG. 3.1 — Storage schemes for stiffness and mass matrix](../figures/fig-3-1.png)

FIG. 3.1  STORAGE SCHEMES FOR STIFFNESS AND MASS MATRIX

<!-- page 66 -->

![FIG. 3.2 — Growth scheme of the level-four panel element](../figures/fig-3-2.png)

FIG. 3.2  GROWTH SCHEME OF THE LEVEL-FOUR PANEL ELEMENT

<!-- page 67 -->

![FIG. 3.3 — Numbering of 4-node elements; (a) nodal numbering, (b) degrees of freedom for plane stress, and (c) degrees of freedom for plate bending](../figures/fig-3-3.png)

FIG. 3.3  NUMBERING OF 4-NODE ELEMENTS; (a) NODAL NUMBERING, (b) DEGREES OF FREEDOM FOR PLANE STRESS, AND (c) DEGREES OF FREEDOM FOR PLATE BENDING

<!-- page 68 -->

![FIG. 3.4 — Coupling in level three (Example 1); (a) level one and level two elements, and (b) level three elements](../figures/fig-3-4.png)

FIG. 3.4  COUPLING IN LEVEL THREE (EXAMPLE 1); (a) LEVEL ONE AND LEVEL TWO ELEMENTS, AND (b) LEVEL THREE ELEMENTS

<!-- page 69 -->

![FIG. 3.5 — Coupling in level three (Example 2); (a) level one and level two elements, and (b) level three element](../figures/fig-3-5.png)

FIG. 3.5  COUPLING IN LEVEL THREE (EXAMPLE 2); (a) LEVEL ONE AND LEVEL TWO ELEMENTS, AND (b) LEVEL THREE ELEMENT

<!-- page 70 -->

![FIG. 3.6 — Coupling in level four (Example 1)](../figures/fig-3-6.png)

FIG.3.6  COUPLING IN LEVEL FOUR (EXAMPLE 1)

<!-- page 71 -->

![FIG. 3.7 — Coupling in level four (Example 2); (a) nodal numbering for level three element, and (b) nodal numbering for level four element before reduction of internal nodes](../figures/fig-3-7.png)

FIG. 3.7  COUPLING IN LEVEL FOUR (EXAMPLE 2); (a) NODAL NUMBERING FOR LEVEL THREE ELEMENT, AND (b) NODAL NUMBERING FOR LEVEL FOUR ELEMENT BEFORE REDUCTION OF INTERNAL NODES

<!-- page 72 -->

![FIG. 3.8 — Storage scheme for stress-displacement matrix](../figures/fig-3-8.png)

FIG. 3.8  STORAGE SCHEME FOR STRESS-DISPLACEMENT MATRIX

<!-- page 73 -->

![FIG. 3.9 — Example for stress point locations; (a) basic 4-node element, and (b) panel element](../figures/fig-3-9.png)

FIG. 3.9  EXAMPLE FOR STRESS POINT LOCATIONS; (a) BASIC 4-NODE ELEMENT, AND (b) PANEL ELEMENT
