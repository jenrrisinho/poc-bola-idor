"""Contrasta casos manuales con datos reales y oráculo. No cambia resultados manuales."""
import argparse,csv
from pi_estrella import Oracle,load_data

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--datos',required=True); p.add_argument('--mapping'); p.add_argument('--manual',required=True); a=p.parse_args(); oracle=Oracle(load_data(a.datos,a.mapping)); errors=[]; n=0
    with open(a.manual,encoding='utf-8-sig',newline='') as f:
        for r in csv.DictReader(f):
            n+=1; actual=oracle.decide(r['usuario'],r['metodo'],r['ruta']); expected=(int(r['esperado']),r['regla'])
            if actual!=expected: errors.append((r,actual))
    for r,actual in errors: print('DISCREPANCIA (revisar datos y reglas, no Rego):',r,'oráculo=',actual)
    print(f'{n-len(errors)}/{n} casos coinciden')
    if errors: raise SystemExit(1)
if __name__=='__main__': main()
