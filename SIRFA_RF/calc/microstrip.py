# Microstrip: Hammerstad-Jensen (static, with thickness) and Kirschning-Jansen (dispersion of eeff and Z0)
import math,sys
# Usage: python microstrip.py [process|rogers]
#  process: RO4350B 0.51 mm, process er 3.48, as in the stack-up of the PCB, line of 1.12 mm
#  rogers:  RO4350B 0.508 mm, design er 3.66 (Rogers RO4003C/RO4350B datasheet), line of 1.08 mm
SUB={'process':(3.48,0.51,0.035,0.0037,1.12),'rogers':(3.66,0.508,0.035,0.0037,1.08)}
ER,H,T,TD,W0=SUB[sys.argv[1] if len(sys.argv)>1 else 'process']
def static(W,er=ER,h=H,t=T):
    u=W/h
    if t>0:
        dW1=t/math.pi*math.log(1+4*math.e/(t/h*(1/math.tanh(math.sqrt(6.517*u)))**2))
        dWr=0.5*dW1*(1+1/math.cosh(math.sqrt(er-1)))
        u1=u+dW1/h; ur=u+dWr/h
    else: u1=ur=u
    def Z01(x):
        f=6+(2*math.pi-6)*math.exp(-(30.666/x)**0.7528);return 60*math.log(f/x+math.sqrt(1+4/x**2))
    def ee(x):
        a=1+math.log((x**4+(x/52)**2)/(x**4+0.432))/49+math.log(1+(x/18.1)**3)/18.7;b=0.564*((er-0.9)/(er+3))**0.053
        return (er+1)/2+(er-1)/2*(1+10/x)**(-a*b)
    e=ee(ur)*(Z01(u1)/Z01(ur))**2;Z=Z01(ur)/math.sqrt(ee(ur))
    return Z,e,ur*h
def disp(W,f,er=ER,h=H,t=T):
    Z0,e0,We=static(W,er,h,t);u=We/h;fn=f*h
    P1=0.27488+(0.6315+0.525/(1+0.0157*fn)**20)*u-0.065683*math.exp(-8.7513*u)
    P2=0.33622*(1-math.exp(-0.03442*er));P3=0.0363*math.exp(-4.6*u)*(1-math.exp(-(fn/38.7)**4.97));P4=1+2.751*(1-math.exp(-(er/15.916)**8))
    P=P1*P2*((0.1844+P3*P4)*fn)**1.5763;ef=er-(er-e0)/(1+P)
    R1=0.03891*er**1.4;R2=0.267*u**7;R3=4.766*math.exp(-3.228*u**0.641);R4=0.016+(0.0514*er)**4.524;R5=(fn/28.843)**12;R6=22.2*u**1.92
    R7=1.206-0.3144*math.exp(-R1)*(1-math.exp(-R2));R8=1+1.275*(1-math.exp(-0.004625*R3*er**1.674*(fn/18.365)**2.745))
    R9=5.086*R4*R5/(0.3838+0.386*R4)*math.exp(-R6)/(1+1.2992*R5)*(er-1)**6/(1+10*(er-1)**6)
    R10=0.00044*er**2.136+0.0184;R11=(fn/19.47)**6/(1+0.0962*(fn/19.47)**6);R12=1/(1+0.00245*u**2)
    R13=0.9408*ef**R8-0.9603;R14=(0.9408-R9)*e0**R8-0.9603;R15=0.707*R10*(fn/12.3)**1.097;R16=1+0.0503*er**2*R11*(1-math.exp(-(u/15)**6))
    R17=R7*(1-1.1241*R12/R16*math.exp(-0.026*fn**1.15656-R15))
    return Z0*(R13/R14)**R17,ef,Z0,e0
def loss(W,f,er=ER,h=H,td=TD,sig=5.8e7):
    Z,ef,_,_=disp(W,f);l0=300/f  # mm
    ad=27.3*er/(er-1)*(ef-1)/ef*td/l0*10    # dB/cm
    Rs=math.sqrt(math.pi*f*1e9*4e-7*math.pi/sig);ac=8.686*Rs/(Z*W*1e-3)/100   # dB/cm, approximation for W/h>1, without roughness
    return ad,ac
def width(Zt,f):
    lo,hi=0.1,4
    for _ in range(60):
        m=(lo+hi)/2;z=disp(m,f)[0] if f>0 else static(m)[0]
        lo,hi=(m,hi) if z>Zt else (lo,m)
    return m
if __name__=='__main__':
    print('W=%.2f static'%W0,[round(x,3) for x in static(W0)])
    for f in(0.625,4,8,12,16,24,32):
        Z,ef,Z0,e0=disp(W0,f);ad,ac=loss(W0,f);print('f %5.3f  Z %.2f  eeff %.3f  lambda_g %.2f mm  W50 %.3f  loss d %.3f c %.3f dB/cm'%(f,Z,ef,300/f/math.sqrt(ef),width(50,f),ad,ac))
    W=W0;print('transverse mode fc ~ %.1f GHz'%(300/(math.sqrt(ER)*(2*W+0.8*H))),' surface wave TM1 fc %.1f GHz'%(300/(4*H*math.sqrt(ER-1))))
    for W in [round(W0*k,3) for k in(0.9,0.95,1,1.05,1.1,1.15)]: print(W,[round(disp(W,f)[0],2) for f in(0.625,8,16,32)])
