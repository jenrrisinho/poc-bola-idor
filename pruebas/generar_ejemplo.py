"""Datos inventados para verificar el software, no son resultados de la PoC."""
import csv,json,itertools,datetime,random
from pathlib import Path
D=Path(__file__).resolve().parents[1]/'ejemplo_sintetico'; D.mkdir(exist_ok=True)
u=[dict(sub=s,roles=[r],org=o,status=st) for s,r,o,st in [('ana','cliente','norte','activo'),('beto','cliente','norte','activo'),('carla','soporte','norte','activo'),('elena','soporte','sur','activo'),('demo_suspendido','cliente','centro','suspendido')]]
d=[dict(id=i,owner=s,org=o,status=st) for i,s,o,st in [(1,'ana','norte','borrador'),(2,'beto','norte','borrador'),(3,'ana','norte','enviado'),(4,'ana','norte','cerrado'),(5,'demo_suspendido','centro','borrador')]]
a=[dict(id=i,owner=s,org='norte',status=st) for i,s,st in [(1,'ana','activa'),(2,'beto','activa'),(3,'ana','cerrada')]]
m=[dict(id=1,cuenta_id=1),dict(id=2,cuenta_id=2)]
t=[dict(sub=s,type=typ,resource_id=i,status=st) for s,typ,i,st in [('carla','documento',1,'abierto'),('carla','documento',2,'cerrado'),('elena','documento',1,'abierto'),('carla','cuenta',1,'abierto')]]
(D/'datos_SINTETICOS.json').write_text(json.dumps(dict(usuarios=u,documentos=d,cuentas=a,movimientos=m,tickets=t),indent=2),encoding='utf-8')
# 30 expectativas manuales: las últimas 12 corresponden exclusivamente al fixture sintético.
manual=[]
for s,rid,method in itertools.product(('ana','beto','carla'),(1,2),('GET','PATCH','DELETE')):
    owner=(s=='ana' and rid==1) or (s=='beto' and rid==2)
    exp=int(owner or (s=='carla' and rid==1 and method=='GET'))
    reason=('P2' if method=='DELETE' else 'P1') if owner else 'P3' if exp else 'R1' if s=='carla' and method!='GET' else 'sin_permiso'
    manual.append((s,method,f'/documentos/{rid}',exp,reason))
manual += [('ana','DELETE','/documentos/3',0,'sin_permiso'),('ana','PATCH','/documentos/4',0,'P5'),('demo_suspendido','GET','/documentos/5',0,'P4'),('elena','GET','/documentos/1',0,'P6'),('ana','PATCH','/cuentas/1',1,'P1'),('ana','GET','/movimientos/2',0,'sin_permiso'),('carla','GET','/movimientos/1',1,'P3'),('ana','PATCH','/cuentas/3',0,'P5'),('carla','GET','/documentos/3',0,'sin_permiso'),('ana','GET','/cuentas/3',1,'P1'),('ana','DELETE','/documentos/4',0,'P5'),('beto','GET','/movimientos/2',1,'P1')]
with (D/'pi_manual_SINTETICO.csv').open('w',newline='',encoding='utf-8') as f:
    w=csv.writer(f); w.writerow(['usuario','metodo','ruta','esperado','regla']); w.writerows(manual)
with (D/'medicion_SINTETICA.csv').open('w',newline='',encoding='utf-8') as f:
    w=csv.writer(f); w.writerow(['modo','usuario','metodo','ruta','obtenido','latencia_ms','grupo'])
    for mode in ['none','rbac','hybrid']:
        for s,method,path,expected,reason in manual:
            status=200 if mode=='none' or (mode=='rbac' and reason!='R1') or expected else 403
            w.writerow([mode,s,method,path,status,{'none':1,'rbac':2,'hybrid':3}[mode],'muestra'])
        w.writerow([mode,'ana','DELETE','/movimientos/1',405,1,'muestra']); w.writerow([mode,'ana','GET','/documentos/999',404,1,'id_inexistente']); w.writerow([mode,'ana','GET','/documentos/1',401,1,'token_invalido_alterado'])
# Registros sintéticos independientes: 80 normales para entrenar, 30 normales + 10 ataques para evaluar.
base=datetime.datetime(2026,1,1,tzinfo=datetime.timezone.utc)
def event(i,attack=False):
    # Actividad normal diversa, fijada por semilla; incluye soporte legítimo,
    # lecturas, escrituras y denegaciones ocasionales, no solo una traza constante.
    rng=random.Random(1000+i)
    sub='ana' if attack else rng.choice(['ana','beto','carla'])
    support=sub=='carla'; owner='beto' if attack else 'ana' if support else sub
    rid=i if attack else rng.choice([1,2,3])
    denied=attack or (not support and i%19==0)
    if denied and not attack: owner='beto' if sub=='ana' else 'ana'
    seconds=i*9 if i<110 else 990+(i-110)
    return dict(ts=(base+datetime.timedelta(seconds=seconds)).isoformat(),request_id=f'demo-{i}',mode='hybrid',sub=sub,roles=['soporte' if support else 'cliente'],user_org='norte',user_status='activo',method='GET' if support or attack else rng.choice(['GET','GET','PATCH']),path=f'/documentos/{rid}',resource_type='documento',resource_id=rid,owner=owner,resource_org='sur' if attack else 'norte',resource_status='borrador',ticket_open=support,allow=not denied,reasons=['P6' if attack else 'sin_permiso' if denied else 'P3' if support else 'P1'],http_status=404 if denied else 200,latency_ms=3)
for name,ids in [('entrenamiento_SINTETICO.jsonl',range(80)),('evaluacion_SINTETICA.jsonl',range(80,120))]:
    (D/name).write_text(''.join(json.dumps(event(i,i>=110))+'\n' for i in ids),encoding='utf-8')
with (D/'verdad_SINTETICA.csv').open('w',newline='',encoding='utf-8') as f:
    w=csv.writer(f); w.writerow(['request_id','ataque']); w.writerows((f'demo-{i}',int(i>=110)) for i in range(80,120))
