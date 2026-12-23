<!-- page idx 265 -->

APPENDIX A

<!-- page 239 -->

# APPENDIX A

## OPERATION COUNT AND STORAGE REQUIREMENTS FOR BLOCK AND STEP ELIMINATION

The conditions under which the operation count is performed are described in Section 3.2.3. Since symmetric matrices are involved, operations take place only in the upper triangle. Operation counts and storage requirements are presented separately for block and step elimination.

### A1.1 BLOCK ELIMINATION

Block elimination consists of a series of matrix operations resulting in the following equations of Section 3.2.1:

$$[\bar{K}] = [K_{11}] - [R]^T[R] \tag{3.4}$$

$$\begin{aligned} [\bar{M}] = [M_{11}] - [M_{12}][Y] - \\ - [Y]^T([M_{21}] - [M_{22}][Y]) \end{aligned} \tag{3.6}$$

The two equations, evaluated in Table A.1, on page 237 lead to a total number of operations given by

$$\begin{aligned} OB = \frac{3}{2} n^2 - nr^2 - \frac{1}{3} r^3 + \\ \text{terms of lower order} \end{aligned} \tag{3.11}$$

<!-- page 240 -->

and is obtained from summation of column 3. Corresponding storage requirements listed in Column 4 are $(n^2 + r(n-r))$.

### A1.2 STEP ELIMINATION

The equations for one step elimination, derived in Section 3.2.2, are:

$$[\bar{K}] = [K_{11}] - \frac{1}{k_{nn}} \{g\}\{g\}^T \tag{3.9}$$

and

$$\begin{aligned} [\bar{M}] = [M_{11}] - \frac{1}{k_{nn}} \{h\}\{g\}^T - \\ - \frac{1}{k_{nn}} \{g\}\{h\}^T + \frac{m_{nn}}{k_{nn}^2} \{g\}\{g\}^T \end{aligned} \tag{3.10}$$

An operation count for stiffness matrix $[K]$ reduced during r steps is performed as follows:

$$\begin{array}{c|c} \text{Step} & \text{Operation Count} \\ \hline 1^{\underline{st}} & \frac{(n-1)n}{2} \approx \frac{n^2}{2} \\ 2^{\underline{nd}} & \frac{(n-2)(n-1)}{2} \approx \frac{(n-1)^2}{2} \\ \vdots & \vdots \qquad \vdots \\ r^{\underline{th}} & \frac{(n-r)n-r+1)}{2} \approx \frac{(n-r+1)^2}{2} \\ \hline \text{TOTAL} & N = \frac{1}{2} \sum_{i=n-r+1}^{n} i^2 \end{array}$$

<!-- page 241 -->

or

$$N = \frac{1}{2} \sum_{1}^{n} i^2 - \frac{1}{2} \sum_{1}^{n-r} i^2 \tag{A.1}$$

An evaluation of the series leads to

$$N = \frac{1}{12} (n(n+1)(2n+1)) - \frac{1}{12} (s(s+1)(2s+1)) \tag{A.2}$$

with

$$s = n-r$$

and

$$N = \frac{1}{2} n^2r - \frac{1}{2} nr^2 + \frac{1}{6} r^3 + \text{terms of lower order} \tag{A.3}$$

It can be seen from Eq. (3.10) that the same number of operations is required three more times for the reduction of the mass matrix giving a total

$$OS = 4N$$

or

$$\begin{aligned} OS = 2n^2r - 2nr^2 + \frac{2}{3} r^3 + \\ \text{terms of lower order} \end{aligned} \tag{3.12}$$

Considering storage requirements, it is obvious that only $[K]$ and $[M]$ need to be kept in core, leading to a total of approximately $n^2$ storage locations.

<!-- page 242 -->

TABLE A.1  OPERATION COUNT AND STORAGE REQUIREMENT FOR BLOCK ELIMINATIONS

| Matrix Operation | Remarks | Operation Count | Storage Requirement |
|---|---|---|---|
| $[K_{22}] = [\tilde{L}][\tilde{L}]^T$ |  | $\frac{r^3} {6}$ | $[K],[\tilde{L}]$ |
| $[\tilde{L}][R] = [K_{21}]$ | FS* for $[R]$ | $\frac{r(r-1)(n-r)} {2}$ | $[K],[\tilde{L}]$ |
| $[R]^T[R]$ | Symmetric | $\frac{r(r-n)^2} {2}$ | $[K]$ |
| $[\tilde{L}]^T[Y] = [R]$ | BS for $[Y]$ | $\frac{r(r\ 1)(n-r)} {2}$ | $[K]$ |
| $[Z_1] = [M_{22}][Y]$ |  | $r^2(n-r)$ | $[K],[M],[Z_1]$ |
| $[Z_2] = [M_{21}]-[Z_1]$ |  |  | $[K],[M],[Z_2]$ |
| $[Y^T][Z_2]$ | Symmetric | $\frac{r(r-n)^2} {2}$ | $[K],[M],[Z_2]$ |
| $[M_{12}][Y]$ | Symmetric | $\frac{r(n-r)^2} {2}$ | $[K],[M]$ |
|  | TOTAL | OB | $\underbrace{[K],[M]}_{n^2}, \underbrace{[Z_2]}_{+ r(n-r)}$ |
| * FS Forward substitution |  |  |  |
| BS Backward substitution |  |  |  |
