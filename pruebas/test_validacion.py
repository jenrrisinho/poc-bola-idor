import sys,csv,json,math
from pathlib import Path
import pandas as pd
import pytest
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT/'scripts'))
from pi_estrella import Oracle,load_data,label
from metricas import wilson,evaluate,run
from anomalias import run as ia
D=ROOT/'ejemplo_sintetico'
@pytest.fixture
def oracle(): return Oracle(load_data(D/'datos_SINTETICOS.json'))
def test_manual(oracle):
    rows=list(csv.DictReader((D/'pi_manual_SINTETICO.csv').open()))
    assert len(rows)==30 and sum(int(r['esperado']) for r in rows[:18])==7
    for r in rows: assert oracle.decide(r['usuario'],r['metodo'],r['ruta'])==(int(r['esperado']),r['regla'])
def test_fail_closed(oracle):
    assert oracle.decide('ana','GET','/documentos/1',False)==(0,'token_invalido')
    assert oracle.decide('ana','GET','/documentos/999')[0]==0
    assert oracle.decide('ana','DELETE','/cuentas/1')[0]==0
    with pytest.raises(ValueError): oracle.decide('ana','GET','/ruta_ignorada/1')
def test_wilson():
    assert wilson(381,381)[0]>=.99 and wilson(380,380)[0]<.99
    assert wilson(2995,2995)[0]<.999 and wilson(3838,3838)[0]>=.999
    assert wilson(0,0)==[None,None]
def test_confusion():
    df=pd.DataFrame(dict(esperado=[1]*7+[0]*11,obtenido=[200]*7+[200]*7+[403]*4,usuario=['u']*18,metodo=['GET']*18,ruta=[str(i) for i in range(18)]))
    r=evaluate(df); assert r['LP']==7 and r['NP']==7 and r['ND']==4 and r['LD']==0
    assert r['E']==pytest.approx(4/11) and r['BA']==pytest.approx(7.5/11) and r['F1']==pytest.approx(8/15)
def test_pipeline(tmp_path):
    csvpath=tmp_path/'etiquetado.csv'; label(load_data(D/'datos_SINTETICOS.json'),D/'medicion_SINTETICA.csv',csvpath); r=run(csvpath,tmp_path/'out',synthetic=True)
    assert r['modos']['hybrid']['E']==1 and r['modos']['hybrid']['L']==1
    assert r['modos']['hybrid']['elegibles']==30 and r['modos']['hybrid']['excluidos']==3
    assert r['mcnemar']['none_vs_hybrid']['n_pares']==19 and r['mcnemar']['none_vs_hybrid']['n10']==0
    assert not r['modos']['hybrid']['muestra_2995_381']
def test_ia(tmp_path):
    r=ia(D/'entrenamiento_SINTETICO.jsonl',D/'evaluacion_SINTETICA.jsonl',tmp_path,truth=D/'verdad_SINTETICA.csv',synthetic=True)
    m=r['evaluacion_etiquetada']; assert m['TP']+m['FN']==10 and m['FP']+m['TN']==30

def test_503_aparte_y_pares(tmp_path):
    p=tmp_path/'base.csv'; label(load_data(D/'datos_SINTETICOS.json'),D/'medicion_SINTETICA.csv',p)
    df=pd.read_csv(p); idx=df.index[(df.modo=='hybrid')&(df.grupo=='muestra')&(df.esperado==1)][0]; df.loc[idx,'obtenido']=503; df.to_csv(p,index=False)
    r=run(p,tmp_path/'out',synthetic=True); h=r['modos']['hybrid']
    assert h['503_muestra']==1 and h['elegibles']==29 and h['L']==1
    assert h['sensibilidad_503_como_denegacion']['LD']==1
    assert r['mcnemar']['none_vs_hybrid']['n_pares']==19

def test_duplicados_no_inventan_pares(tmp_path):
    p=tmp_path/'base.csv'; label(load_data(D/'datos_SINTETICOS.json'),D/'medicion_SINTETICA.csv',p)
    df=pd.read_csv(p); df=pd.concat([df,df.iloc[[0]]],ignore_index=True); df.to_csv(p,index=False)
    r=run(p,tmp_path/'out',synthetic=True)
    assert r['mcnemar']['none_vs_hybrid']['estado'].startswith('NO CALCULABLE')
