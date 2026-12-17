"""Reproduce el snapshot PostgreSQL entregado en SQLite, sin consultar la política.
Traducción limitada a la versión identificada por SHA256; falla ante cambios.
"""
import argparse, hashlib, json, re, sqlite3
from pathlib import Path
HASH='71431701587cf713343c25c5b37638ff19114996486868fbae2ecd0d2aeefe09'
def materializar(path):
    raw=Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=HASH: raise ValueError('init.sql cambió; revisar traducción antes de usar')
    sql=raw.decode('utf-8')
    sql=re.sub(r'--[^\n]*','',sql)
    sql=sql.replace(' CASCADE;',';').replace(' ON DELETE CASCADE',' ON DELETE CASCADE')
    sql=sql.replace('SERIAL PRIMARY KEY','INTEGER PRIMARY KEY')
    sql=sql.replace('DROP TABLE IF EXISTS tickets, movimientos, cuentas, documentos, usuarios;', 'DROP TABLE IF EXISTS tickets; DROP TABLE IF EXISTS movimientos; DROP TABLE IF EXISTS cuentas; DROP TABLE IF EXISTS documentos; DROP TABLE IF EXISTS usuarios;')
    sql=sql.replace("lpad(i::text, 2, '0')", "printf('%02d', i)")
    sql=sql.replace("(ARRAY['norte', 'sur', 'centro'])[i % 3 + 1]", "CASE i % 3 WHEN 0 THEN 'norte' WHEN 1 THEN 'sur' ELSE 'centro' END")
    sql=sql.replace("(ARRAY['borrador', 'enviado', 'cerrado'])[(g / 2) % 3 + 1]", "CASE (g / 2) % 3 WHEN 0 THEN 'borrador' WHEN 1 THEN 'enviado' ELSE 'cerrado' END")
    sql=sql.replace("DATE '2026-11-01' + g % 45", "date('2026-11-01', '+' || (g % 45) || ' days')")
    sql=re.sub(r'generate_series\((\d+), (\d+)\) AS ([ig])',lambda m:f'(SELECT n AS {m[3]} FROM serie WHERE n BETWEEN {m[1]} AND {m[2]}) AS serie_{m[3]}',sql)
    sql=sql.replace('DROP VIEW clientes_nuevos, soportes_nuevos;', 'DROP VIEW clientes_nuevos; DROP VIEW soportes_nuevos;')
    db=sqlite3.connect(':memory:'); db.row_factory=sqlite3.Row
    db.executescript('PRAGMA foreign_keys=ON; CREATE TABLE serie(n INTEGER PRIMARY KEY);')
    db.executemany('INSERT INTO serie VALUES (?)',[(i,) for i in range(1,201)])
    db.executescript(sql)
    queries={'usuarios':'SELECT sub, rol AS roles, org, status FROM usuarios ORDER BY sub','documentos':'SELECT id,owner,org,status FROM documentos ORDER BY id','cuentas':'SELECT id,owner,org,status FROM cuentas ORDER BY id','movimientos':'SELECT id,cuenta_id FROM movimientos ORDER BY id','tickets':'SELECT soporte AS sub,tipo AS type,recurso_id AS resource_id,estado AS status FROM tickets ORDER BY id'}
    data={k:[dict(r) for r in db.execute(v)] for k,v in queries.items()}
    assert [len(v) for v in data.values()]==[40,206,64,154,84]
    assert db.execute('PRAGMA foreign_key_check').fetchall()==[]
    db.close();return data
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--sql',required=True);p.add_argument('--salida',required=True);a=p.parse_args();data=materializar(a.sql);Path(a.salida).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8');print({k:len(v) for k,v in data.items()})
