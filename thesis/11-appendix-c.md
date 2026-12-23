<!-- page idx 273 -->

APPENDIX C

<!-- page 245 -->

# APPENDIX C

## INSTRUCTIONS FOR INPUT AND DESCRIPTION OF PROGRAM ARRANGEMENT TO CONFORM WITH SAP4

This Appendix contains a description as well as input instructions of additions to the structural analysis program SAP4 [24]. Some sections of this Appendix are to be inserted into the SAP4 manual at corresponding locations:

(1) Section C1.1, "Panel Element Description" corresponds to Section 4.9 in the SAP4 manual.

(2) Section C1.2, "Connector Element Description" corresponds to Section 4.10.

(3) Section C1.3, "Extension of Response Spectrum Analysis" is attached to Section 7.3.

(4) Section C2.1, "Input Instructions for Panel Element" is inserted as pages from IV.10.1 to IV.10.5.

(5) Section C2.2, "Input Instructions for Connector Element" is inserted as pages from IV.11.1 to IV.11.2.

(6) Section C2.3, "Additional Input Instructions for Response Spectrum Analysis" is to be inserted after item c. "spectrum data" on page VII.24.

Input examples as well as the overall program arrangement are presented in Sections C3.1 and C4.1, respectively.

<!-- page 246 -->

### C1.1 PANEL ELEMENT DESCRIPTION

A panel element is considered as a rectangular substructure with all interior nodes eliminated, leaving only boundary nodes.

The applied "four level" growth scheme demonstrated in Fig. 3.2 follows a single progression. Hence, the dimension in the horizontal direction (x-direction) remains constant, whereas expansion takes place in the vertical direction (in negative y-direction). The stepwise growth pattern can be visualized in three stages:

(1) Creation of the basic 4-node element (zero level).

(2) Creation of separate super element formations as shown in Fig. 3.2(a), namely end element, and level one and level two elements. These super elements can assume any of the formations demonstrated in Table 3.1 for single progression. Sequence of creation is indicated in Fig. 3.2(a) by the "growth direction".

(3) Coupling of the created super elements which leads to level three (Fig. 3.2(b)), or to level four (Fig. 3.2(c)) in an additional symmetric coupling.

A "consistent lumped" element mass matrix is derived from the full consistent mass matrix by distributing the total panel mass according to diagonal terms of the consistent mass matrix. A stress recovery throughout the panel element is pos-

<!-- page 247 -->

sible by specifying stress point locations in the zero level element (see Fig. 3.9).

<!-- page 248 -->

### C1.2 CONNECTOR ELEMENT DESCRIPTION

The connector element model can be described as an idealized two-node spring element with 4 degrees of freedom and zero dimensions in space, as shown in Fig. 5.2. The connector element stiffness matrix is then formulated by specifying connector axial and shear stiffnesses.

<!-- page 249 -->

### C1.3 EXTENSION OF RESPONSE SPECTRUM ANALYSIS

For an analysis of multistorey buildings, horizontal storey forces as well as base shears and base overturning moments, can be determined in an additional computation. Storey forces for the rth mode are herein expressed as

$$\{P\}_r = \lceil M \rfloor \{\phi\}_r \gamma_r S_a$$

The mass assigned to an individual storey is summed from nodal masses of the corresponding nodal points prescribed during input phase. The modal base shear is computed from force vector $\{P\}_r$ as,

$$V_r = [1]\{P\}_{rx}$$

where $[1]$ is a row vector of ones and $\{P\}_{rx}$ contains the lateral components of $\{P\}_r$. The modal base overturning moment is derived accordingly:

$$M_r = [x]\{P_r\}_x$$

where elements in row vector $[x]$ specify the height of storey masses above ground.

It is noted that the present program version is limited to two-dimensional cases, where x- and y-directions are defined as horizontal and vertical, respectively.

<!-- page 250 -->

### C2.1 INPUT INSTRUCTIONS FOR PANEL ELEMENT

TYPE 10 - PANEL ELEMENT

A rectangular homogeneous panel element with interior nodes eliminated and optional boundary node arrangement is created. The element is developed in a one-dimensional growth fashion during a four-level elimination procedure (Fig. 3.2).

Additional instructions for input which has to precede that for panel elements are as follows:

(1) Coordinates of nodal points relating only to panel elements do not have to be specified (i.e., x = y = z = 0.0 for those points; see "NODAL POINT DATA" page III.1 in SAP4 manual). Boundary conditions of panel elements are defined in x-y plane.

