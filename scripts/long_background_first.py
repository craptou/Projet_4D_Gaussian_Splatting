"""Windows launcher for static Gaussian controls with optional bounded densification."""
import argparse,ast
from datetime import datetime,timezone
import json,os
from pathlib import Path
import shutil,subprocess,sys
from live_process import live_run

ROOT=Path(__file__).resolve().parents[1]

def default_steps(path):
    tree=ast.parse(path.read_text(encoding='utf-8'))
    cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='OptimizationParams')
    for n in ast.walk(cls):
        if isinstance(n,ast.Assign) and any(isinstance(t,ast.Attribute) and t.attr=='iterations' for t in n.targets):
            value=ast.literal_eval(n.value)
            if isinstance(value,int) and value>0:return value
    raise ValueError('Default iteration count unavailable')

def linux_path(path):
    return subprocess.check_output(['wsl','-d','Ubuntu-22.04','--','wslpath','-a',str(path)],
                                   encoding='utf-8').strip()

def stop_worker(folder,script_name='train_background_first.py'):
    # Verify both worker script and unique run directory before signalling a PID.
    code="""import os,signal,sys
from pathlib import Path
folder=Path(sys.argv[1])
file=folder/'worker.pid'
if file.exists():
    pid=int(file.read_text())
    proc=Path('/proc')/str(pid)/'cmdline'
    if pid>1 and proc.exists():
        args=proc.read_bytes().split(b'\\0')
        expected=('/scripts/'+sys.argv[2]).encode()
        if str(folder).encode() in args and any(a.endswith(expected) for a in args):
            os.kill(pid,signal.SIGTERM)
"""
    subprocess.run(['wsl','-d','Ubuntu-22.04','--','/opt/skate4d/venv/bin/python',
                    '-c',code,linux_path(folder),script_name],check=True,timeout=30)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check-only',action='store_true')
    parser.add_argument('--smoke-test',action='store_true',help='Two steps per phase; verifies execution only')
    parser.add_argument('--densify-background',action='store_true')
    args=parser.parse_args()
    if args.check_only and args.smoke_test:parser.error('Choose one check mode')
    if os.name!='nt':raise ValueError('Launch from Windows PowerShell')
    os.chdir(ROOT)
    steps=default_steps(ROOT/'third_party/4DGaussians/arguments/__init__.py')
    seed_source=ROOT/'outputs/background-first-2026-12-03'
    for path in [seed_source/'seeds.npz',seed_source/'geometry-gate.json',
                 ROOT/'data/processed/true-skate-paired-2026-12-03/manifest.json']:
        if not path.is_file():raise FileNotFoundError(path)
    gate=json.loads((seed_source/'geometry-gate.json').read_text())
    if not gate['passed']:raise ValueError('Geometry preparation did not pass')
    if shutil.disk_usage(ROOT).free<2*2**30:raise OSError('At least 2 GiB free required')
    stamp=datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%fZ')
    folder=ROOT/'outputs'/(('background-densification-' if args.densify_background else 'background-duration-')+('smoke-' if args.smoke_test else '')+stamp)
    folder.mkdir()
    state=dict(status='checking',upstream_default_steps=steps,phase_steps=2 if args.smoke_test else steps,
        mode='static bounded background densification' if args.densify_background else 'static duration-only control',
        background_densification=args.densify_background,
        scope='30000 is the upstream optimization budget, not all upstream default settings',
        output=str(folder))
    def status(value):
        state['status']=value;(folder/'execution.json').write_text(json.dumps(state,indent=2)+'\n')
    status('checking')
    print('\nTEST STATIQUE LONG - DECOR PUIS PLANCHE',flush=True)
    print(f'Budget par defaut lu dans le code installe : {steps:,} etapes.',flush=True)
    print(f'Trois phases de {state["phase_steps"]:,} etapes : decor, planche/decor fige, controle.',flush=True)
    print('Memes images et resolution. Densification du decor : '+('OUI, plafond 20000' if args.densify_background else 'NON'),flush=True)
    print('Ce script ne lance pas encore l animation 4D. Aucune installation de paquets.',flush=True)
    print('Dossier :',folder,flush=True)
    print('Temps restant estime apres les premieres etapes; rappels toutes les 15 secondes.',flush=True)
    try:
        live_run(['wsl','-d','Ubuntu-22.04','--','/opt/skate4d/venv/bin/python','-c',
            "import torch,diff_gaussian_rasterization,simple_knn._C; assert torch.cuda.is_available(); print('GPU:',torch.cuda.get_device_name())"],
            folder/'logs/preflight.log','1/2 Verification GPU et environnement existant',cwd=ROOT,timeout=300)
        if args.check_only:
            status('checks_passed_no_training');print('Verifications OK. Aucun entrainement lance.',flush=True);return
        for name in ['seeds.npz','geometry-gate.json']:shutil.copy2(seed_source/name,folder/name)
        status('training')
        live_run(['wsl','-d','Ubuntu-22.04','--','/opt/skate4d/venv/bin/python','-u',
            linux_path(ROOT/'scripts/train_background_first.py'),'--output',linux_path(folder),
            '--background-steps',str(state['phase_steps']),'--actor-steps',str(state['phase_steps']),
            '--control-steps',str(state['phase_steps']),'--progress-every','1' if args.smoke_test else '1000']+
            (['--densify-background'] if args.densify_background else []),
            folder/'logs/training.log','2/2 Trois phases statiques et comparaison finale',cwd=ROOT,
            timeout=43200,min_free_bytes=2*2**30)
        report=json.loads((folder/'result.json').read_text())
        if not report['frozen_background_unchanged']:raise ValueError('Background freezing verification failed')
        status('completed_pending_visual_review')
        print('\nTERMINE : aucun calcul restant.',flush=True)
        print('Comparaison :',folder/'comparison.jpg',flush=True)
        print('Mesures :',folder/'result.json',flush=True)
        print('Etapes intermediaires :',folder/'checkpoints',flush=True)
    except KeyboardInterrupt:
        stop_worker(folder)
        status('interrupted');print('\nInterrompu. Sauvegardes conservees; pas de reprise automatique.',flush=True);raise SystemExit(130)
    except Exception:
        stop_worker(folder)
        status('failed');raise

if __name__=='__main__':main()
