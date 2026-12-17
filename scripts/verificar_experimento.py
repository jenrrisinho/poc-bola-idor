"""Auditoría de protocolo, cobertura y latencia de los archivos entregados."""
import argparse, hashlib, json, re, math
from pathlib import Path
import pandas as pd
from pi_estrella import Oracle, load_data, ROUTES, ACTIONS, SUPPORTED

def audit(root):
    root=Path(root); out=root/'resultados'; data=load_data(out/'datos_normalizados.json'); oracle=Oracle(data)
    d=pd.read_csv(out/'medicion_etiquetada.csv',keep_default_na=False)
    keys=['usuario','metodo','ruta','grupo']; modes=['none','rbac','hybrid']; base=d[d.modo=='none'].reset_index(drop=True)
    for mode in modes:
        g=d[d.modo==mode].reset_index(drop=True); assert len(g)==9600 and g[keys].equals(base[keys]); assert not g[keys].duplicated().any()
        for row in g.itertuples():
            col,rid=row.ruta.strip('/').split('/'); supported=ACTIONS[row.metodo] in SUPPORTED[ROUTES[col]]
            assert (row.obtenido==405)==(not supported), f'405 inesperado: {row}'
    strata={}; counts=[]
    for scope,sub in [('muestra',base[base.grupo=='muestra']),('elegibles',base[(base.grupo=='muestra') & base.obtenido.isin([200,403,404])])]:
        owner_ticket=0
        for row in sub.itertuples():
            col,rid=row.ruta.strip('/').split('/'); t=ROUTES[col]; r=oracle.resources[(t,rid)]; ticket_target=('cuenta',str(r['cuenta_id'])) if t=='movimiento' else (t,rid)
            owner_ticket+=int(row.usuario==r['owner'] or (row.usuario,*ticket_target) in oracle.tickets)
        strata[scope]={'n':len(sub),'dueno_o_ticket_abierto':owner_ticket,'proporcion':owner_ticket/len(sub)}
    g=d[(d.grupo=='muestra')&d.obtenido.isin([200,403,404])].copy()
    g['correcta']=g.esperado.eq(g.obtenido.eq(200).astype(int)); g.groupby(['modo','regla','esperado','obtenido','correcta']).size().rename('cantidad').reset_index().to_csv(out/'validacion/desglose_reglas.csv',index=False)
    # Cobertura: inspección declarada en reporte, y 36 resultados dinámicos 401. No se inspecciona API/Rego.
    c=(out/'cobertura.txt').read_text(); matches=re.findall(r'^\s*(none|rbac|hybrid)\s+(GET|PATCH|DELETE)\s+(/\S+)\s+(sin token|token basura)\s+->\s+401 ok\s*$',c,re.M)
    pairs={(m,r) for m,r in [('GET','/documentos/1'),('PATCH','/documentos/1'),('DELETE','/documentos/1'),('GET','/cuentas/1'),('PATCH','/cuentas/1'),('GET','/movimientos/1')]}
    assert set(matches)=={(mode,method,path,tok) for mode in modes for method,path in pairs for tok in ['sin token','token basura']} and len(matches)==36
    assert 'Cauth estática = 6/6 = 100%' in c
    # Latencia: conjunto independiente de 2 000 operaciones permitidas por modo.
    lat=pd.read_csv(out/'latencia.csv'); assert set(lat.modo)==set(modes) and lat.obtenido.eq(200).all()
    assert lat.latencia_ms.map(math.isfinite).all() and lat.latencia_ms.ge(0).all()
    results={}
    for mode in modes:
        s=lat[lat.modo==mode]; assert len(s)==2000 and sorted(s.i)==list(range(2000));v=s.latencia_ms
        results[mode]={'n':len(v),'media':float(v.mean()),'P50':float(v.quantile(.50)),'P95':float(v.quantile(.95)),'P99':float(v.quantile(.99))}
    # Comprueba mismas rutas para mismo índice, independiente del orden de ejecución.
    assert lat.pivot(index='i',columns='modo',values='ruta').nunique(axis=1).eq(1).all()
    deltas={f'{a}_menos_{b}':results[a]['P95']-results[b]['P95'] for a,b in [('hybrid','none'),('rbac','none'),('hybrid','rbac')]}
    assert round(deltas['hybrid_menos_none'],2)==9.23
    report={'poblacion':{k:len(v) for k,v in data.items()},'organizaciones':sorted({u['org'] for u in data['usuarios']}),'estratos_observados':strata,'mismas_solicitudes_mismo_orden':True,'claves_unicas_por_modo':True,'405_solo_acciones_no_disponibles':True,'cobertura_estatica_reportada':'6/6','prueba_dinamica_401':'36/36','latencia':results,'delta_P95_ms':deltas,'sha256':{str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [root/'db/init.sql',out/'medicion.csv',out/'medicion_resumen.txt',out/'latencia.csv',out/'latencia_resumen.txt',out/'cobertura.txt',*(root/'docs/registros').glob('*')]}}
    (out/'validacion/auditoria.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8');pd.DataFrame(results).T.to_csv(out/'validacion/latencia_recalculada.csv',index_label='modo');print(json.dumps(report,indent=2,ensure_ascii=False));return report
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--raiz',default=str(Path(__file__).resolve().parents[1]));a=p.parse_args();audit(a.raiz)