(2) If zero level elements (basic 4-node elements) are created by SAP4, the following considerations are necessary: (a) Additional, fully constrained nodes (in y-z plane) have to be introduced in order to specify dimensions of those elements ("NODAL POINT DATA", page III.1); (b) Zero level element data have to precede directly panel element data. For element type and sequence of creation see NOTE (3), page 251.

1\. **Control Card (10 I5)**

notes columns variable entry

5 Enter the number "9"

6 - 10 NUME Number of panel elements

11 - 15 NUMAT Number of different material property cards

(1) 16 - 20 IMAS EQ. 2 for "consistent lumped" mass (EQ. 1 for consistent mass)

(2) 21 - 25 ND Number of degrees of freedom per node

(3) 26 - 30 IS4 Number of different 4-node zero level elements created in SAP4

<!-- page 251 -->

NOTES/

(1) Only a lumped mass model is accepted in SAP4 during assembly and solution. For IMAS = 1, Subroutine PANEL creates and prints a consistent panel element mass matrix; then exit follows.

(2) At present available for rectangular 4-node elements:

ND = 2 Plane stress elements are created by PANEL (IS4 = 0) or by SAP4 (IS4 ≠ 0).

ND = 3 Nonconforming plate bending elements are created by PANEL.

(3) At present, element "TYPE 4" for plane stress or plane strain can be created by SAP4 and retrieved by PANEL. The sequence of creation has to follow the sequence of created panel elements. Each group of identical panel elements require either one (with B1) or two (with B1 and B2) start elements. Hence, one or two zero level elements are to be defined according to the creation sequence of start elements (for definition of B1 and B2, see Section 3.b, Card 1, page 253). See also NOTE (2) on page 250.

<!-- page 252 -->

2\. **Material Property Cards (I5,3F10.0,F15.0)**

For each different set of properties one card is required; total = NUMAT.

notes columns variable entry

5 I Number of property card

6 - 15 E(I) Young's modulus

16 - 25 POI(I) Poisson's ratio

26 - 35 THI(I) Panel thickness

36 - 50 RO(I) Mass density per unit volume

3\. **Panel Element Cards**

a. **nodal numbering (16I5,/,10I5,/,16I5,/,10I5)**

notes columns variable entry

5 M Number of panel element

6 - 10 NNOD Number of nodal points

11 - 15 IE(1) Nodal numbers, arranged

16 - 20 IE(2) counterclockwise (see Figs. 3.4 through 3.7)

⋮ ⋮

IE(NNOD)

cont'd

(1) in (15) IGEN Total number of identical panels; for nodal generation

NOTES/

(1) If IGEN ≠ 0, the next nodal numbering card is expected to give M,NNOD, with array IE(1), .... IE(NNOD) expressing the incremental differences of nodal points of two consecutive panel elements. The remaining (IGEN-2) nodal numbering cards need only M for input. For an identical panel element which is off sequence in the nodal generation, the nodal numbering has to be specified after which a new generation may follow, for which no further properties need be specified.

<!-- page 253 -->

b. **geometric properties**

Card 1 (I2,I3,3I5,4F10.0,I5)

notes columns variable entry

2 IRPT EQ.1; present panel element is identical to the previous one, no further input is necessary for this panel element

EQ.2; same as above, in addition no stresses are computed

EQ.0; default, normal continuation

5 MATTYP Material property card

6 - 10 NON Number of horizontal nodes

11 - 15 NLV Number of level one and level two elements

16 - 20 NCOP4 Type of level four coupling (see Fig. 3.6); EQ.0. skips level four

21 - 30 XL Length of panel element in x-direction

31 - 40 YL Length of panel element in y-direction

41 - 50 B1 Width of first start element

51 - 60 B2 Width of second start element; if not required, B2 = 0

61 - 65 NSPT Number of stress points in basic 4-node element (at present only for static analysis)

Card 2 (16I5)

notes columns variable entry

5 LEV(1) Type identifications for level

6 - 10 LEV(2) one and level two elements, see Tables 3.2 and 3.3; total = NLV

⋮ ⋮

LEV(NLV)

Card 3 (16I5)

notes columns variable entry

5 NCOPL(1) Types of coupling (level 3), see

6 - 10 NCOPL(2) Figs. 3.4 and 3.5. If no coupling required, skip this card

⋮ ⋮

