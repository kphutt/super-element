<!-- page idx 20 -->

CHAPTER I

INTRODUCTION

<!-- page 1 -->

# CHAPTER I

## INTRODUCTION

### 1.1 GENERAL

Tall structures, in particular those represented by shear wall or coupled shear wall systems, have traditionally been analyzed using approximate methods. This implies uniform structural patterns not allowing irregularities in the stiffness or mass distribution along the height of the structure.

Modern digital computers and the advancement of the finite element method allow the analysis of complex civil engineering structures within high accuracy; this includes shear wall-type structures of arbitrary three-dimensional arrangement. Detailed information for structural response can be obtained, such as complete deformation shapes, or the stress concentrations around openings, for example.

However, the prohibitive computational costs for large-size structures urged the reorganization of solution schemes of the conventional finite element analysis, apparent through the appearance of substructuring techniques. Structures with many hundreds, or even thousands, of degrees of freedom, can thus be analyzed economically, particularly

<!-- page 2 -->

when repetitive structural patterns are present, as occurs in many modern highrise structures.

Savings are particularly noticeable for dynamic analysis, since the solution of the dynamic equilibrium equations - in many cases identical to the solution of an eigenvalue problem - is particularly costly for large structural systems. Reduction of an equation set in dynamic analysis, i.e., "dynamic substructuring" requires, however, greater analytical effort than in the case of static analysis, the actual effort depending on the desired level of refinement in the representation of the mass. In some cases, crude lumping may result in good approximations of dynamic properties. In other cases a "consistent mass matrix" or even "component modes" may need to be applied in a substructuring technique in order to achieve satisfactory results.

Development of new analytical techniques - or adapting available ones to present needs - is a basic requirement in any technological process. The modularity applied by the modern building industry invites the use of substructuring techniques. Moreover, in the development of these techniques, consideration should be given to increased industrialization evident in the form of large-panel constructions, where continuous or discrete panel-to-panel connections may exist. Thus, a substructuring technique should possess the

<!-- page 3 -->

versatility to be applicable not only to the more conventional "continuous" type of construction but also to precast panel structures where substructures may be employed to represent actual physical panels interconnected at selected points.

Finally, the need to include dynamic procedures in structural analysis programs, namely, to include appropriate mass representation in the substructuring technique, becomes increasingly apparent as building codes begin to treat the true dynamic nature of wind and earthquake loadings.

### 1.2 REVIEW OF PREVIOUS WORK

In a discussion of substructuring techniques one may consider static substructuring and dynamic substructuring as two different but interrelated developments. Previous work performed in static substructuring, also known as static condensation, will be presented first. An additional review of research applied to shear wall and panel structures is given in Section 5.1.

#### 1.2.1 Static Substructuring

During the early development stages of finite element analysis, static condensation was applied for a single element to eliminate internal degrees of freedom. The use of complete polynomials to express displacement shapes, or in another

<!-- page 4 -->

case,creation of quadrilateral elements assembled from triangular elements, result in internal nodes [1,2]. As a subsequent development, static condensation was applied to eliminate element degrees of freedom originated by incompatible modes [3]. In all the above cases more refined element behaviour is obtained without increasing the number of degrees of freedom.

The concept of eliminating selected degrees of freedom in a complete structural assembly became popular mainly for frame structures, where degrees of freedom of secondary importance were removed. Eliminated degrees of freedom relate mostly to small deformations (e.g., axial or rotational), or to points where there exist no applied external loads. Primarily work which may be summarized as "matrix structural analysis"[4,5,6] made use of this approach.

A further step in the development of static substructuring is characterized by the more systematic approach where internal degrees of freedom of individual structural components are eliminated; thus; the total structure is composed of substructures and is represented only by the nodal points at the substructure boundaries. These reduced subassemblies are also described as super finite elements or macro elements. Their use is particularly effective when repetitively applied. Some of the more recent work is mentioned below.

<!-- page 5 -->

Egeland and Araldsen [7] described a general purpose program which allows generation of a super finite element library. This program was utilized to provide large savings in the analysis of ship hulls. A more systematic procedure with automatic partitioning of the structure into substructures performed according to available core memory, was designed by Utku [8]. This scheme allows efficient solution of large structures even on small size computers.

An efficient and refined special purpose program for linear analysis of complex reinforced concrete walls was developed by Peterson and Popov [9,10]. Rectangular substructures, defined by the user, may be divided into any finite element mesh; different material properties as well as openings can be included. Arbitrary loading and flexibility in desired displacement and stress output contribute to the versatility of this program.

#### 1.2.2 Dynamic Substructuring

Most of the above work, although designed for static analysis, may be used for a dynamic analysis if appropriate lumped masses are introduced and if the solution of the equations is extended to a dynamic problem. This approach is used effectively for many practical engineering problems. However, adequate mass representation depends to a large

