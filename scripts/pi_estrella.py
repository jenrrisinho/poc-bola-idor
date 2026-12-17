"""Oráculo independiente. Fuente: REGLAS.md, más datos de negocio (no Rego)."""
import argparse, csv, json, re, sqlite3, hashlib
from pathlib import Path

ACTIONS={'GET':'leer','PATCH':'modificar','DELETE':'eliminar'}
SUPPORTED={'documento':{'leer','modificar','eliminar'},'cuenta':{'leer','modificar'},'movimiento':{'leer'}}
ROUTES={'documentos':'documento','cuentas':'cuenta','movimientos':'movimiento'}
STATES={'documento':{'borrador','enviado','cerrado'},'cuenta':{'activa','cerrada'}}

def roles(v):
    if isinstance(v,list): return set(v)
    if isinstance(v,str):
        if v.startswith('['): return set(json.loads(v))
        if v.startswith('{') and v.endswith('}'): v=v[1:-1]
        return {x.strip().strip('"') for x in v.split(',') if x.strip()}
    raise ValueError('roles inválidos')

class Oracle:
    def __init__(self,data):
        self.users={}; self.resources={}; self.tickets=set()
        for u in data['usuarios']:
            if not all(u.get(k) for k in ('sub','roles','org','status')): raise ValueError(f'Usuario incompleto: {u}')
            if u['status'] not in ('activo','suspendido') or not roles(u['roles']) <= {'cliente','soporte'}: raise ValueError(f'Atributos inesperados: {u}')
            k=str(u['sub']);
            if k in self.users: raise ValueError(f'Usuario duplicado: {k}')
            self.users[k]=u
        for t,collection in [('documento','documentos'),('cuenta','cuentas'),('movimiento','movimientos')]:
            for r in data[collection]:
                k=(t,str(r['id']))
                if k in self.resources: raise ValueError(f'Recurso duplicado: {k}')
                if t=='movimiento':
                    account=self.resources.get(('cuenta',str(r['cuenta_id'])))
                    if not account: raise ValueError(f'Movimiento sin cuenta: {k}')
                    r={**r,'owner':account['owner'],'org':account['org']}
                if not r.get('org') or str(r.get('owner')) not in self.users: raise ValueError(f'Recurso incompleto: {k}')
                if t in STATES and r.get('status') not in STATES[t]: raise ValueError(f'Estado inesperado: {k}')
                self.resources[k]=r
        for t in data['tickets']:
            key=(str(t['sub']),t['type'],str(t['resource_id']))
            if key[0] not in self.users or key[1:] not in self.resources or t['status'] not in ('abierto','cerrado'): raise ValueError(f'Ticket inválido: {t}')
            if t['status']=='abierto': self.tickets.add(key)

    def decide(self,usuario,metodo,ruta,token_valido=True):
        if not token_valido: return 0,'token_invalido'
        m=re.fullmatch(r'/(?:api/)?(documentos|cuentas|movimientos)/([^/?#]+)',ruta)
        if not m: raise ValueError(f'Ruta no reconocida: {ruta!r}; revisar contrato de rutas, no inferir')
        t,rid=ROUTES[m[1]],m[2]; a=ACTIONS.get(metodo.upper()); u=self.users.get(str(usuario)); r=self.resources.get((t,rid))
        if not u: return 0,'L4_usuario_inexistente'
        if not r: return 0,'L4_recurso_inexistente'
        if a not in SUPPORTED[t]: return 0,'R1_accion_no_disponible'
        rs=roles(u['roles']); owner=str(r['owner'])==str(usuario)
        allowed_role='cliente' in rs or ('soporte' in rs and a=='leer')
        if not allowed_role: return 0,'R1'
        permits=[]
        if owner and a in ('leer','modificar'): permits.append('P1')
        if owner and a=='eliminar' and t=='documento' and r['status']=='borrador': permits.append('P2')
        target=('cuenta',str(r['cuenta_id'])) if t=='movimiento' else (t,rid)
        if 'soporte' in rs and a=='leer' and (str(usuario),*target) in self.tickets: permits.append('P3')
        denials=[]
        if u['status']=='suspendido': denials.append('P4')
        if a in ('modificar','eliminar') and r.get('status') in ('cerrado','cerrada'): denials.append('P5')
        if u['org']!=r['org']: denials.append('P6')
        if denials: return 0,';'.join(denials)
        return (1,';'.join(permits)) if permits else (0,'sin_permiso')