NCOPL(NLV-1)

<!-- page 254 -->

c. **location of stress points in basic 4-node element (I5,2F10.0)**

One card is necessary for each stress point, total = NSPT. If NSPT = 0, skip this card.

notes columns variables entry

5 NPT Number of stress point

6 - 15 XSI(NPT) Natural coordinates for stress

16 - 25 ETA(NPT) points, see Fig. 3.9

d. **printing options**

If not printing is required, leave one blank card.

notes columns variables entry

5 IPLOC EQ.1; prints starting locations of dynamic arrays; otherwise EQ.0

6 - 10 IPLSTOP Same as IPLOC, but exit follows

11 - 15 IPMAT EQ.1; prints stiffness and mass matrix

<!-- page 255 -->

### C2.2 INPUT INSTRUCTIONS FOR CONNECTOR ELEMENT

TYPE 11 - CONNECTOR ELEMENT

A two-node connector or link element with two degrees of freedom per node - representing axial and shear deformations - is created.

1\. **Control Card (3I5)**

notes columns variables entry

4 - 5 Enter number "10"

6 - 10 NUME Number of connector-elements

11 - 15 NUMAT Number of different material properties

2\. **Material Property Cards (I5,2F10.0)**

For each different set of properties one card is required.

notes columns variables entry

5 MTY Number of property card

6 - 15 SA(MTY) Axial stiffness

16 - 25 SS(MTY) Shear stiffness

3\. **Numbering and Orientation Card (7I5)**

notes columns variables entry

5 MI Number of element, not necessarily in numbering order

6 - 10 NI Node I

11 - 15 NJ Node J

16 - 20 MTY Number of property card

21 - 25 IVH Orientation

IVH.EQ.1 for vertical joint

IVH.EQ.2 for horizontal joint

26 - 30 NS Force components to be calculated

NS.EQ.0 if no forces are to be calculated

NS.EQ.2, axial and shear forces are calculated

<!-- page 256 -->

(continued)

notes columns variables entry

(1) 31 - 35 IGEN Node generation IGEN.EQ.0, no generation, skip card number 4

4\. **Numbering Card for Node Generation (3I5)**

notes columns variables entry

5 MI1 Last element in generation series

6 - 10 NI1 Node NI of element MI1

11 - 15 NJ1 Node NJ of element MI1

NOTES/

(1) If IGEN-NE.0 a numbering series for the next elements (MI + IGEN), (MI + 2×IGEN) etc. is generated. Card No. 4 is necessary to indicate the last element of the series. The value (MI1-MI) has to be a multiple of IGEN. Nodal points NI and NJ are spaced at equal intervals.

For each new series to be created a new pair of cards 3 and 4 is necessary.

<!-- page 257 -->

### C2.3 ADDITIONAL INPUT INSTRUCTIONS FOR RESPONSE SPECTRUM ANALYSIS

These data which allow the computation of storey shears, base shear and overturning moment for multistorey structures are to be inserted after item c. "spectrum data" on page VII.24.

d. **number of storeys and storey height (I5,F10.0)**

notes columns variable entry

1 - 5 NSY Total number of storeys

6 - 15 SHT Storey height

3\. **storey mass information (2I5)**

For each storey one card is required (total = NSY), starting with the top storey.

notes columns variable entry

(1) 1 - 5 ISY Number of storey, in descending sequence from top (i.e., for top storey ISY = NSY)

6 - 10 NJT Number of nodal points assigned to the current storey. This includes nodes between floor levels. No nodes can be left out.

NOTES/

(1) The computational scheme of this Section requires that the global nodal numbering of the structure is in increasing order from bottom to top.

<!-- page 258 -->

### C3.1 INPUT EXAMPLES

![Input examples 1 and 2: the card listings, and the node numbering of each model](../figures/appendix-c-input-1-2.png)