<!-- page 6 -->

extent on the experience of the analyst.

Guyan [11] introduced a more refined mass formulation for the reduced subsystem, by subjecting the mass matrix to the same reduction constraints as the stiffness matrix. Thus, inertia characteristics of a substructure can be expressed by an "energy consistent", fully occupied mass matrix which results in an improved representation of the dynamic substructure properties. For an ideal situation, i.e., when complete and identical displacement shapes exist for the element stiffness and mass matrices [12], upper bound solutions are obtained for the structural system, since the procedure is then equivalent to a Rayleigh-Ritz analysis [13].

Derivation of the consistent substructure mass matrix has been presented by many authors [6,7,15,23]. Applications have been reported by Egelund and Araldsen [7] who describe the use as well as the limitation of the consistent mass matrix, incorporated in a program using the super finite element technique. Goodno and Gere [14,15] investigated concrete shear cores using three-dimensional floor-to-floor subassemblies modelled by a consistent mass formulation. However, a lumped mass representation resulted in the same accuracy, with less computational effort.

The component mode synthesis can be considered as a separate development in dynamic substructuring. In this

<!-- page 7 -->

scheme additional displacement shapes represented by normal modes of the constrained substructure are superimposed on the consistent formulation. The method was originated by Hurty [16,17] and later summarized by Hurty and Hou [18]. In more recent work, Holze and Boresi [19] applied the method to plate vibrations, with emphasis on numerical aspects. The component mode synthesis is rarely used for multistorey structures; however, Barber and Blotter [20] demonstrated economic application compared to standard dynamic analysis. Their investigation includes free vibration analysis of 4 and 6-storey structures divided into two components or substructures.

The close relationship between dynamic substructuring and the solution of the structural eigenvalue problem should be emphasized, since the reduction of the dynamic equilibrium equations to a more compact form is an intermediate step toward the solution of the eigenproblem. Moreover, regarding the subspace iteration technique, the two procedures are equivalent, since a similar mathematical formulation exists. The subspace iteration technique developed by Bathe and Wilson [21,22] is an efficient scheme for computation of the significant lowest eigenpair; thus, it can be described as concealed dynamic substructuring.

<!-- page 8 -->

### 1.3 PRESENT STUDY

The purpose of this study is the development of a versatile and efficient substructuring procedure for rectangular structural patterns which includes a generation of mass properties. Thus, a more economical dynamic analysis than usually available from general purpose programs can be performed. The class of structures to be investigated includes shear wall type structures and, in particular, large-panel structures where discrete connections may exist. In future applications of the procedure it is expected to obtain further insight into the response characteristics of panelized structures subjected to dynamic excitation.

The general scope of this work involves the development of a computer subroutine attached as a substructure option to an efficient and widely used multipurpose program, rather than the creation of an independent program. The popular linear static and dynamic analysis program SAP4 [24] was chosen for this purpose.

The following Chapters describe the development of a super finite element technique and present applications which include a detailed parametric study of a large-panel structure subjected to earthquake excitation. The content of individual Chapters is outlined below.

<!-- page 9 -->

In Chapter II, different methods for substructuring in dynamic analysis are reviewed. Mathematical formulations of the procedures are presented as congruence transformations based on a Rayleigh-Ritz analysis.

Chapter III describes the substructuring technique used in this study. It is formulated as a multilevel substructuring scheme for the creation of a rectangular "panel element". Stiffness and mass, as well as stress-displacement, matrices are derived. The major considerations focus on:

(1) Numerical procedures for the reduction algorithm, and

(2) Description of the multilevel growth scheme including the necessary input identifications.

The stress recovery procedure and the storage scheme for dynamic arrays are also discussed.

Chapter IV presents applications of the panel element in free vibration analysis, as well as a stress recovery using static analysis. Plate bending vibrations are investigated for different arrangements of panel elements, using consistent and lumped mass models. Shear wall problems demonstrate the influence of concentrated floor masses on the accuracy and the versatility with which the panel element is applied.

<!-- page 10 -->

In Chapter V a large-panel precast structure consisting of 12 storeys is investigated for earthquake loading using elastic response spectrum analysis. Horizontal joints are assumed continuous, whereas discrete connectors exist in vertical joints at floor levels. Overall structural response with emphasis on connector forces is evaluated for

(1) Uniformly distributed stiffness and inertia properties, and

(2) Structural discontinuities over the height of the structure. This includes rigid or monolithic storeys, missing panels and non-uniform floor mass distribution.

The results obtained from a parametric investigation of this structure are summarized in Section 5.5.

Chapter VI contains a brief summary of this study, together with concluding remarks.
