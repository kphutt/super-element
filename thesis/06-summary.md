<!-- page idx 245 -->

CHAPTER VI

SUMMARY AND CONCLUDING REMARKS

<!-- page 221 -->

# CHAPTER VI

## SUMMARY AND CONCLUDING REMARKS

A substructuring technique based on the finite element method has been developed. This technique results in the creation of a rectangular panel element which may be applied efficiently in linear dynamic analysis, particularly for structural shear wall problems involving large-panel construction. The procedure is formulated in terms of a computer subroutine and the present version may be directly attached to SAP4 [24] as a substructure option.

A review of general theory and various methods applied in dynamic substructuring forms the basis for the present development. The procedure of this study utilizes multilevel substructuring and employs a sequence of static condensations leaving only chosen boundary nodes. Suitable numerical algorithms are investigated and a growth scheme is developed which allows versatile boundary node arrangement as well as simple input instructions. Possible extensions and refinement for the scheme are also discussed. The following panel element matrices, relating to retained boundary nodes can be created:

(1) stiffness matrix ,

<!-- page 222 -->

(2) mass matrix, which may be consistent or, optionally, diagonally lumped and generated through consistent lumping,

(3) stress-displacement matrix which relates boundary degrees of freedom to evenly distributed stress points inside the substructure, thus allowing full stress recovery.

Several applications demonstrate the efficient and versatile applicability of the panel element and indicate also expected savings in computing time. The main focus, however, is on solution accuracy for different characteristics and corresponding representation of mass. For plate bending vibrations it is shown that homogeneous inertia properties must be expressed by a consistent substructure mass matrix, in order to model accurately the dynamic properties. However, if concentrated masses are present, a lumped substructure mass matrix is found to provide sufficiently accurate results. This situation is investigated for a 5-storey shear wall where floor mass intensity is varied. Full stress recovery within the substructure (for static loading) is also presented.

<!-- page 223 -->

The parametric investigation of a 12-storey precast panel structure with discrete connectors along the vertical joints presents an additional and detailed application. Response spectrum analyses for seismic loading, following a parametric scheme, are carried out. Uniform as well as changing stiffness properties along the height are considered and response is evaluated primarily in terms of connector forces. Results which demonstrate the expected magnitudes of response as functions of connector properties, together with estimated ductility requirements, are summarized in Section 5.5. The necessity of a non linear analysis in further investigations as well as the required basic steps is outlined in Section 5.4.7.

For future studies it is recommended to include slip in connections as well as closing and opening of joints in the non linear joint behaviour. It is also suggested to extend the analysis to include different horizontal joint characteristics.

Other aspects concerning layout or geometry of the structure should be considered; namely, introduction of panel heights over two or more storeys, as well as variation of connector locations.

Whereas the present study is limited to a single

<!-- page 224 -->

12-storey panel wall, future studies should include linked wall assemblies [70], where several panel walls are separated by openings and linked by beams or floor slabs. In addition, structural models should be extended to buildings of 20 and possibly more storeys.
