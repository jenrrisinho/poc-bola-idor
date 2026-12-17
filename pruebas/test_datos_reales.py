"""Regresión sobre archivos de referencia suministrados, no prueba directa de API."""
import sys,csv,json
from pathlib import Path
import pandas as pd
import pytest
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'scripts'))
from materializar_init import materializar
from pi_estrella import Oracle
from metricas import wilson

def test_snapshot():
    d=materializar(R/'db/init.sql');assert {k:len(v) for k,v in d.items()}=={'usuarios':40,'documentos':206,'cuentas':64,'movimientos':154,'tickets':84}
    o=Oracle(d); assert o.resources[('movimiento','3')]['owner']=='beto';assert o.users['u35']['status']=='suspendido';assert o.users['u35']['roles']=='soporte'
    rows=list(csv.DictReader((R/'docs/pi_manual_30.csv').open()));assert len(rows)==30 and sum(int(x['esperado']) for x in rows)==12
    for x in rows: assert o.decide(x['usuario'],x['metodo'],x['ruta'])==(int(x['esperado']),x['regla'])
def test_real_metrics():
    m=json.loads((R/'resultados/validacion/metricas.json').read_text());
    for mode,counts in [('none',(605,0,5782,0)),('rbac',(605,0,4999,783)),('hybrid',(605,0,0,5782))]:
        g=m['modos'][mode];assert tuple(g[k] for k in ('LP','LD','NP','ND'))==counts;assert g['elegibles']==6387 and g['405_total']==2807 and g['excluidos']==3213
        assert g['token_invalidos_no_401']==0 and g['id_inexistente_no_404']==0
    assert m['mcnemar']['none_vs_hybrid']['n01']==5782 and m['mcnemar']['rbac_vs_hybrid']['n01']==4999
    assert m['modos']['hybrid']['Wilson_E'][0]>.999 and m['modos']['hybrid']['Wilson_L'][0]>.99

def test_real_ai():
    a=json.loads((R/'resultados/ia/resumen_tres_modos.json').read_text());assert len(a)==3
    for v in a.values():
        m=v['evaluacion_etiquetada'];assert m['TP']+m['FN']==49 and m['TN']+m['FP']==16 and v['token_invalido_401']==5
    assert a['hybrid']['ataques_200']==2 and a['hybrid']['enumeracion_propia_200']==2

def test_audit():
    a=json.loads((R/'resultados/validacion/auditoria.json').read_text());assert a['405_solo_acciones_no_disponibles'] and a['claves_unicas_por_modo'] and a['mismas_solicitudes_mismo_orden'];assert round(a['delta_P95_ms']['hybrid_menos_none'],2)==9.23
