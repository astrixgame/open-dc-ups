"""Rev D (180 W continuous + 16 W 12VSB) hand calculations. Same method as calc.py (LM5175 datasheet sec. 9.2)."""
import math
pi=math.pi
Vo=12; Io=(180+16)/12; F=200e3; L=6.8e-6; Rs=2.5e-3; Risns=2.5e-3; ACS=5; gm=1.27e-3; RFB1=20e3; RFB2=280e3
Cout=700e-6
def rc1(fbw,D): return pi*fbw/gm*((RFB1+RFB2)/RFB1)*(ACS*Rs*Cout)/(1-D)**2
print("Io = %.1f A (180 W main + 16 W 12VSB)"%Io)
res=[]
for Vmin in (12,11,10.2):
    D=max(0,1-Vmin/Vo); Rout=Vo/Io
    fp=2/(2*pi*Rout*Cout); frhp=Rout*(1-D)**2/(2*pi*L) if D>0 else float('inf')
    fbw=min(frhp/3,F/20,3e3); R=rc1(fbw,D); Cc=1/(2*pi*1.5*fp*R)
    res.append((Vmin,R,Cc)); print("Vin=%4.1f D=%.3f fp=%4.0f fRHP=%6.0f fbw=%4.0f -> Rc1=%5.0f Cc1=%5.1f nF"%(Vmin,D,fp,frhp,fbw,R,Cc*1e9))
for Cs in (330e-12,470e-12,680e-12):
    def vcomp_buck(Vin):
        D=Vo/Vin; return 1.6-ACS*Rs*Vo*(1-D)/(2*L*F)-(2e-6*(Vin-Vo)-6e-6)*(1-D)/(Cs*F)
    def vcomp_boost(Vin,I):
        D=1-Vin/Vo; return 1.6+ACS*Rs*(I*Vo/Vin+Vin*D/(2*L*F))+(2e-6*(Vo-Vin)+5e-6)*D/(Cs*F)
    print("CSLOPE %3.0f pF: COMP buck no-load @42V %.2f V (>0.3), boost full-load @10.2V %.2f V (<3)"%(Cs*1e12,vcomp_buck(42),vcomp_boost(10.2,Io*1.2)))
print("dead-beat CSLOPE (buck) = %.0f pF"%(2e-6*L/(Rs*ACS)*1e12))
for Vin in (40,32,24,12.5):
    D=min(1,Vo/Vin); dI=(Vin-Vo)*D/(L*F); print("Vin=%4.1f: dIL=%.1fA Ipk=%.1fA (Isat 28A)"%(Vin,dI,Io+dI/2))
print("buck valley limit %.1f/%.1f/%.1f A min/typ/max; boost peak min %.1f A"%(53.2e-3/Rs,76e-3/Rs,98e-3/Rs,119e-3/Rs))
print("ISNS CC %.1f/%.1f/%.1f A (43/50/57 mV / %.1f mR)"%(43e-3/Risns/1.01,50e-3/Risns,57e-3/Risns*1.01,Risns*1e3))
for Vin in (12,21,24,28,32,40): print("Iin @%2dV, eta 0.93: %.1f A"%(Vin,Io*Vo/Vin/0.93))
print("F1 0456030 continuous (75%%, -10%% at 60C): %.1f A"%(30*0.75*0.9))
print("R40 loss (worst, D~0.5) %.2f W, R42 loss %.2f W"%(Io**2*Rs*0.6,Io**2*Risns))
# Q80 with R80=R81=100k
Vg=Vo*0.5; Rg=100e3; Ig=(Vo-2)/Rg-2/Rg; print("Q80 Vgs=%.1f V; slew %.2f V/ms -> ramp %.0f ms; inrush 2 mF %.1f A; Rds(4.5V)<2.5mR -> %.2f W at 15 A"%(Vg,Ig/100e-9/1e3,12/(Ig/100e-9)*1e3,2e-3*Ig/100e-9,15**2*2.5e-3))
# UVLO
R60=249e3
for R61 in (34.8e3,30.1e3):
    on=1.23*(1+R60/R61)-1.5e-6*R60; print("R61=%.1fk: UVLO on %.2f V, off %.2f V"%(R61/1e3,on,on-3.5e-6*R60))
for R21 in (165e3,160e3): print("input crowbar R21=%dk trip %.1f V"%(R21/1e3,2.495*(1+R21/10e3)))
# inductor CYA1265-6R8M 15 A Irms (40C rise)
print("L1 rise est @%.1fA: %.0f C, @140W(%.1fA): %.0f C"%(Io,40*(Io/15)**2,(140+16)/12,40*((140+16)/12/15)**2))
