C  Not part of the thesis. These routines stand in for what Appendix D
C  leaves out, so tools/run_listing.py can run the 1978 program:
C  a main program in place of SAP4, and the smallest element's
C  stiffness (ESTIF) and mass (ELMA). Every number is 64-bit.
C
C  Element: the 12-term non-conforming plate bending element of
C  Przemieniecki, Theory of Matrix Structural Analysis (1968),
C  sections 5.12 and 11.11. At each node: W, DW/DY, -DW/DX. Nodes run
C  counter-clockwise from the lower left corner.
C
C  The first input card says what to do. If it is 0, the next card
C  gives A, B, T, E, P and the density of one element, and the two
C  matrices of that element are written. If not, it is the element
C  control card of SAP4, and PANEL reads the cards after it. The last
C  card is for this program: the horizontal nodes, the level one and
C  two elements and the type of level four coupling, as on Card 1.
C  FORT.8 gets the stiffness, then the mass: upper triangle, by rows.
      PROGRAM STANDIN
      COMMON A(20000)
      COMMON /EM/ AA(4045)
      COMMON /ELPAR/ NPAR(14),NUMNP,MBAND,NELTYP,N1,N2,N3,N4,N5,MTOT,
     1               NEQ,MTOTEM
      COMMON /JUNK/ LEV1(15),NCOPL(15),NLEV1(15),DUM(60)
      COMMON /EXTRA/ MODEX
      DIMENSION S(78),B(78)
      OPEN(8,FILE='matrices.txt')
      READ(5,'(14I5)') NPAR
      IF(NPAR(1).NE.0) GO TO 100
      READ(5,*) XA,XB,T,E,P,RO
      CALL ESTIF(3,T,E,P,XA,XB,S)
      CALL ELMA(3,T,RO,XA,XB,B)
      WRITE(8,900) ((S(J*(J-1)/2+I),J=I,12),I=1,12)
      WRITE(8,900) ((B(J*(J-1)/2+I),J=I,12),I=1,12)
      STOP
  100 OPEN(1,FORM='UNFORMATTED',STATUS='SCRATCH')
      OPEN(2,FORM='UNFORMATTED',STATUS='SCRATCH')
      OPEN(12,FORM='UNFORMATTED',STATUS='SCRATCH')
      OPEN(13,FORM='UNFORMATTED',STATUS='SCRATCH')
      NUMNP=16
      MTOT=20000
      MTOTEM=4045
      MODEX=0
C  Where the arrays of PANEL start in AA: ID(16,6), X, Y, Z and T for
C  16 nodes each, then E, POI, WT and THI for one material.
      CALL PANEL(AA(1),AA(97),AA(113),AA(129),AA(145),AA(161),AA(162),
     1           AA(163),AA(164),NUMNP)
C  With the consistent mass PANEL returns without saying where its two
C  matrices are. ALLOC, asked again with the same numbers, says it:
C  at L100 and K100 after level four, at L5 and K5 after level two.
      READ(5,'(3I5)') NHN,NLV1,NCOP4
      CALL ALLOC(0,0,3,NHN,NLV1,LEV1,NLEV1,NLV1-1,NCOPL,NCOP4,
     1           L0,L1,L2,L3,L4,L5,L10,L20,L100,L200,
     2           K0,K1,K2,K3,K4,K5,K10,K20,K100,K200,
     3           M0,M1,M2,M3,M4,M5,M10,M20,M100,M200,
     4           0,NEND,NHALF,NHALFS,MMM)
      IF(NCOP4.EQ.0) L100=L5
      IF(NCOP4.EQ.0) K100=K5
      WRITE(8,900) (A(L100+I),I=0,1175)
      WRITE(8,900) (A(K100+I),I=0,1175)
  900 FORMAT(1P,E26.17E3)
      END

      SUBROUTINE SHAPES(R,S,A,B,F,FXX,FYY,FXY)
