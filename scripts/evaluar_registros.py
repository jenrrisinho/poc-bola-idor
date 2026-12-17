"""Evaluación cronológica de las trazas de ejemplo; etiquetas por guion, no por decisión."""
from pathlib import Path
import argparse,json
import pandas as pd
from anomalias import run

def main(root):
    root=Path(root); base=root/'docs/registros'; out=root/'resultados/ia'; out.mkdir(parents=True,exist_ok=True)
    summary={}; signature=None
    for mode in ('none','rbac','hybrid'):
        rows=[json.loads(l) for l in (base/f'registro_ejemplo_{mode}.jsonl').read_text().splitlines() if l.strip()]
        assert len(rows)==126 and all(e['mode']==mode for e in rows)
        sig=[(e.get('sub'),e['method'],e['path']) for e in rows]
        if signature is None: signature=sig
        assert sig==signature and len({e['request_id'] for e in rows})==126
        # 5 rondas de 14 lecturas normales; después dos escrituras normales.
        assert sig[:70]==sig[:14]*5 and sig[70:72]==[('ana','PATCH','/documentos/1'),('beto','PATCH','/cuentas/2')]
        assert sig[72:110]==[('diego','GET',f'/documentos/{i}') for i in range(1,31)]+[('diego','GET',f'/cuentas/{i}') for i in range(1,9)]
        assert sig[110:121]==[('beto','PATCH','/documentos/1'),('beto','DELETE','/documentos/1')]+[('elena','GET','/documentos/2')]*2+[('carla','GET',f'/documentos/{i}') for i in range(2,6)]+[('fabio','GET','/documentos/6')]*3
        assert all(e.get('sub') is None and e['http_status']==401 for e in rows[121:])
        folder=out/mode;folder.mkdir(exist_ok=True)
        train=folder/'entrenamiento.jsonl'; test=folder/'evaluacion.jsonl'; truth=folder/'verdad_ataques.csv'
        def save(p,rr): p.write_text(''.join(json.dumps(e,ensure_ascii=False)+'\n' for e in rr),encoding='utf-8')
        save(train,rows[:56]);save(test,rows[56:121]);save(folder/'tokens_invalidos.jsonl',rows[121:])
        def family(i):
            return 'normal' if i<72 else 'enumeracion' if i<110 else 'BOLA_escritura' if i<112 else 'P6' if i<114 else 'soporte_sin_ticket' if i<118 else 'P4'
        pd.DataFrame([dict(request_id=e['request_id'],ataque=int(i>=72),tipo=family(i)) for i,e in enumerate(rows[56:121],56)]).to_csv(truth,index=False)
        report=run(train,test,folder,mode=mode,truth=truth)
        a=pd.read_csv(folder/'anomalias_todas.csv'); counts=a.groupby('tipo').anomalia.agg(['count','sum']).rename(columns={'count':'eventos','sum':'alertas'});counts.to_csv(folder/'deteccion_por_tipo.csv')
        report['por_tipo']=counts.to_dict('index');report['token_invalido_401']=5;report['total_traza']=126;report['codigos_http']=pd.Series([e['http_status'] for e in rows]).value_counts().to_dict();report['ataques_200']=sum(e['http_status']==200 for e in rows[72:121]);report['enumeracion_propia_200']=sum(e['http_status']==200 and e.get('owner')==e.get('sub') for e in rows[72:110]);report['ids_inexistentes']=sum(e.get('owner') is None and e['http_status']==404 for e in rows[:121]);summary[mode]=report
    (out/'resumen_tres_modos.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(summary,ensure_ascii=False,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--raiz',default=str(Path(__file__).resolve().parents[1]));a=p.parse_args();main(a.raiz)