```text 258
    INPUT EXAMPLE 1  - PANEL CANTILEVER (FIG.4.1A)
    16    1    0    5    1
     1    1    1    1    1    1    1
     5    1    1    1    1    1    1    0    0    0    0    0    0    1
     6    1    1    0    0    0    1
    16    1    1    0    0    0    1    0    0    0    0    0    0    1
     9    1    1    2    3
     1  30000.00       .30       .10 .000000733028
     1   16    1    2    3    4    5    6    7    8    9   10   11   12   13   14   15   16
     1    5    2    2    1.0000    2.0000     .2500
   110  110
     2
     1    0    1
 0
 0
     0    1
    INPUT EXAMPLE 2  - SHEAR WALL WITHOUT FLOOR MASSES (FIG.4.4D)
    34    2    0   12    1    0
     1    1    1    1    1    1    1
     2    1    1    1    1    1    1    0    0    0    0    0    0    1
     5    1    1    1    1    1    1    0    0    0    0    0    0    1
     6    0    0    1    1    1    1
    30    0    0    1    1    1    1    0    0    0    0    0    0    1
    31    1    1    1    1    1    1       0.0       0.0       0.0
    32    1    1    1    1    1    1       0.0       2.5       0.0
    33    1    1    1    1    1    1       0.0       2.5       2.5
    34    1    1    1    1    1    1       0.0       0.0       2.5
     4    1    1         2    00
     1                .00481778
            576000.00 576000.00 576000.00       .20       .20       .20 240000.00
 0
 0
 0
 0
 0
     1   31   32   33   34    1    0    0    0    0    0    0     .6667
     9    5    1    2    2    1
     1                        0.6667 .00481778
     1   10    1    2    3    4    5   10    9    8    7    6    5
     1    5    1    0    10.000    10.000      2.50
   120
     0    0    0
     2   10    5    5    5    5    5    5    5    5    5    5
  1
     3
  1
     4
  1
     5
  1
 0
 0
     0    1
  0
  0
```

<!-- page 259 -->

![Input example 3: the card listing, and the node numbering of the model](../figures/appendix-c-input-3.png)

```text 259
INPUT EXAMPLE 3 - 1-BAY 5-STOREY + MISSING PANEL + RIGID STOREY
  61    3    0    5    1
   1    1    1    1    1    1    1
   9    1    1    1    1    1    1                                  1
  10    0    0    1    1    1    1
  54    0    0    1    1    1    1                                  1
  55    1    1    1    1    1    1        0.        0.        0.
  56    1    1    1    1    1    1        0.        6.        0.
  57    1    1    1    1    1    1        0.        6.        3.
  58    1    1    1    1    1    1        0.        0.        3.
  59    1    1    1    1    1    1        0.       12.        0.
  60    1    1    1    1    1    1        0.       12.        4.
  61    1    1    1    1    1    1        0.        0.        4.
   4    4    1         2
   1                 0.004818
            576000.   576000.   576000.      0.17      0.17      0.17   246000.





   1   55   56   57   58    1                        1         0.6667
   2   55   56   57   58    1                        1         0.6667
   3   55   59   60   61    1                        1         0.6667
   4   55   56   57   58    1                        1         0.6667
   9    8    1    2    2    4
   1   576000.      0.17    0.6667  0.004818
   1    8    1    2    3    4    5    6    7    8
   1    5    3    0       24.       12.        3.
   3  100  110
   1    1
   1    0    1
   2    6   15   16   17   20   19   18
   1    5    2    1       24.       12.        3.
   3  100
   1
   1         1
   3    6   21   22   23   29   28   27
1
   5    6   43   44   45   51   50   49
1
   6    6   46   47   48   54   53   52
1
   7    6   24   25   26   32   31   30
1
   4   10   33   34   35   36   37   42   44   40   39   38
   1    5    2    0       24.       12.        4.
 110  100
   1
   1         1
   8    7    5    6    7    8    9   14   13
   1    5    3    0       24.       12.        3.
   2  100  110
   1    1
   1         1
  10   23    2
   1    10000.   100000.       VERTICAL JOINTS
   2 10000000. 10000000.       HORIZONTAL JOINTS
   1   10   15    2    2    2    1
   3   12   17
   4   18   21    2    2    2    1
   6   20   23
   7   27   33    2    2    2    1
   9   29   35
  10   30   35    2    2    2    1
  12   32   37
  13   38   43    2    2    2    1
  15   40   45
  16   40   46    2    2    2    1
  18   42   48
  19   12   13    1    1    2
  20   23   24    1    1    2
  21   29   30    1    1    2
  22   45   46    1    1    2
  23   51   52    1    1    2
```

<!-- page 260 -->

### C4.1 OVERALL SCHEME OF CHANGES ON SAP4

Alterations to SAP4 which are described in this Appendix consist of (i) exchange of Subroutines, (ii) insertion of new Subroutines and (iii) modification on existing Subroutines. The following files were created for this purpose:

