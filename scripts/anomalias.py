"""Isolation Forest: alertas explicables por comportamiento, nunca autoriza ni bloquea."""
import argparse, json, math, hashlib
from collections import defaultdict, deque
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

FEATURES=['solicitudes_60s','recursos_distintos_60s','ajenos_distintos_60s','denegaciones_60s','cruces_org_60s','escrituras_60s','inexistentes_60s','es_ajeno','cruce_org','escritura','sin_ticket_soporte','suspendido']

def read(path,mode):
    rows=[]
    for n,line in enumerate(Path(path).read_text(encoding='utf-8-sig').splitlines(),1):
        if not line.strip(): continue
        e=json.loads(line)
        if e.get('mode')!=mode: continue
        required={'ts','request_id','sub','roles','user_org','user_status','method','resource_type','resource_id','owner','resource_org','ticket_open','http_status'}
        if not required<=e.keys(): raise ValueError(f'{path}:{n}: faltan {required-e.keys()}')
        if not e['sub'] or not e['request_id']: raise ValueError(f'{path}:{n}: falta identidad/ID de evento; tokens inválidos se analizan aparte')
        if not isinstance(e['ticket_open'],bool) or not isinstance(e['roles'],list): raise ValueError(f'{path}:{n}: tipos de atributos incorrectos')
        e['time']=pd.to_datetime(e['ts'],utc=True,errors='raise'); rows.append(e)
    if not rows: raise ValueError(f'No hay eventos del modo {mode} en {path}')
    if len({e['request_id'] for e in rows})!=len(rows): raise ValueError('request_id duplicado')
    return sorted(rows,key=lambda e:e['time'])

def features(rows,window=60):
    history=defaultdict(deque); out=[]
    for e in rows:
        h=history[e['sub']]; t=e['time']; cutoff=t-pd.Timedelta(seconds=window)
        while h and h[0][0]<cutoff: h.popleft()
        rid=(e['resource_type'],str(e['resource_id'])); foreign=bool(e['owner'] is not None and str(e['owner'])!=str(e['sub'])); cross=bool(e['user_org'] and e['resource_org'] and e['user_org']!=e['resource_org']); write=e['method'] in ('PATCH','DELETE'); denied=e['http_status'] in (403,404); nonexistent=e['owner'] is None and e['http_status']==404
        h.append((t,rid,foreign,cross,write,denied,nonexistent))
        vals=[len(h),len({x[1] for x in h}),len({x[1] for x in h if x[2]}),sum(x[5] for x in h),sum(x[3] for x in h),sum(x[4] for x in h),sum(x[6] for x in h),int(foreign),int(cross),int(write),int('soporte' in e['roles'] and not e['ticket_open'] and foreign),int(e['user_status']=='suspendido')]
        out.append(dict(request_id=e['request_id'],ts=e['ts'],sub=e['sub'],**dict(zip(FEATURES,vals))))
    return pd.DataFrame(out)

def recommendation(r):
    hints=[]
    if r.cruces_org_60s: hints.append('Revisar aislamiento entre organizaciones (P6).')
    if r.ajenos_distintos_60s>1: hints.append('Revisar posible enumeración BOLA y propiedad (P1/P2).')
    if r.sin_ticket_soporte: hints.append('Verificar ticket y alcance de soporte (P3/R1).')
    if r.suspendido: hints.append('Verificar suspensión y revocación (P4).')
    if r.escrituras_60s: hints.append('Revisar modificaciones, estado y permiso (P2/P5).')
    if r.inexistentes_60s: hints.append('Revisar enumeración de identificadores inexistentes.')
    return ' '.join(hints) or 'Revisar volumen y contexto del usuario; no bloquear automáticamente.'

def run(train_path,test_path,out,mode='hybrid',contamination=.05,truth=None,synthetic=False):
    if not 0<contamination<=.5: raise ValueError('contamination fuera de (0,0.5]')
    train=read(train_path,mode); test=read(test_path,mode)
    if len(train)<20: raise ValueError('Se requieren al menos 20 eventos de entrenamiento (mínimo operativo, no garantía estadística)')
    if {e['request_id'] for e in train}&{e['request_id'] for e in test}: raise ValueError('Fuga: IDs de entrenamiento y prueba coinciden')
    if train[-1]['time']>=test[0]['time']: raise ValueError('Separar cronológicamente entrenamiento y prueba sin solapamiento')
    tr=features(train); te=features(train+test).iloc[len(train):].reset_index(drop=True)  # solo historial anterior, sin mirar el futuro
    model=IsolationForest(n_estimators=200,max_samples='auto',contamination=contamination,random_state=42,n_jobs=1)
    model.fit(tr[FEATURES]); te['score_anomalia']=-model.decision_function(te[FEATURES]); te['anomalia']=(model.predict(te[FEATURES])==-1).astype(int)
    te['recomendacion']=[recommendation(r) if r.anomalia else '' for r in te.itertuples()]
    report={'origen':'SINTÉTICO — NO EVIDENCIA' if synthetic else 'Registros suministrados','modo':mode,'entrenamiento':len(tr),'evaluacion':len(te),'alertas':int(te.anomalia.sum()),'contamination':contamination,'ventana_s':60,'features':FEATURES,'semilla':42,'train_sha256':hashlib.sha256(Path(train_path).read_bytes()).hexdigest(),'test_sha256':hashlib.sha256(Path(test_path).read_bytes()).hexdigest(),'evaluacion_etiquetada':None}
    if truth:
        g=pd.read_csv(truth,dtype={'request_id':str},keep_default_na=False)
        if set(g.columns)<{'request_id','ataque'} or not {'request_id','ataque'}<=set(g.columns): raise ValueError('Verdad de terreno: request_id,ataque')
        g.ataque=pd.to_numeric(g.ataque,errors='raise')
        if g.request_id.duplicated().any() or not set(g.ataque)<={0,1} or set(g.request_id)!=set(te.request_id): raise ValueError('Etiquetas deben cubrir exactamente todos los eventos de prueba; 0/1')
        te=te.merge(g,on='request_id',validate='one_to_one'); y=te.ataque; p=te.anomalia
        TP=int(((y==1)&(p==1)).sum()); FP=int(((y==0)&(p==1)).sum()); TN=int(((y==0)&(p==0)).sum()); FN=int(((y==1)&(p==0)).sum()); div=lambda a,b:a/b if b else None
        report['evaluacion_etiquetada']=dict(TP=TP,FP=FP,TN=TN,FN=FN,precision=div(TP,TP+FP),recall=div(TP,TP+FN),F1=div(2*TP,2*TP+FP+FN),FPR=div(FP,FP+TN))
    out=Path(out); out.mkdir(parents=True,exist_ok=True); te.to_csv(out/'anomalias_todas.csv',index=False); te[te.anomalia.eq(1)].sort_values('score_anomalia',ascending=False).to_csv(out/'alertas.csv',index=False); (out/'resumen_ia.json').write_text(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf-8'); return report

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--entrenamiento',required=True); p.add_argument('--evaluacion',required=True); p.add_argument('--salida',required=True); p.add_argument('--modo',default='hybrid',choices=['none','rbac','hybrid']); p.add_argument('--contamination',type=float,default=.05); p.add_argument('--verdad'); p.add_argument('--sintetico',action='store_true'); a=p.parse_args(); print(json.dumps(run(a.entrenamiento,a.evaluacion,a.salida,a.modo,a.contamination,a.verdad,a.sintetico),indent=2,ensure_ascii=False))
if __name__=='__main__': main()