C  The 12 deflection shapes and their second derivatives at one point,
C  R and S from -1 to 1 across the element.
      DIMENSION F(12),FXX(12),FYY(12),FXY(12),SX(4),SY(4)
      DATA SX/-1.,1.,1.,-1./,SY/-1.,-1.,1.,1./
      DO 10 N=1,4
      P=R*SX(N)
      Q=S*SY(N)
      CY=B*SY(N)/16.
      CX=-A*SX(N)/16.
      I=3*N-2
      F(I)=(1.+P)*(1.+Q)*(2.+P+Q-P*P-Q*Q)/8.
      F(I+1)=CY*(1.+P)*(1.+Q)**2*(Q-1.)
      F(I+2)=CX*(1.+Q)*(1.+P)**2*(P-1.)
      FXX(I)=-6.*P*(1.+Q)/8.*4./A**2
      FXX(I+1)=0.
      FXX(I+2)=CX*(1.+Q)*(6.*P+2.)*4./A**2
      FYY(I)=-6.*Q*(1.+P)/8.*4./B**2
      FYY(I+1)=CY*(1.+P)*(6.*Q+2.)*4./B**2
      FYY(I+2)=0.
      G=SX(N)*SY(N)*4./(A*B)
      FXY(I)=G*(4.-3.*P*P-3.*Q*Q)/8.
      FXY(I+1)=G*CY*(3.*Q*Q+2.*Q-1.)
   10 FXY(I+2)=G*CX*(3.*P*P+2.*P-1.)
      END

      SUBROUTINE ESTIF(ND,T,E,P,A,B,S)
C  LVLO passes ND first; the stub printed in Appendix D leaves it out.
      DIMENSION S(78)
      CALL ELSUM(1,ND,E*T**3/(12.*(1.-P*P)),P,A,B,S)
      END

      SUBROUTINE ELMA(ND,T,W,A,BY,B)
      DIMENSION B(78)
      CALL ELSUM(2,ND,W*T,0.,A,BY,B)
      END

      SUBROUTINE ELSUM(KIND,ND,C,P,A,B,S)
C  C times the integral of the strain energy (KIND 1) or of the squared
C  deflection (KIND 2) over the element, by 4 by 4 Gauss points, which
C  is exact here. Upper triangle, column by column.
      DIMENSION S(78),X(4),W(4),F(12),FXX(12),FYY(12),FXY(12)
      IF(ND.NE.3) STOP 'ONLY PLATE BENDING, ND=3'
      X(3)=SQRT(3./7.-2./7.*SQRT(6./5.))
      X(4)=SQRT(3./7.+2./7.*SQRT(6./5.))
      X(2)=-X(3)
      X(1)=-X(4)
      W(2)=(18.+SQRT(30.))/36.
      W(1)=(18.-SQRT(30.))/36.
      W(3)=W(2)
      W(4)=W(1)
      DO 10 I=1,78
   10 S(I)=0.
      DO 20 K=1,4
      DO 20 L=1,4
      CALL SHAPES(X(K),X(L),A,B,F,FXX,FYY,FXY)
      H=C*W(K)*W(L)*A*B/4.
      DO 20 J=1,12
      DO 20 I=1,J
      IJ=J*(J-1)/2+I
      IF(KIND.EQ.2) S(IJ)=S(IJ)+H*F(I)*F(J)
   20 IF(KIND.EQ.1) S(IJ)=S(IJ)+H*(FXX(I)*FXX(J)+FYY(I)*FYY(J)
     1  +P*(FXX(I)*FYY(J)+FYY(I)*FXX(J))+2.*(1.-P)*FXY(I)*FXY(J))
      END

      SUBROUTINE TRIPS(CARD,LOW,LAST)
C  Called before every DO of the 1978 program. Some old compilers ran a
C  loop with nothing to do once; this one skips it. It names each one.
      CHARACTER*(*) CARD
      IF(LAST.LT.LOW) WRITE(0,*) 'EMPTY LOOP ',CARD
      END