(1) ELM9, ELN9 and PANEL, relating to the panel element (where ELM9 and ELN9 replace ELMT9 and ELT9 in SAP4),

(2) ELM10, ELN10 and CONN, relating to the connector element (where ELM10 and ELN10 replace ELMT10 and ELT10 in SAP4),

(3) FORCES, relating to additions in response spectrum analysis, and

(4) MOS to perform modifications on existing SAP4 Subroutines.

The file manipulations necessary on SAP4 are indicated by the scheme on the two following pages. Listings of the files ELM9, ELN9 (containing the new files of ELMT9 and ELT9) as well as PANEL are given in Appendix D.

<!-- page 261 -->

**File Manipulations on SAP4**

![Records 1 to 110 of the SAP4 file, with the replaced, inserted and changed ones marked by hand](../figures/appendix-c-files-1.png)

```text 261
REC   NAME                  REC   NAME

  1   OVLZER                 56   QDCOS
  2   SAP4                   57   TDCOS
  3   INPUTJ                 58   TRFPRD
  4   ELTYPE                 59   SLST
  5   TRUSS                  60   SLCCT
  6   BEAM                   61   LSTSTR
  7   PLANE                  62   LCTMOM
  8   THREED                 63   OVL6
  9   SHELL                  64   ELT7
 10   BOUND                  65   CLAMP
 11   SOL21                  66   OVL7
 12   ELMT9                  67   ELT8
 13   ELMT10                 68   THDFE
 14   ELMT11                 69   INP21
 15   PIPE                   70   CROSS2
 16   INL                    71   VECTR2
 17   ERROR                  72   SSLAW
 18   ADDSTF                 73   ST8R21
 19   PRINTD                 74   FACEPR
 20   STRESS                 75   DER3DS
 21   CALBAN                 76   FNCT
 22   STRSC                  77   OVL8
 23   PRIST                  78   ELT9
 24   ST3D16                 79   OVL9
 25   OVL1                   80   ELT10
 26   ELT1                   81   OVL10
 27   RUSS                   82   ELT11
 28   OVL2                   83   OVL11
 29   ELT2                   84   ELT12
 30   TEAM                   85   PIPEK
 31   NEWBM                  86   PIPES2
 32   SLAVE                  87   PIPES3
 33   OVL3                   88   SELECT
 34   ELT3A4                 89   TANGBC
 35   PLNAX                  90   BENDDC
 36   ELAW                   91   TANGKS
 37   POSINV                 92   PINVER
 38   QUAD                   93   BENDKS
 39   FORMB                  94   OVL12
 40   VECTOR                 95   SOLEQ
 41   CROSS                  96   SESOL
 42   DOT                    97   OVL13
 43   OVL4                   98   SOLEIG
 44   ELT5                   99   MODES
 45   BRICK8                100   SBLOCK
 46   DERIV                 101   SECNTD
 47   LOAD                  102   BANDET
 48   LOSTR                 103   MULT
 49   OVL5                  104   SSPCEB
 50   ELT6                  105   DECOMP
 51   TPLATE                106   INVECT
 52   STRETR                107   REDBAK
 53   CSTSTR                108   EIGSOL
 54   LCT9ST                109   JACOBI
 55   QTSHEL                110   SCHECK
```

<!-- page 262 -->

**File Manipulations on SAP4** (continued)

![Records 111 to 150 of the SAP4 file, with the modified and inserted ones marked by hand](../figures/appendix-c-files-2.png)

```text 262
REC   NAME

111   OVL14
112   DYNRES
113   HISTRY
114   EMID
115   LOAD1
116   GMTN
117   LOAD2
118   RESPON
119   DISPLR
120   DISPLY
121   ELOUTH
122   PLOT
123   STRSD1
124   OVL15
125   DYNSPE
126   RESPEC
127   EMIDR
128   SPECTR
129   SD
130   STRESR
131   ELOUTR
132   OVL16
133   SBSSOL
134   STEP
135   ADDMAS
136   PLOAD
137   EMIDS
138   GROUND
139   INDLY
140   INTHIS
141   LOADV
142   INOUT
143   SOLSTP
144   TRIFAC
145   REDVK
146   SDSPLY
147   SPLOT
148   ELOUTS
149   OPL

150   * EOF *
```

**Symbols:**

C ... Changes as indicated in Appendix D on page

R ... Replace indicated SAP4 Subroutines

A ... Insert indicated Subroutines

M ... Modifications as given in file MOS
