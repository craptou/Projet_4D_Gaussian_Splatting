"""Windows entry point: prepared 17-time data -> monitored long actor-only 4DGS."""
import argparse
from datetime import datetime,timezone
import hashlib,json,os
from pathlib import Path
import shutil,sys
from PIL import Image
import numpy as np
from live_process import live_run
from long_background_first import ROOT,default_steps,linux_path,stop_worker


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check-only',action='store_true')
    parser.add_argument('--smoke-test',action='store_true')
    parser.add_argument('--resume',type=Path)
    args=parser.parse_args()
    if os.name!='nt':raise ValueError('Launch from Windows PowerShell')
    if args.check_only and args.smoke_test:parser.error('Choose one check mode')
    if args.resume and (args.smoke_test or args.check_only):parser.error('Resume is for the normal training command')
    os.chdir(ROOT)
    source=ROOT/'data/processed/true-skate-temporal-17-2026-12-03'
    manifest=json.loads((source/'manifest.json').read_text())
    steps=default_steps(ROOT/'third_party/4DGaussians/arguments/__init__.py')
    for relative,digest in manifest['files_sha256'].items():
        path=source/relative
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:raise ValueError('Prepared input changed: '+relative)
        with Image.open(path) as im:
            im.load()
            if im.size!=(563,1218):raise ValueError('Unexpected image/mask size')
            if relative.startswith('masks/') and not (np.array(im)>0).any():raise ValueError('Empty candidate mask')
    if len(manifest['frames'])!=119:raise ValueError('Expected 102 training + 17 validation images')
    for name in ['background.pt','frozen-actor.pt']:
        if not (ROOT/'outputs/background-densification-20261203-171906-082718Z'/name).is_file():raise FileNotFoundError(name)
    if args.resume and not args.resume.is_file():raise FileNotFoundError(args.resume)
    if shutil.disk_usage(ROOT).free<2*2**30:raise OSError('At least 2 GiB free required')
    stamp=datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%fZ')
    folder=ROOT/'outputs'/('temporal-long-'+('smoke-' if args.smoke_test else '')+stamp);folder.mkdir()
    state=dict(status='checking',steps=4 if args.smoke_test else steps,training_images=102,validation_images=17,
        source_manifest_sha256=hashlib.sha256((source/'manifest.json').read_bytes()).hexdigest(),
        mode='Official 4DGS deformation network, actor only, fixed densified background',resume=str(args.resume) if args.resume else None)
    def status(value):
        state['status']=value;(folder/'execution.json').write_text(json.dumps(state,indent=2)+'\n')
    status('checking')
    print('\nMOUVEMENT 4DGS - DECOR FIGE',flush=True)
    print(f'Images et masques deja prepares : 17 instants, 102 images apprentissage / 17 validation.',flush=True)
    print(f'Budget : {state["steps"]:,} etapes temporelles. Pas de nouvel entrainement du decor.',flush=True)
    print('Estimation initiale indicative : 15-25 min; estimation mesuree apres les premieres etapes.',flush=True)
    print('Checkpoints reprenables tous les 2000 pas, plus 7000 / 15000 / 30000.',flush=True)
    print('Dossier :',folder,flush=True)
    try:
        live_run(['wsl','-d','Ubuntu-22.04','--','/opt/skate4d/venv/bin/python','-c',
            "import torch,diff_gaussian_rasterization,simple_knn._C; assert torch.cuda.is_available(); print('GPU:',torch.cuda.get_device_name())"],
            folder/'logs/preflight.log','1/2 Verification GPU existant',cwd=ROOT,timeout=300)
        if args.check_only:
            status('checks_passed_no_training');print('Entrees et GPU OK. Aucun entrainement lance.',flush=True);return
        status('training')
        command=['wsl','-d','Ubuntu-22.04','--','/opt/skate4d/venv/bin/python','-u',
            linux_path(ROOT/'scripts/urgent_temporal_pilot.py'),'--source',linux_path(source),
            '--output',linux_path(folder/'run'),'--steps',str(state['steps']),
            '--progress-every','1' if args.smoke_test else '250',
            '--checkpoint-every','2' if args.smoke_test else '2000']
        if args.resume:command+=['--resume',linux_path(args.resume.resolve())]
        live_run(command,folder/'logs/training.log','2/2 Deformation temporelle et rendus',cwd=ROOT,
                 timeout=21600,min_free_bytes=2*2**30)
        report=json.loads((folder/'run/report.json').read_text())
        assert report['background_unchanged'] and report['actor_reference_unchanged']
        status('completed_pending_visual_review')
        print('\nTERMINE : plus aucun calcul en cours.',flush=True)
        print('Video en GIF :',folder/'run/observed-times.gif',flush=True)
        print('Interpolation sans verite terrain :',folder/'run/interpolation-unvalidated.gif',flush=True)
        print('Mesures :',folder/'run/report.json',flush=True)
        print('Checkpoints :',folder/'run/checkpoints',flush=True)
    except BaseException as error:
        try:stop_worker(folder/'run','urgent_temporal_pilot.py')
        except Exception as cleanup:print('Arret du worker a verifier :',cleanup,flush=True)
        status('interrupted' if isinstance(error,KeyboardInterrupt) else 'failed')
        print('Sauvegardes deja terminees conservees. Utiliser --resume pour reprendre.',flush=True)
        raise

if __name__=='__main__':main()
