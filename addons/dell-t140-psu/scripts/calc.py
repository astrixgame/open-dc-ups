import math
pi=math.pi
Vo=12; Io=12; F=200e3; L=6.8e-6; Rs=4.0e-3; ACS=5; gm=1.27e-3; RFB1=20e3; RFB2=280e3; Cs=330e-12
# sanity: reproduce TI example (Rc1=9.49k, Cc1=27.9n)
def rc1(fbw,Rs,Cout,D): return pi*fbw/gm*((RFB1+RFB2)/RFB1)*(ACS*Rs*Cout)/(1-D)**2
print("TI example check Rc1 = %.0f ohm (datasheet 9490)"%(pi*4000/gm*15*(5*8e-3*400e-6)/0.25))
Cout=700e-6   # 2x330u elec + 4x22u X7R derated
for Vmin in (12,10,9.5):
    D=1-Vmin/Vo; Rout=Vo/Io
    fp=2/(2*pi*Rout*Cout); frhp=Rout*(1-D)**2/(2*pi*L)
    fbw=min(frhp/3,F/20,3e3); fz=1.5*fp
    R=rc1(fbw,Rs,Cout,D); Cc=1/(2*pi*fz*R)
    print("Vin_min=%4.1f  D=%.3f  fp1=%4.0fHz fRHP=%5.0fHz  fbw=%4.0f  -> Rc1=%5.0f ohm Cc1=%5.1f nF"%(Vmin,D,fp,frhp,fbw,R,Cc*1e9))
# COMP window checks (eq 7,9; signs per TI example consistency)
def vcomp_buck(Vin):
    D=Vo/Vin; return 1.6-ACS*Rs*Vo*(1-D)/(2*L*F)-(2e-6*(Vin-Vo)-6e-6)*(1-D)/(Cs*F)
def vcomp_boost(Vin,I):
    D=1-Vin/Vo; return 1.6+ACS*Rs*(I*Vo/Vin+Vin*D/(2*L*F))+(2e-6*(Vo-Vin)+5e-6)*D/(Cs*F)
print("COMP buck no-load @40V: %.2f V (>0.3 needed)"%vcomp_buck(40))
for v in (12,10,9.5): print("COMP boost full-load @%.1fV: %.2f V (<3 needed)"%(v,vcomp_boost(v,Io)))
print("dead-beat CSLOPE = %.0f pF ; chosen %.0f pF"%(2e-6*L/(Rs*ACS)*1e12,Cs*1e12))
# inductor ripple/peak
for Vin in (40,24):
    D=Vo/Vin; dI=(Vin-Vo)*D/(L*F); print("Vin=%d: dIL=%.1fA (%.0f%%) Ipk=%.1fA"%(Vin,dI,100*dI/Io,Io+dI/2))
print("boost Iin @10V = %.1f A, @12V = %.1f A"%(Io*Vo/10/0.9,Io*Vo/12/0.9))
# current limits
print("buck valley limit %.1f-%.1f A, boost peak min %.1f A; ISNS CC @50mV/3.4mR = %.1f A"%(53.2e-3/Rs,98e-3/Rs,119e-3/Rs,50e-3/3.5e-3))
# FET losses (BSC040N08NS5 ~ Rds 6 mohm hot @7.5V gate, tr+tf 25..40ns)
for trf in (25e-9,40e-9):
    R=6e-3; Vin=40; D=Vo/Vin
    QH1=D*Io**2*R+0.5*Vin*Io*trf*F; QL1=(1-D)*Io**2*R+0.8*Io*2*50e-9*F; QH2=Io**2*R
    print("tr+tf=%dns @40V,12A: QH1 %.2fW QL1 %.2fW QH2 %.2fW  total %.1fW (+L,Rs ~1.5W) -> eff ~%.1f%%"%(trf*1e9,QH1,QL1,QH2,QH1+QL1+QH2,100*144/(144+QH1+QL1+QH2+1.5)))
# power-ok delay
for Vt in (2.0,2.5,3.0): print("PWR_OK delay Vt+=%.1f: %.0f ms"%(Vt,330e3*1e-6*math.log(5/(5-Vt))*1e3))
# P-FET soft start
Cgd=100e-9; Rg=47e3; Ig=9/Rg; print("Q80 slew %.2f V/ms -> 12V ramp %.1f ms; inrush into 2mF = %.1f A"%(Ig/Cgd/1e3,12/(Ig/Cgd)*1e3,2e-3*Ig/Cgd))
