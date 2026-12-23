"""Odd-mode half-domain electrostatic estimate for symmetric edge-coupled microstrips. Dimensions in mm."""
import numpy as np
def solve(w,g,side=.8,n=1,box=7):
 def grid(bounds,counts):
  return np.concatenate([np.linspace(a,b,n*k,endpoint=False) for a,b,k in zip(bounds,bounds[1:],counts)]+[[bounds[-1]]])
 a=g/2;b=a+w;c=b+side
 x=grid([0,a,b,c,c+1.5,box],[11,28,21,12,10])
 y=grid([0,.35,.51,.545,.71,1.51,3,box],[10,10,3,10,12,10,10])
 dx=np.diff(x);dy=np.diff(y)
 X,Y=np.meshgrid(x,y)
 strip=(X>=a)&(X<=b)&(Y>=.51)&(Y<=.545)
 free=(X>0)&(X<box)&(Y>0)&(Y<box)&~strip&~((X>=c)&(Y>=.51)&(Y<=.545))
 def C(er):
  e=np.where(y[:-1]<.51,er,1.)
  hx=(np.r_[0,dy*e]+np.r_[dy*e,0])[:,None]/2/dx
  hy=e[:,None]/dy[:,None]*(np.r_[0,dx]+np.r_[dx,0])/2
  def op(u):
   fx=hx*np.diff(u,axis=1);fy=hy*np.diff(u,axis=0)
   z=np.zeros_like(u);z[:,:-1]-=fx;z[:,1:]+=fx;z[:-1,:]-=fy;z[1:,:]+=fy
   return z
  diag=np.ones_like(X)
  diag[1:-1,1:-1]=hx[1:-1,1:]+hx[1:-1,:-1]+hy[1:,1:-1]+hy[:-1,1:-1]
  u=strip.astype(float);r=-op(u)*free;d=r/diag;rho=(r*d).sum()
  for i in range(2500):
   M=op(d)*free;alpha=rho/(M*d).sum();u+=alpha*d;r-=alpha*M
   z=r/diag;s=(r*z).sum()
   if s<1e-14:break
   d=z+(s/rho)*d;rho=s
  return op(u)[strip].sum()
 air=C(1);sub=C(3.48)
 return 2*376.7303/(air*sub)**.5,sub/air

if __name__=='__main__':
 for n in (1,2,3):
  z,e=solve(.87,.60,side=.80,n=n,box=10)
  print(f'mesh {n}: Zdiff = {z:.2f} ohm, effective permittivity = {e:.4f}')