# El mapeo es deliberadamente explícito: evita adivinar el esquema de init.sql.
def load_data(path,mapping=None):
    path=Path(path)
    if path.suffix.lower()=='.json': return json.loads(path.read_text(encoding='utf-8'))
    if not mapping: raise ValueError('SQL/SQLite requiere --mapping (ver docs/mapeo_ejemplo.json).')
    spec=json.loads(Path(mapping).read_text(encoding='utf-8'))
    if path.suffix.lower()=='.sql':
        db=sqlite3.connect(':memory:')
        db.set_authorizer(lambda op,*args: sqlite3.SQLITE_DENY if op in (sqlite3.SQLITE_ATTACH,sqlite3.SQLITE_DETACH) else sqlite3.SQLITE_OK)
        try: db.executescript(path.read_text(encoding='utf-8'))
        except sqlite3.Error as e: raise ValueError('SQL no compatible con SQLite; exportar datos normalizados JSON desde una BD desechable. '+str(e)) from e
    else: db=sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True)
    db.row_factory=sqlite3.Row
    try:
        db.execute('PRAGMA query_only=ON')
        out={}
        for k in ('usuarios','documentos','cuentas','movimientos','tickets'):
            # Consultas SELECT explícitas, con aliases canónicos; nunca consulta la política.
            query=spec[k].strip()
            if not re.match(r'^SELECT\b',query,re.I): raise ValueError('El mapeo debe usar SELECT')
            out[k]=[dict(r) for r in db.execute(query)]
        return out
    finally: db.close()

def label(data,src,dest):
    oracle=Oracle(data); cache={}; counts={}
    with open(src,encoding='utf-8-sig',newline='') as f:
        reader=csv.DictReader(f); fields=reader.fieldnames or []
        if not {'usuario','metodo','ruta'}<=set(fields): raise ValueError('Faltan columnas de solicitudes')
        if {'esperado','regla'} & set(fields): raise ValueError('Entrada ya etiquetada; usar CSV original')
        rows=[]
        for row in reader:
            group=row.get('grupo','muestra'); token=not group.startswith('token_invalido')
            k=(row['usuario'],row['metodo'],row['ruta'],token)
            if k not in cache: cache[k]=oracle.decide(*k)
            expected,reason=cache[k]
            if group=='muestra' and reason.startswith('L4_'): raise ValueError(f'Datos de muestra no coinciden con snapshot: {k}: {reason}')
            if group=='id_inexistente' and reason!='L4_recurso_inexistente': raise ValueError(f'Grupo id_inexistente inconsistente: {k}: {reason}')
            rows.append({**row,'esperado':expected,'regla':reason}); counts[reason]=counts.get(reason,0)+1
    with open(dest,'w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields+['esperado','regla']); w.writeheader(); w.writerows(rows)
    return counts

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--datos',required=True); p.add_argument('--mapping'); p.add_argument('--entrada',required=True); p.add_argument('--salida',required=True); p.add_argument('--matriz'); a=p.parse_args()
    if Path(a.entrada).resolve()==Path(a.salida).resolve(): p.error('No sobrescribir datos originales')
    data=load_data(a.datos,a.mapping); print(json.dumps(label(data,a.entrada,a.salida),ensure_ascii=False,indent=2))
    if a.matriz:
        if Path(a.matriz).resolve() in (Path(a.entrada).resolve(),Path(a.salida).resolve()): p.error('La matriz debe tener una ruta diferente')
        cols=['usuario','metodo','ruta','esperado','regla']; seen=set()
        with open(a.salida,encoding='utf-8',newline='') as inp, open(a.matriz,'w',encoding='utf-8',newline='') as out:
            w=csv.writer(out); w.writerow(cols)
            for row in csv.DictReader(inp):
                if row.get('grupo','muestra')!='muestra' or row['regla']=='R1_accion_no_disponible': continue
                k=tuple(row[c] for c in cols)
                if k not in seen: w.writerow(k); seen.add(k)
    for path in (a.datos,a.entrada,a.mapping):
        if path: print('SHA256',path,hashlib.sha256(Path(path).read_bytes()).hexdigest())
if __name__=='__main__': main()
