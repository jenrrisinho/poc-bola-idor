"""Reproduce el análisis entregado sin acceder a la política ni ejecutar la API."""
from pathlib import Path
import subprocess,sys
ROOT=Path(__file__).resolve().parents[1]
def run(script,*args):
    subprocess.run([sys.executable,str(ROOT/'scripts'/script),*args],cwd=ROOT,check=True)
if __name__=='__main__':
    run('materializar_init.py','--sql','db/init.sql','--salida','resultados/datos_normalizados.json')
    run('verificar_manual.py','--datos','resultados/datos_normalizados.json','--manual','docs/pi_manual_30.csv')
    run('pi_estrella.py','--datos','resultados/datos_normalizados.json','--entrada','resultados/medicion.csv','--salida','resultados/medicion_etiquetada.csv','--matriz','resultados/pi_estrella.csv')
    run('metricas.py','--entrada','resultados/medicion_etiquetada.csv','--salida','resultados/validacion')
    run('verificar_experimento.py')
    run('evaluar_registros.py')
    run('resumen_informe.py','--metricas','resultados/validacion/metricas.json','--ia','resultados/ia/hybrid/resumen_ia.json','--salida','resultados/tablas_informe.md')
