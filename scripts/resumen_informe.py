"""Genera tablas Markdown a partir de resultados calculados, sin estimaciones."""
import argparse,json
from pathlib import Path

def fmt(v): return 'N/D' if v is None else f'{v:.6f}' if isinstance(v,float) else str(v)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--metricas',required=True);p.add_argument('--ia');p.add_argument('--salida',required=True);a=p.parse_args(); d=json.loads(Path(a.metricas).read_text(encoding='utf-8')); lines=['# Resultados de validación', '', '**Origen:** '+d['origen'], '', 'SHA-256 CSV etiquetado: `'+d['sha256']+'`', '', '| Indicador | none | rbac | hybrid |','|---|---:|---:|---:|']
 for k in ['total_csv','elegibles','excluidos','LP','LD','NP','ND','n_no_autorizadas','n_legitimas','distintas_no_autorizadas','distintas_legitimas','E','L','FAR','FRR','BA','J','F1','Wilson_E','Wilson_L','405_total','503_total','token_invalidos','token_invalidos_no_401','id_inexistente','id_inexistente_no_404','otros_http_muestra','p95_total_ms','muestra_2995_381','L_Wilson_ge_99','E_Wilson_ge_99_9']:
  vals=[d['modos'][m].get(k) for m in ['none','rbac','hybrid']];lines.append('| '+k+' | '+' | '.join('['+', '.join(fmt(x) for x in v)+']' if isinstance(v,list) else fmt(v) for v in vals)+' |')
 lines+=['','## McNemar (bloqueos de Q−, solicitudes no autorizadas)','']
 for key,m in d['mcnemar'].items(): lines+=['### '+key,'']+[f'- {k}: {fmt(v)}' for k,v in m.items()]+['']
 if 'delta_p95_total_ms' in d:lines+=['ΔP95 total (hybrid − none): '+fmt(d['delta_p95_total_ms'])+' ms.']
 if a.ia:
  ia=json.loads(Path(a.ia).read_text(encoding='utf-8'));lines+=['','## Detección de anomalías','Origen: '+ia['origen'],f"Entrenamiento: {ia['entrenamiento']}; evaluación: {ia['evaluacion']}; alertas: {ia['alertas']}."]
  if ia['evaluacion_etiquetada'] is not None: lines += [f'- {k}: {fmt(v)}' for k,v in ia['evaluacion_etiquetada'].items()]
  else:lines+=['Sin verdad de terreno: no es posible calcular precisión ni recall.']
 Path(a.salida).write_text('\n'.join(lines)+'\n',encoding='utf-8')
if __name__=='__main__':main()
