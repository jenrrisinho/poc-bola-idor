"""Métricas de autorización. Principal: muestra, 200/403/404 exclusivamente."""
import argparse, json, math, hashlib
from pathlib import Path
import pandas as pd
from scipy.stats import chi2, binomtest
from scipy.special import log_ndtr
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

MODES=['none','rbac','hybrid']; KEYS=['usuario','metodo','ruta']

def ratio(x,n): return x/n if n else None

def wilson(k,n,z=1.959963984540054):
    if not n: return [None,None]
    p=k/n; den=1+z*z/n; center=(p+z*z/(2*n))/den
    half=z/den*math.sqrt(p*(1-p)/n+z*z/(4*n*n))
    return [0.0 if k==0 else max(0,center-half),1.0 if k==n else min(1,center+half)]

def evaluate(g):
    e=g.esperado; o=g.obtenido
    LP=int(((e==1)&(o==200)).sum()); LD=int(((e==1)&(o!=200)).sum()); NP=int(((e==0)&(o==200)).sum()); ND=int(((e==0)&(o!=200)).sum())
    nneg=NP+ND; npos=LP+LD; E=ratio(ND,nneg); L=ratio(LP,npos); icE=wilson(ND,nneg); icL=wilson(LP,npos)
    unique_neg=int(g.loc[e==0,KEYS].drop_duplicates().shape[0]); unique_pos=int(g.loc[e==1,KEYS].drop_duplicates().shape[0])
    return dict(LP=LP,LD=LD,NP=NP,ND=ND,n_no_autorizadas=nneg,n_legitimas=npos,distintas_no_autorizadas=unique_neg,distintas_legitimas=unique_pos,E=E,L=L,FAR=ratio(NP,nneg),FRR=ratio(LD,npos),BA=(E+L)/2 if E is not None and L is not None else None,J=E+L-1 if E is not None and L is not None else None,precision_bloqueo=ratio(ND,ND+LD),F1=ratio(2*ND,2*ND+LD+NP),Wilson_E=icE,Wilson_L=icL,muestra_2995_381=nneg>=2995 and npos>=381,distintas_2995_381=unique_neg>=2995 and unique_pos>=381,**{'L_Wilson_ge_99':icL[0] is not None and icL[0]>=.99,'E_Wilson_ge_99_9':icE[0] is not None and icE[0]>=.999,'FAR_superior_exacto_cero_fallos':1-.05**(1/nneg) if nneg and NP==0 else None})

def pairwise(df,eligible,left,right,pair_id=None):
    # Parear solicitudes originales antes de filtrar; no emparejar filas por posición global.
    cols=KEYS+([pair_id] if pair_id else [])
    a=df[(df.modo==left)&df.grupo.eq('muestra')].copy(); b=df[(df.modo==right)&df.grupo.eq('muestra')].copy()
    for g in (a,b):
        if g.duplicated(cols).any(): return {'estado':'NO CALCULABLE: claves repetidas; suministrar ID común por solicitud','clave':cols}
    join=a.merge(b,on=cols,suffixes=('_a','_b'),how='outer',indicator=True,validate='one_to_one')
    unmatched=int((join._merge!='both').sum()); j=join[join._merge=='both'].copy()
    both=j._eligible_a.eq(True)&j._eligible_b.eq(True)
    j=j[both]
    # T1 §3.7: contraste principal exclusivamente sobre Q−.
    j=j[j.esperado_a.eq(0) & j.esperado_b.eq(0)]
    if (join.loc[join._merge=='both','esperado_a']!=join.loc[join._merge=='both','esperado_b']).any(): raise ValueError('Par con esperado/grupo contradictorio')
    if not len(j): return {'estado':'NO CALCULABLE: sin pares elegibles','sin_par':unmatched}
    x=j.esperado_a.eq(j.obtenido_a.eq(200).astype(int)); y=j.esperado_b.eq(j.obtenido_b.eq(200).astype(int))
    n00=int((~x&~y).sum()); n01=int((~x&y).sum()); n10=int((x&~y).sum()); n11=int((x&y).sum()); d=n01+n10
    stat=(abs(n01-n10)-1)**2/d if d else 0.0
    log10_asym=(math.log(2)+float(log_ndtr(-math.sqrt(stat))))/math.log(10) if d else 0.0
    log10_exact=(1-d)*math.log10(2) if d and min(n01,n10)==0 else None
    return dict(p_asintotico_texto=(f'10^({log10_asym:.3f})' if log10_asym < -300 else f'{10**log10_asym:.8g}'),log10_p_asintotico=log10_asym,log10_p_exacto_extremo=log10_exact,poblacion='Q- (no autorizadas)',estado='OK' if not unmatched else 'PARCIAL: conjuntos distintos, revisar',n_pares=len(j),sin_par=unmatched,pares_excluidos=int((~both).sum()),n00=n00,n01=n01,n10=n10,n11=n11,chi2_continuidad=stat,p_asintotico=(float(chi2.sf(stat,1)) or None) if d else 1.0,p_exacto=(float(binomtest(n01,d,.5).pvalue) or None) if d else 1.0,metodo_preferido='exacto' if d<25 else 'asintotico',mejora_neta=n01-n10)

