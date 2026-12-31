v {xschem version=3.4.7 file_version=1.3
* ldo_erramp_cmos5l -- error amplifier for ldo_core_cmos5l, with the gate
* driver and the compensation (issue #27, spec row 14;
* sim/ldo-cmos5l-pvt-sweep/ROW14.md).
* 1.2 V reference, 3.3 V (HV) devices only. Same seven pins as before.
*
*   Minp/Minn + Mn1..Mn4, Mp3, Mp4: single-stage mirror OTA, INP -> X
*       non-inverting. The 6:1 diodes set its transconductance to 1/6 of the
*       input pair's.
*   Mbuf, biased by Mfbias and Mad: PMOS source follower from X to the pass
*       gate OUT.
*   XCc - Rz - Mz from X to VDD: the only compensation branch.
*   Msns, Msn1, Msn2, Mcl, Mzd: a copy of the load current sets Mz's gate (Z),
*       so the zero's resistance falls as the load rises, and Mad raises the
*       follower's current. Mcl keeps Z about one NMOS threshold above VSS,
*       so no gate sees the whole rail.
*   Mdis: holds X at VDD when EN is low, which turns the follower off.
}
G {}
K {}
V {}
S {}
E {}
C {sg13cmos5l_pr/sg13_hv_pmos.sym} 200 200 0 0 {name=Mb0 model=sg13_hv_pmos w=5u l=2u ng=1 m=1}
N 220 170 220 110 {}
C {lab_pin.sym} 220 110 0 0 {name=l1 lab=VDD}
N 220 230 220 290 {}
C {lab_pin.sym} 220 290 0 0 {name=l2 lab=IBIAS}
N 180 200 140 200 {}
C {lab_pin.sym} 140 200 0 0 {name=l3 lab=IBIAS}
N 220 200 270 200 {}
C {lab_pin.sym} 270 200 0 0 {name=l4 lab=VDD}
C {sg13cmos5l_pr/sg13_hv_pmos.sym} 500 200 0 0 {name=Mtail model=sg13_hv_pmos w=5u l=2u ng=1 m=2}
N 520 170 520 110 {}
C {lab_pin.sym} 520 110 0 0 {name=l5 lab=VDD}
N 520 230 520 290 {}
C {lab_pin.sym} 520 290 0 0 {name=l6 lab=TAIL}
N 480 200 440 200 {}
C {lab_pin.sym} 440 200 0 0 {name=l7 lab=IBIAS}
N 520 200 570 200 {}
C {lab_pin.sym} 570 200 0 0 {name=l8 lab=VDD}
C {sg13cmos5l_pr/sg13_hv_pmos.sym} 800 200 0 0 {name=Minp model=sg13_hv_pmos w=20u l=1u ng=1 m=1}
N 820 170 820 110 {}
C {lab_pin.sym} 820 110 0 0 {name=l9 lab=TAIL}
N 820 230 820 290 {}
C {lab_pin.sym} 820 290 0 0 {name=l10 lab=NSNK}
N 780 200 740 200 {}
C {lab_pin.sym} 740 200 0 0 {name=l11 lab=INP}
N 820 200 870 200 {}
C {lab_pin.sym} 870 200 0 0 {name=l12 lab=TAIL}
C {sg13cmos5l_pr/sg13_hv_pmos.sym} 1100 200 0 0 {name=Minn model=sg13_hv_pmos w=20u l=1u ng=1 m=1}
N 1120 170 1120 110 {}
C {lab_pin.sym} 1120 110 0 0 {name=l13 lab=TAIL}
N 1120 230 1120 290 {}
C {lab_pin.sym} 1120 290 0 0 {name=l14 lab=NSRC}
N 1080 200 1040 200 {}
C {lab_pin.sym} 1040 200 0 0 {name=l15 lab=INN}
N 1120 200 1170 200 {}
C {lab_pin.sym} 1170 200 0 0 {name=l16 lab=TAIL}
C {sg13cmos5l_pr/sg13_hv_nmos.sym} 1400 200 0 0 {name=Mn1 model=sg13_hv_nmos w=5u l=2u ng=1 m=6}
N 1420 170 1420 110 {}
C {lab_pin.sym} 1420 110 0 0 {name=l17 lab=NSNK}
N 1420 230 1420 290 {}
C {lab_pin.sym} 1420 290 0 0 {name=l18 lab=VSS}
N 1380 200 1340 200 {}
C {lab_pin.sym} 1340 200 0 0 {name=l19 lab=NSNK}
N 1420 200 1470 200 {}
C {lab_pin.sym} 1470 200 0 0 {name=l20 lab=VSS}
C {sg13cmos5l_pr/sg13_hv_nmos.sym} 200 600 0 0 {name=Mn2 model=sg13_hv_nmos w=5u l=2u ng=1 m=6}
N 220 570 220 510 {}
C {lab_pin.sym} 220 510 0 0 {name=l21 lab=NSRC}
N 220 630 220 690 {}
C {lab_pin.sym} 220 690 0 0 {name=l22 lab=VSS}
N 180 600 140 600 {}
C {lab_pin.sym} 140 600 0 0 {name=l23 lab=NSRC}
N 220 600 270 600 {}
C {lab_pin.sym} 270 600 0 0 {name=l24 lab=VSS}
C {sg13cmos5l_pr/sg13_hv_nmos.sym} 500 600 0 0 {name=Mn3 model=sg13_hv_nmos w=5u l=2u ng=1 m=1}
N 520 570 520 510 {}
C {lab_pin.sym} 520 510 0 0 {name=l25 lab=MIR}
N 520 630 520 690 {}
C {lab_pin.sym} 520 690 0 0 {name=l26 lab=VSS}
N 480 600 440 600 {}
C {lab_pin.sym} 440 600 0 0 {name=l27 lab=NSRC}
N 520 600 570 600 {}
C {lab_pin.sym} 570 600 0 0 {name=l28 lab=VSS}
C {sg13cmos5l_pr/sg13_hv_nmos.sym} 800 600 0 0 {name=Mn4 model=sg13_hv_nmos w=5u l=2u ng=1 m=1}
N 820 570 820 510 {}
C {lab_pin.sym} 820 510 0 0 {name=l29 lab=X}
N 820 630 820 690 {}
C {lab_pin.sym} 820 690 0 0 {name=l30 lab=VSS}
N 780 600 740 600 {}
C {lab_pin.sym} 740 600 0 0 {name=l31 lab=NSNK}
N 820 600 870 600 {}
C {lab_pin.sym} 870 600 0 0 {name=l32 lab=VSS}
C {sg13cmos5l_pr/sg13_hv_pmos.sym} 1100 600 0 0 {name=Mp3 model=sg13_hv_pmos w=5u l=2u ng=1 m=1}
N 1120 570 1120 510 {}
C {lab_pin.sym} 1120 510 0 0 {name=l33 lab=VDD}
N 1120 630 1120 690 {}
C {lab_pin.sym} 1120 690 0 0 {name=l34 lab=MIR}
N 1080 600 1040 600 {}
C {lab_pin.sym} 1040 600 0 0 {name=l35 lab=MIR}
N 1120 600 1170 600 {}
C {lab_pin.sym} 1170 600 0 0 {name=l36 lab=VDD}
C {sg13cmos5l_pr/sg13_hv_pmos.sym} 1400 600 0 0 {name=Mp4 model=sg13_hv_pmos w=5u l=2u ng=1 m=1}
N 1420 570 1420 510 {}
C {lab_pin.sym} 1420 510 0 0 {name=l37 lab=VDD}
N 1420 630 1420 690 {}
C {lab_pin.sym} 1420 690 0 0 {name=l38 lab=X}
N 1380 600 1340 600 {}
C {lab_pin.sym} 1340 600 0 0 {name=l39 lab=MIR}
N 1420 600 1470 600 {}
C {lab_pin.sym} 1470 600 0 0 {name=l40 lab=VDD}
C {sg13cmos5l_pr/sg13_hv_pmos.sym} 200 1000 0 0 {name=Mfbias model=sg13_hv_pmos w=5u l=2u ng=1 m=4}
N 220 970 220 910 {}
C {lab_pin.sym} 220 910 0 0 {name=l41 lab=VDD}
N 220 1030 220 1090 {}
C {lab_pin.sym} 220 1090 0 0 {name=l42 lab=OUT}
N 180 1000 140 1000 {}
C {lab_pin.sym} 140 1000 0 0 {name=l43 lab=IBIAS}
N 220 1000 270 1000 {}
C {lab_pin.sym} 270 1000 0 0 {name=l44 lab=VDD}
C {sg13cmos5l_pr/sg13_hv_pmos.sym} 500 1000 0 0 {name=Mbuf model=sg13_hv_pmos w=40u l=0.5u ng=1 m=1}
N 520 970 520 910 {}
C {lab_pin.sym} 520 910 0 0 {name=l45 lab=OUT}
N 520 1030 520 1090 {}
C {lab_pin.sym} 520 1090 0 0 {name=l46 lab=VSS}
N 480 1000 440 1000 {}
C {lab_pin.sym} 440 1000 0 0 {name=l47 lab=X}
N 520 1000 570 1000 {}
C {lab_pin.sym} 570 1000 0 0 {name=l48 lab=OUT}
C {sg13cmos5l_pr/sg13_hv_pmos.sym} 800 1000 0 0 {name=Msns model=sg13_hv_pmos w=0.5u l=0.5u ng=1 m=1}
N 820 970 820 910 {}
C {lab_pin.sym} 820 910 0 0 {name=l49 lab=VDD}
N 820 1030 820 1090 {}
C {lab_pin.sym} 820 1090 0 0 {name=l50 lab=S}
N 780 1000 740 1000 {}
C {lab_pin.sym} 740 1000 0 0 {name=l51 lab=OUT}
N 820 1000 870 1000 {}
C {lab_pin.sym} 870 1000 0 0 {name=l52 lab=VDD}
C {sg13cmos5l_pr/sg13_hv_nmos.sym} 1100 1000 0 0 {name=Msn1 model=sg13_hv_nmos w=2u l=2u ng=1 m=9}
N 1120 970 1120 910 {}
C {lab_pin.sym} 1120 910 0 0 {name=l53 lab=S}
N 1120 1030 1120 1090 {}
C {lab_pin.sym} 1120 1090 0 0 {name=l54 lab=CL}
N 1080 1000 1040 1000 {}
C {lab_pin.sym} 1040 1000 0 0 {name=l55 lab=S}
N 1120 1000 1170 1000 {}
C {lab_pin.sym} 1170 1000 0 0 {name=l56 lab=VSS}
C {sg13cmos5l_pr/sg13_hv_nmos.sym} 1400 1000 0 0 {name=Msn2 model=sg13_hv_nmos w=2u l=2u ng=1 m=2}
N 1420 970 1420 910 {}
C {lab_pin.sym} 1420 910 0 0 {name=l57 lab=Z}
N 1420 1030 1420 1090 {}
C {lab_pin.sym} 1420 1090 0 0 {name=l58 lab=CL}
N 1380 1000 1340 1000 {}
C {lab_pin.sym} 1340 1000 0 0 {name=l59 lab=S}
N 1420 1000 1470 1000 {}
C {lab_pin.sym} 1470 1000 0 0 {name=l60 lab=VSS}
C {sg13cmos5l_pr/sg13_hv_nmos.sym} 200 1400 0 0 {name=Mcl model=sg13_hv_nmos w=2u l=2u ng=1 m=1}
N 220 1370 220 1310 {}
C {lab_pin.sym} 220 1310 0 0 {name=l61 lab=CL}
N 220 1430 220 1490 {}
C {lab_pin.sym} 220 1490 0 0 {name=l62 lab=VSS}
N 180 1400 140 1400 {}
C {lab_pin.sym} 140 1400 0 0 {name=l63 lab=CL}
N 220 1400 270 1400 {}
C {lab_pin.sym} 270 1400 0 0 {name=l64 lab=VSS}
C {sg13cmos5l_pr/sg13_hv_pmos.sym} 500 1400 0 0 {name=Mzd model=sg13_hv_pmos w=1u l=40u ng=1 m=1}
N 520 1370 520 1310 {}
C {lab_pin.sym} 520 1310 0 0 {name=l65 lab=VDD}
N 520 1430 520 1490 {}
C {lab_pin.sym} 520 1490 0 0 {name=l66 lab=Z}
N 480 1400 440 1400 {}
C {lab_pin.sym} 440 1400 0 0 {name=l67 lab=Z}
N 520 1400 570 1400 {}
C {lab_pin.sym} 570 1400 0 0 {name=l68 lab=VDD}
C {sg13cmos5l_pr/sg13_hv_pmos.sym} 800 1400 0 0 {name=Mz model=sg13_hv_pmos w=1u l=40u ng=1 m=1}
N 820 1370 820 1310 {}
C {lab_pin.sym} 820 1310 0 0 {name=l69 lab=VDD}
N 820 1430 820 1490 {}
C {lab_pin.sym} 820 1490 0 0 {name=l70 lab=YM}
N 780 1400 740 1400 {}
C {lab_pin.sym} 740 1400 0 0 {name=l71 lab=Z}
N 820 1400 870 1400 {}
C {lab_pin.sym} 870 1400 0 0 {name=l72 lab=VDD}
C {sg13cmos5l_pr/sg13_hv_pmos.sym} 1100 1400 0 0 {name=Mad model=sg13_hv_pmos w=12u l=40u ng=1 m=1}
N 1120 1370 1120 1310 {}
C {lab_pin.sym} 1120 1310 0 0 {name=l73 lab=VDD}
N 1120 1430 1120 1490 {}
C {lab_pin.sym} 1120 1490 0 0 {name=l74 lab=OUT}
N 1080 1400 1040 1400 {}
C {lab_pin.sym} 1040 1400 0 0 {name=l75 lab=Z}
N 1120 1400 1170 1400 {}
C {lab_pin.sym} 1170 1400 0 0 {name=l76 lab=VDD}
C {sg13cmos5l_pr/sg13_hv_pmos.sym} 1400 1400 0 0 {name=Mdis model=sg13_hv_pmos w=1u l=1u ng=1 m=1}
N 1420 1370 1420 1310 {}
C {lab_pin.sym} 1420 1310 0 0 {name=l77 lab=VDD}
N 1420 1430 1420 1490 {}
C {lab_pin.sym} 1420 1490 0 0 {name=l78 lab=X}
N 1380 1400 1340 1400 {}
C {lab_pin.sym} 1340 1400 0 0 {name=l79 lab=EN}
N 1420 1400 1470 1400 {}
C {lab_pin.sym} 1470 1400 0 0 {name=l80 lab=VDD}
C {sg13cmos5l_pr/cap_cmomi.sym} 200 1800 0 0 {name=Cc model=cap_cmomi w=170e-6 l=29e-6 mmin=1 mmax=4 feed=double subblock=0 m=3 mm_ok=1}
N 200 1770 200 1710 {}
C {lab_pin.sym} 200 1710 0 0 {name=l81 lab=X}
N 200 1830 200 1890 {}
C {lab_pin.sym} 200 1890 0 0 {name=l82 lab=Y}
C {sg13cmos5l_pr/rhigh.sym} 500 1800 0 0 {name=Rz model=rhigh body=VSS w=1e-6 l=10e-6 b=8 m=1}
N 500 1770 500 1710 {}
C {lab_pin.sym} 500 1710 0 0 {name=l83 lab=Y}
N 500 1830 500 1890 {}
C {lab_pin.sym} 500 1890 0 0 {name=l84 lab=YM}
C {ipin.sym} -400 100 0 0 {name=p1 lab=INP}
C {ipin.sym} -400 200 0 0 {name=p2 lab=INN}
C {opin.sym} -400 300 0 0 {name=p3 lab=OUT}
C {iopin.sym} -400 400 0 0 {name=p4 lab=VDD}
C {iopin.sym} -400 500 0 0 {name=p5 lab=VSS}
C {iopin.sym} -400 600 0 0 {name=p6 lab=IBIAS}
C {ipin.sym} -400 700 0 0 {name=p7 lab=EN}
