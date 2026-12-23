"""¿Stop de K más ajustado? Rejilla de stops 1,5-3,5 ATR para Ichimoku 4 h en 13 monedas, con deslizamiento extra en la salida por stop y cartera a precio de cierre.
Uso: python3 k_stop.py carpeta_datos_largo"""
import sys,numpy as np
sys.argv=[sys.argv[0],sys.argv[1] if len(sys.argv)>1 else 'datos_largo']
import io,contextlib
with contextlib.redirect_stdout(io.StringIO()):
    import tendencia as T   # reutiliza velas, ATR, señales y la cartera (se calla su informe)
X=T.X;Y=T.Y;K=T.K;AT=T.AT;ALL=T.ALL
def sim(c,slm,slip):
    k=K[c];L,S=T.ichi(1)(k);s=np.zeros(len(k["c"]),np.int64);s[np.nan_to_num(L).astype(bool)]=1;s[np.nan_to_num(S).astype(bool)]=-1
    h,l,cl,A,t=k["h"],k["l"],k["c"],AT[c],k["t"];n=len(cl);out=[];free=0
    for i in range(300,n-1):
        d=s[i]
        if d==0 or i<free: continue
        e=cl[i];sl=A[i]*slm;xf=0.0005;j=i+1;res=np.nan;stp=False
        while j<n:
            if (d>0 and l[j]<=e-sl) or (d<0 and h[j]>=e+sl):
                # si la vela abre ya más allá del stop, se sale a la apertura (hueco)
                o=k["o"][j];px=min(o,e-sl) if d>0 else max(o,e+sl);res=(px-e)*d;xf=0.0007+slip;stp=True;break
            if s[j]==-d: res=(cl[j]-e)*d;break
            j+=1
        if np.isnan(res): j=n-1;res=(cl[j]-e)*d
        out.append((t[i],t[min(j,n-1)],(res/e-0.0002-xf)/(sl/e),stp));free=j+1
    return out
def line(lab,tr):
    maj=[x for c in X.MAJ for x in tr[c]];ctl=[x for c in X.CTRL for x in tr[c]]
    yr=lambda L:[np.mean([x[2] for x in L if Y[i]<=x[0]<Y[i+1]]) for i in range(4)]
    stp=np.mean([x[3] for c in tr for x in tr[c]])
    return (f"  {lab:<10} grandes {np.mean([x[2] for x in maj]):+.2f} ["+" ".join(f"{v:+.2f}" for v in yr(maj))+f"] control {np.mean([x[2] for x in ctl]):+.2f} ["+" ".join(f"{v:+.2f}" for v in yr(ctl))+f"] ({sum(1 for c in X.CTRL if np.mean([x[2] for x in tr[c]])>0)}/10) · {sum(len(tr[c]) for c in tr)} ops · stop {stp*100:.0f} %")
STOPS=(1.5,1.75,2,2.25,2.5,3,3.5)
R={}
for slip in (0,0.001,0.002):
    print(f"\nDeslizamiento extra al saltar el stop: {slip*100:.1f} % (con hueco de apertura)")
    for sm in STOPS:
        tr={c:sim(c,sm,slip) for c in ALL};R[(sm,slip)]=tr;print(line(f"stop {sm}",tr))
print("\nCartera (riesgo 2 % por operación, interés compuesto al cerrar; una por moneda):")
for slip in (0,0.002):
    for mp in (5,13):
        for sm in STOPS:
            tr={c:[(a,b,r) for a,b,r,_ in R[(sm,slip)][c]] for c in ALL}
            n,bal,dd,ys=T.cartera([tr],0.02,mp)
            print(f"  desl. {slip*100:.1f} % · máx {mp:>2} · stop {sm:<4}: {n} ops · 100 € → {bal:10.0f} € · años "+" ".join(f"{y*100:+5.0f}%" for y in ys)+f" · bache {dd*100:.0f} %")
# misma cantidad arriesgada en euros: un stop más corto con el mismo % de riesgo es una posición más grande
print("\nApalancamiento medio necesario por operación (tamaño = riesgo / distancia del stop), riesgo 2 %:")
for sm in (2,2.5):
    lev=[0.02/(AT[c][i]*sm/K[c]["c"][i]) for c in ALL for i in range(300,len(K[c]["c"]),50) if AT[c][i]>0]
    print(f"  stop {sm}: mediana ×{np.median(lev):.2f}, percentil 95 ×{np.percentile(lev,95):.2f}")
# moneda a moneda: ¿en cuántas gana 2 a 2,5?
w=sum(1 for c in ALL if np.mean([x[2] for x in R[(2,0.001)][c]])>np.mean([x[2] for x in R[(2.5,0.001)][c]]))
print(f"\nMonedas donde stop 2 supera a 2,5 (desl. 0,1 %): {w}/13")