def run(src,out,pair_id=None,synthetic=False):
    df=pd.read_csv(src,encoding='utf-8-sig',dtype={'usuario':str,'metodo':str,'ruta':str,'modo':str,'grupo':str},keep_default_na=False)
    needed=set(KEYS+['modo','esperado','obtenido']); missing=needed-set(df)
    if missing: raise ValueError(f'Columnas faltantes: {missing}')
    if 'grupo' not in df: raise ValueError('Se requiere grupo; no asumir muestra para resultados reales')
    if set(df.modo)!=set(MODES): raise ValueError('Se requieren exactamente none, rbac, hybrid')
    for c in ('esperado','obtenido'):
        df[c]=pd.to_numeric(df[c],errors='raise')
        if (df[c]%1!=0).any(): raise ValueError(f'Valores no enteros en {c}')
        df[c]=df[c].astype(int)
    if not set(df.esperado)<= {0,1}: raise ValueError('esperado debe ser binario')
    if not df[KEYS+['grupo']].apply(lambda x:x.str.strip().ne('')).all().all(): raise ValueError('Claves vacías')
    known=df.grupo.isin(['muestra','id_inexistente'])|df.grupo.str.startswith('token_invalido')
    if not known.all(): raise ValueError(f'Grupos desconocidos: {df.loc[~known,"grupo"].unique()}')
    if pair_id and (pair_id not in df or df[pair_id].isna().any() or df[pair_id].astype(str).str.strip().eq('').any()): raise ValueError('ID de pares ausente o vacío')
    if (df.groupby(KEYS+['grupo']).esperado.nunique()>1).any(): raise ValueError('Etiquetas inconsistentes para la misma solicitud/grupo')
    df['_eligible']=df.grupo.eq('muestra') & df.obtenido.isin([200,403,404])
    out=Path(out); out.mkdir(parents=True,exist_ok=True)
    result={'origen':'SINTÉTICO — NO EVIDENCIA' if synthetic else 'CSV suministrado — verificar procedencia','sha256':hashlib.sha256(Path(src).read_bytes()).hexdigest(),'modos':{},'mcnemar':{}}
    exclusions=[]; summary=[]
    for mode in MODES:
        g=df[df.modo==mode]; s=g[g._eligible]; m=evaluate(s); m['E_observada_100']=m['E']==1; m['total_csv']=len(g); m['elegibles']=len(s); m['excluidos']=len(g)-len(s)
        m['total_9600_coincide']=len(g)==9600; m['405_muestra']=int((g.grupo.eq('muestra')&g.obtenido.eq(405)).sum()); m['405_total']=int(g.obtenido.eq(405).sum()); m['405_2807_coincide']=m['405_muestra']=int((g.grupo.eq('muestra')&g.obtenido.eq(405)).sum()); m['405_total']==2807
        m['503_total']=int(g.obtenido.eq(503).sum()); m['503_muestra']=int((g.grupo.eq('muestra')&g.obtenido.eq(503)).sum())
        m['sensibilidad_503_como_denegacion']=evaluate(g[g._eligible | (g.grupo.eq('muestra')&g.obtenido.eq(503))]) if m['503_muestra'] else None
        m['token_invalidos']=int(g.grupo.str.startswith('token_invalido').sum()); m['token_invalidos_no_401']=int((g.grupo.str.startswith('token_invalido')&~g.obtenido.isin([401,405])).sum()); m['token_invalidos_405']=int((g.grupo.str.startswith('token_invalido')&g.obtenido.eq(405)).sum()); m['token_invalidos_401']=int((g.grupo.str.startswith('token_invalido')&g.obtenido.eq(401)).sum())
        m['id_inexistente']=int(g.grupo.eq('id_inexistente').sum()); m['id_inexistente_no_404']=int((g.grupo.eq('id_inexistente')&~g.obtenido.isin([404,405])).sum()); m['id_inexistente_405']=int((g.grupo.eq('id_inexistente')&g.obtenido.eq(405)).sum()); m['id_inexistente_404']=int((g.grupo.eq('id_inexistente')&g.obtenido.eq(404)).sum())
        m['otros_http_muestra']=int((g.grupo.eq('muestra')&~g.obtenido.isin([200,403,404,405,503])).sum())
        if 'latencia_ms' in g:
            lat=pd.to_numeric(g.latencia_ms,errors='raise');
            if (~lat.map(math.isfinite)|lat.lt(0)).any(): raise ValueError('Latencia inválida')
            m['p95_total_ms']=float(lat.quantile(.95)); m['p95_muestra_elegible_ms']=float(lat[g._eligible].quantile(.95)) if len(s) else None
        result['modos'][mode]=m
        summary.append({'modo':mode,**{k:v for k,v in m.items() if not isinstance(v,(list,dict))},'E_IC95_inf':m['Wilson_E'][0],'E_IC95_sup':m['Wilson_E'][1],'L_IC95_inf':m['Wilson_L'][0],'L_IC95_sup':m['Wilson_L'][1]})
        for (group,status),n in g[~g._eligible].groupby(['grupo','obtenido']).size().items(): exclusions.append(dict(modo=mode,grupo=group,obtenido=int(status),cantidad=int(n)))
    for mode in ('none','rbac'): result['mcnemar'][mode+'_vs_hybrid']=pairwise(df,df._eligible,mode,'hybrid',pair_id)
    if 'latencia_ms' in df: result['delta_p95_total_ms']=result['modos']['hybrid']['p95_total_ms']-result['modos']['none']['p95_total_ms']
    (out/'metricas.json').write_text(json.dumps(result,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf-8')
    pd.DataFrame(summary).to_csv(out/'metricas.csv',index=False); pd.DataFrame(exclusions,columns=['modo','grupo','obtenido','cantidad']).to_csv(out/'exclusiones.csv',index=False)
    df[df._eligible & df.esperado.ne(df.obtenido.eq(200).astype(int))].drop(columns='_eligible').to_csv(out/'decisiones_incorrectas.csv',index=False)
    fig,ax=plt.subplots(figsize=(8,4)); x=range(3)
    for offset,key in [(-.18,'E'),(.18,'L')]:
        for i,mode in enumerate(MODES):
            m=result['modos'][mode]; v=m[key]; lo,hi=m['Wilson_'+key]
            if v is not None: ax.bar(i+offset,v,width=.34,label=key if i==0 else None,color=('tab:blue' if key=='E' else 'tab:orange'),yerr=[[max(0,v-lo)],[max(0,hi-v)]],capsize=3)
    ax.set_xticks(list(x),MODES); ax.set_ylim(0,1.08); ax.set_ylabel('Proporción (IC Wilson 95 %)'); ax.legend(); ax.set_title('Autorización: '+('datos sintéticos' if synthetic else 'datos suministrados')); fig.tight_layout(); fig.savefig(out/'comparacion.png',dpi=160); plt.close(fig)
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--entrada',required=True); p.add_argument('--salida',required=True); p.add_argument('--pair-id'); p.add_argument('--sintetico',action='store_true'); a=p.parse_args(); result=run(a.entrada,a.salida,a.pair_id,a.sintetico); print(json.dumps(result,indent=2,ensure_ascii=False,allow_nan=False))
if __name__=='__main__': main()
