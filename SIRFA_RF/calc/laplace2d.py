# Verificacao independente: Laplace 2D (diferencas finitas) para a microstrip, Z0 = 1/(c*sqrt(C*C0))
import numpy as np,scipy.sparse as sp,scipy.sparse.linalg as la,sys
def solve(W,er=2.94,h=.76,t=.035,d=.0175,box=16.0,top=8.0):
    nx=int(box/d)//2*2+1;ny=int((h+top)/d)+1;x=(np.arange(nx)-nx//2)*d;y=np.arange(ny)*d
    def C(eps_r):
        ep=np.ones((ny,nx));ep[y<h-1e-9,:]=eps_r
        fixed=np.zeros((ny,nx),bool);V=np.zeros((ny,nx))
        fixed[0,:]=True;fixed[-1,:]=True;fixed[:,0]=True;fixed[:,-1]=True
        s=(abs(x)<=W/2+1e-9)[None,:]&((y>=h-1e-9)&(y<=h+t+1e-9))[:,None];fixed|=s;V[s]=1
        idx=-np.ones((ny,nx),int);free=~fixed;idx[free]=np.arange(free.sum())
        r,c,v=[],[],[];b=np.zeros(free.sum())
        J,I=np.nonzero(free)
        def em(j1,i1,j2,i2): return (ep[min(j1,j2),:][min(i1,i2)] if False else None)
        # permitividade nas faces: media das celulas; usa eps da linha de baixo para faces verticais abaixo de h
        for dj,di in((1,0),(-1,0),(0,1),(0,-1)):
            jn,in_=J+dj,I+di
            if dj==0: e=0.5*(ep[J,I]+ep[np.clip(J-1,0,None),I])
            else: e=ep[np.minimum(J,jn),I]
            k=idx[J,I];kn=idx[jn,in_]
            r+=list(k);c+=list(k);v+=list(e)
            m=kn>=0;r+=list(k[m]);c+=list(kn[m]);v+=list(-e[m])
            np.add.at(b,k[~m],e[~m]*V[jn[~m],in_[~m]])
        A=sp.csr_matrix((v,(r,c)),shape=(free.sum(),free.sum()));V[free]=la.spsolve(A.tocsc(),b)
        Ex=np.diff(V,axis=1);Ey=np.diff(V,axis=0);epx=0.5*(ep[:,1:]+ep[:,:-1]);epy=ep[:-1,:]
        return (np.sum(epx*Ex**2)+np.sum(epy*Ey**2))  # energia ~ C/eps0 (adimensional)
    c1,c0=C(er),C(1.0);Z=1/(299792458*8.854e-12*np.sqrt(c1*c0));return Z,c1/c0
for W in map(float,sys.argv[1:]): print(W,[round(v,2) for v in solve(W)])
