"""Seguimiento de tendencia (Ichimoku 4 h, momentum, medias) en 13 monedas: robustez, cartera y financiación. Uso: python3 tendencia.py carpeta_datos_largo"""
import sys,json,numpy as np
sys.path.insert(0,'.');D=sys.argv[1] if len(sys.argv)>1 else 'datos_largo'
import examen_catalogo as X, catalogo as CAT, estrategias as E
from catalogo import rmax,rmin,prev,cu,cd,sma,ema
X.D=D
ALL=X.MAJ+X.CTRL;Y=X.Y
def ichi(s):
    def f(k):
        h,l,c=k["h"],k["l"],k["c"];a,b,d=int(9*s),int(26*s),int(52*s);tk=(rmax(h,a)+rmin(l,a))/2;kj=(rmax(h,b)+rmin(l,b))/2
        sa=prev((tk+kj)/2,b);sb=prev((rmax(h,d)+rmin(l,d))/2,b);return cu(tk,kj)&(c>np.fmax(sa,sb)),cd(tk,kj)&(c<np.fmin(sa,sb))
    return f
def tsm(days): return lambda k:(cu(k["c"]/prev(k["c"],days*k["bpd"])-1,np.zeros(len(k["c"]))),cd(k["c"]/prev(k["c"],days*k["bpd"])-1,np.zeros(len(k["c"]))))
def smx(a,b): return lambda k:(cu(sma(k["c"],a),sma(k["c"],b)),cd(sma(k["c"],a),sma(k["c"],b)))
K={c:X.load(c,240) for c in ALL};AT={c:E.atr(K[c]) for c in ALL}
def trades(fn,slm=2.5,coins=ALL):
    out={}
    for c in coins:
        k=K[c];L,S=fn(k);s=np.zeros(len(k["c"]),np.int64);s[np.nan_to_num(L).astype(bool)]=1;s[np.nan_to_num(S).astype(bool)]=-1
        ti,r=X.sim_opp(k["h"],k["l"],k["c"],AT[c],s,slm)
        # también la fecha de salida para la cartera
        ex=[]
        for i in ti:
            d=s[i];e=k["c"][i];sl=AT[c][i]*slm;j=i+1
            while j<len(k["c"]):
                if (d>0 and k["l"][j]<=e-sl) or (d<0 and k["h"][j]>=e+sl) or s[j]==-d: break
                j+=1
            ex.append(k["t"][min(j,len(k["c"])-1)])
        out[c]=list(zip(k["t"][ti],ex,r))
    return out
def summ(lab,tr):
    maj=[x for c in X.MAJ for x in tr[c]];ctl=[x for c in X.CTRL for x in tr[c]]
    f=lambda L:[np.mean([r for t,_,r in L if Y[i]<=t<Y[i+1]]) for i in range(4)]
    print(f"  {lab:<34} grandes {np.mean([r for *_,r in maj]):+.2f} años "+" ".join(f"{y:+.2f}" for y in f(maj))+f" | control {np.mean([r for *_,r in ctl]):+.2f} años "+" ".join(f"{y:+.2f}" for y in f(ctl))+f" ({sum(1 for c in X.CTRL if np.mean([r for *_,r in tr[c]])>0)}/10)")
print("Robustez (ajustes ×0,7 / ×1 / ×1,4 y stop 2 / 2,5 / 3,5 ATR):")
for s in (0.7,1,1.4): summ(f"Ichimoku periodos ×{s}",trades(ichi(s)))
for sl in (2,3.5): summ(f"Ichimoku stop {sl} ATR",trades(ichi(1),sl))
for d in (10,14,20): summ(f"Momentum {d} días",trades(tsm(d)))
for a,b in ((14,35),(20,50),(28,70)): summ(f"Medias {a}/{b}",trades(smx(a,b)))
def cartera(tr_list,risk,maxpos):
    ev=sorted([(t,ex,r,c) for tr in tr_list for c in tr for (t,ex,r) in tr[c]])
    bal=100.;pk=100.;dd=0;open_=[];hist=[];busy={}
    for t,ex,r,c in ev:
        open_=[x for x in open_ if x[0]>t]
        for x in [x for x in open_ if False]:pass
        if busy.get(c,0)>t or len(open_)>=maxpos: continue
        open_.append((ex,c));busy[c]=ex
        hist.append((ex,r))
    hist.sort();n=0
    for ex,r in hist: bal*=1+risk*r;pk=max(pk,bal);dd=min(dd,bal/pk-1);n+=1
    ys=[]
    for i in range(4):
        b0=100.;b1=100.
        for ex,r in hist:
            if ex<Y[i]: b0*=1+risk*r
            if ex<Y[i+1]: b1*=1+risk*r
        ys.append(b1/b0-1)
    return n,bal,dd,ys
print("\nCartera Ichimoku 4 h en las 13 monedas (una operación por moneda, máximo de operaciones abiertas a la vez):")
tr=trades(ichi(1))
for risk in (0.01,0.02,0.03):
    for mp in (3,5,13):
        n,bal,dd,ys=cartera([tr],risk,mp);print(f"  riesgo {risk*100:.0f} % · máx {mp:>2} abiertas: {n} ops ({n/4.1/52:.1f}/sem) · 100 € → {bal:9.0f} € · años "+" ".join(f"{y*100:+5.0f}%" for y in ys)+f" · peor bache {dd*100:.0f} %")
print()
d=[(ex-t)/86400e3 for c in tr for (t,ex,r) in tr[c]];print(f"Duración media de una operación Ichimoku: {np.mean(d):.1f} días (mediana {np.median(d):.1f})")
# financiación aproximada: cobro/pago medio por hora de cada perpetuo en el último año
import urllib.request
fr={}
for c in ALL:
    s="PF_XBTUSD" if c=="BTC" else f"PF_{c}USD"
    try: r=json.load(urllib.request.urlopen(f"https://futures.kraken.com/derivatives/api/v4/historicalfundingrates?symbol={s}",timeout=30))["rates"];fr[c]=np.mean([x["relativeFundingRate"] for x in r])
    except Exception as e: fr[c]=0.0
print("Financiación media anual (largos pagan si es +): "+", ".join(f"{c} {fr[c]*24*365*100:+.0f}%" for c in ALL))
adj=[]
for c in tr:
    k=K[c];idx={t:i for i,t in enumerate(k["t"])}
    for (t,ex,r) in tr[c]:
        i=idx[t];d_=1 if True else 0
        # dirección: buscamos la señal
        L,S=ichi(1)(k);d_=1 if L[i] else -1
        sl=AT[c][i]*2.5/k["c"][i];days=(ex-t)/86400e3;cost=fr[c]*24*days*d_
        adj.append((c,t,r-cost/sl))
maj=[r for c,t,r in adj if c in X.MAJ];ctl=[r for c,t,r in adj if c in X.CTRL]
print(f"Con financiación: grandes {np.mean(maj):+.2f} · control {np.mean(ctl):+.2f} por operación")
