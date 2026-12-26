import subprocess, sys, shutil
from pathlib import Path
for name,speed in [('blue',1.47),('red',1.57)]:
 subprocess.run([sys.executable,'plan.py',str(speed)],check=True)
 with open(name+'.log','w') as out:
  subprocess.run([str(Path('carrera').resolve())],stdout=out,check=True)
 shutil.copy('motion.csv',name+'.csv')
 shutil.copy('support.csv',name+'_support.csv')
