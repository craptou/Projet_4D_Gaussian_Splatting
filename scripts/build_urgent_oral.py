"""Build an eight-slide English oral deck and revision PDFs from current evidence."""
import json
from pathlib import Path
from xml.sax.saxutils import escape
import numpy as np
from PIL import Image
from pptx import Presentation
from pptx.util import Pt
from reportlab.pdfgen import canvas
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,PageBreak
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.pagesizes import A4
from build_progress_slides import Page,register_fonts,W,H,PAPER,TEAL,INK,MUTED,WHITE
from build_short_progress import ellipse,flow
from presentation_functions import resolve

ROOT=Path(__file__).resolve().parents[1]

def build(run,name='oral-2026-12-03.en'):
    register_fonts()
    report=json.loads((run/'report.json').read_text())
    temporal=float(np.mean([m['temporal']['mask_psnr_db'] for m in report['metrics']]))
    fixed=float(np.mean([m['static_control']['mask_psnr_db'] for m in report['metrics']]))
    dest=ROOT/'presentations';prefix=name.removesuffix('.en')
    asset=dest/(prefix+'-assets');asset.mkdir(exist_ok=True)
    with Image.open(ROOT/'docs/assets/dynerf-quality-progression.jpg') as im:im.crop((0,26,400,326)).save(asset/'kitchen-input.jpg')
    with Image.open(ROOT/'docs/assets/4d-demo-time.gif') as im:im.convert('RGB').save(asset/'kitchen-result.jpg')
    # Preserve the complete observed-time comparison as a separate demonstrable asset.
    import shutil
    shutil.copy2(run/'observed-times.gif',asset/'temporal-observed.gif')
    shutil.copy2(run/'interpolation-unvalidated.gif',asset/'temporal-interpolation-unvalidated.gif')
    temporal_notes=(f'This trial uses {report["training_images"]} training images: six cameras at {report["validation_images"]} instants. '
        f'The reserved camera provides {report["validation_images"]} comparison images. I trained the deformation network for '
        f'{report["steps"]:,} steps while keeping the background and reference board fixed. Mean candidate-mask PSNR is '
        f'{temporal:.1f} decibels, compared with {fixed:.1f} for the static control. '
        + ('However, the board fragments during rotation and the end is still incorrect. Better pixel scores do not demonstrate a faithful flip. '
           if report['steps']>3000 else 'However, the flip is still incorrect: two instants improve, while the start and end do not. ')
        +'This remains an incomplete temporal result. Interpolation has no ground truth here. Physical point tracking and rotation measurement remain future work.')
    spec=[
      dict(title='From replay videos to a moving 3D scene',seconds=25,kind='overview',
           notes='My goal is to reconstruct a skate trick so I can choose both a viewpoint and a moment in time. I first tested the pipeline on a controlled kitchen dataset. I then recorded my own True Skate replay from several viewpoints. I will explain the reconstruction, then show how the data and experiments evolved.'),
      dict(title='Recovering cameras from image features',seconds=50,kind='cameras',
           notes='The game does not provide camera positions. I match distinctive details in the static background across images. Structure from Motion estimates camera rotations, translations and sparse 3D points. Bundle adjustment jointly reduces reprojection error. The pinhole model projects a world point into image pixels. A low background error is useful, but does not guarantee correct skateboard geometry. I localize the reserved camera separately against the fixed training map.'),
      dict(title='How Gaussian Splatting learns a scene',seconds=55,kind='gaussians',
           notes='The scene is represented by many soft three-dimensional ellipsoids called Gaussians. Each has a center, scale, rotation, opacity and color. Rendering projects them into the image and blends their contributions in depth order. We compare that rendering with the recorded image, then use gradients to update the parameters. Densification adds or splits Gaussians where more detail is needed. These are scene parameters, not manually placed image pixels.'),
      dict(title='Adding time: keep the environment stable',seconds=45,kind='time',
           notes='A static reconstruction represents one instant. To add motion, the 4DGaussians deformation network predicts changes to Gaussian positions, scales and rotations as a function of time. My current experiment learns the empty environment first and freezes it. Only the skateboard receives temporal deformation. The authors network is used with a smaller grid and anchoring at the reference instant. This is an adapted experiment, not the full original training recipe.'),
      dict(title='Data acquisition: following to fixed cameras',seconds=50,kind='data',
           notes='My first recordings used following cameras, which made camera recovery harder. I then recorded fixed views of the same replay, with the controls hidden. The new capture also has empty-background references and a patterned board. I extracted eleven view pairs and removed intervening following-camera shots. The current static experiment retains six training cameras, with one reserved viewpoint. Other views failed geometric checks. Background subtraction gives candidate masks, but can lose thin or dark board regions.'),
      dict(title='Reference test: the kitchen scene',seconds=35,kind='kitchen',
           notes='The downloaded DyNeRF kitchen scene provides synchronized multi-camera videos and calibration. Our small trained example produces a recognizable scene and motion. This confirms that the reconstruction tools can run in our environment. It does not prove that my own data will work equally well: capture quality, camera estimation and training settings differ. I use the kitchen as a reference test, not a directly comparable benchmark.'),
      dict(title='Own data: a better static starting point',seconds=55,kind='static',
           notes='I first learned one airborne instant and separated the background from the board. Longer training improved the environment, but left artifacts. I then allowed the background to grow from three thousand three hundred and thirty-six to twenty thousand Gaussians, keeping the actor at eleven hundred and one. At equal iteration budgets, the reserved empty-view PSNR improved from sixteen point five to twenty-two point three decibels. The board also looks less doubled. I compare images and several regions because PSNR measures pixel error, not physical shape.'),
      dict(title='Temporal reconstruction: progress and limits' if report['steps']>3000 else 'First temporal trial and remaining limits',seconds=55,kind='temporal',
           notes=temporal_notes)]
    refs={1:[dict(file='scripts/prepare_paired_geometry.py',qualname='pycolmap.incremental_mapping',kind='call',label='pycolmap.incremental_mapping()'),dict(file='scripts/localize_fixed_holdout.py',qualname='localize',label='localize() / PnP')],
          2:[dict(file='third_party/4DGaussians/gaussian_renderer/__init__.py',qualname='render',label='render()'),dict(file='scripts/background_densification.py',qualname='BackgroundDensifier.apply',label='BackgroundDensifier.apply()')],
          3:[dict(file='scripts/urgent_temporal_pilot.py',qualname='main.deformed',label='deformed()'),dict(file='third_party/4DGaussians/scene/deformation.py',qualname='deform_network.forward_dynamic',label='deform_network.forward_dynamic()')],
          4:[dict(file='scripts/recover_paired_capture.py',qualname='recover',label='recover()'),dict(file='scripts/stage_paired_samples.py',qualname='main',label='stage_paired_samples.main()')],
          6:[dict(file='scripts/train_background_first.py',qualname='fingerprint',label='fingerprint() / verify freezing'),dict(file='scripts/compare_background_densification.py',qualname='added_change_error',label='added_change_error()')],
          7:[dict(file='scripts/urgent_temporal_pilot.py',qualname='main',label='urgent_temporal_pilot.main()')]}
    prs=Presentation();prs.slide_width=Pt(W);prs.slide_height=Pt(H)
    pdf=canvas.Canvas(str(dest/(name+'.pdf')),pagesize=(W,H));pdf.setTitle('Skate reconstruction - oral, 3 December 2026')
    styles={k:ParagraphStyle(k,fontName='Review',fontSize=size,leading=size*1.45,spaceAfter=12) for k,size in [('title',19),('body',13),('small',10)]}
    script=[]
    for index,item in enumerate(spec):
        slide=prs.slides.add_slide(prs.slide_layouts[6]);p=Page(pdf,slide)
        p.rect(0,0,W,H,PAPER);p.rect(0,0,12,H,TEAL);p.text('PROJECT ORAL / 03 DEC 2026',52,25,850,11,TEAL,True)
        p.text(item['title'],52,66,856,29,INK,True)
        kind=item['kind']
        def bullets(items,y=155):
            for text in items:y+=p.text('- '+text,52,y,856,23)+16
        if kind=='overview':
            flow(p,['Images','Cameras + 3D','Gaussians','Time'],y=150)
            bullets(['Goal: a skate replay from a new view and time.','Reference dataset first, then my own recordings.'],y=260)
            p.text('Raphael Landry',52,405,850,20,TEAL,True)
        elif kind=='cameras':
            flow(p,['Match features','Estimate poses','Triangulate + refine'],y=145)
            p.text('Xcamera = R Xworld + t',65,255,830,27,TEAL,True)
            p.text('u = f x/z + cx       v = f y/z + cy',65,310,830,26)
            p.text('Check reprojection; reserve one view for evaluation.',52,385,856,20)
        elif kind=='gaussians':
            ellipse(p,95,205,200,80,-25);ellipse(p,190,180,90,150,25)
            p.text('Center / scale / rotation',425,165,470,23)
            p.text('Opacity / color',425,215,470,23)
            p.text('Project + blend -> image error',425,285,470,22,TEAL,True)
            p.text('Gradients update the scene',425,330,470,22)
            p.text('Densification adds detail',425,375,470,22)
        elif kind=='time':
            flow(p,['Learn empty scene','Freeze background','Deform board with t'],y=150)
            bullets(['One reference board + time-dependent deformation.','Keep the reference instant unchanged.','Compare against the same board kept static.'],y=260)
        elif kind=='data':
            p.image(ROOT/'docs/assets/paired-capture-1.jpg',52,140,420,270)
            for n,text in enumerate(['11 empty/replay pairs','6 training cameras in this trial','1 reserved viewpoint','Approximate timing and masks']):p.text(text,500,160+n*62,405,22)
        elif kind=='kitchen':
            p.image(asset/'kitchen-input.jpg',52,145,418,240);p.image(asset/'kitchen-result.jpg',490,145,418,240)
            p.text('Input / supplied calibration',52,397,418,19,TEAL)
            p.text('Recognizable reconstructed scene',490,397,418,19,TEAL)
            slide.shapes.add_movie(str(ROOT/'docs/assets/4d-demo-time.mp4'),Pt(549),Pt(145),Pt(300),Pt(225),poster_frame_image=str(asset/'kitchen-result.jpg'),mime_type='video/mp4')
        elif kind=='static':
            p.image(ROOT/'docs/assets/background-densification-board.jpg',52,140,856,250)
            p.text('Recorded | Fixed/frozen | Dense/frozen | Fixed/joint | Dense/joint',52,395,856,17,TEAL)
            p.text('20,000 background Gaussians; visible defects remain.',52,423,856,18)
        elif kind=='temporal':
            # One explicitly labeled instant, with preserved image aspect ratio.
            times=[len(report['metrics'])//2];contact=Image.new('RGB',(3*120,220),'white')
            for row,t in enumerate(times):
                for col,label in enumerate(['Recorded','Temporal','Static-control']):
                    with Image.open(run/f'{t:02d}-{label}.png') as im:
                        contact.paste(im.crop((110,260,230,480)),(col*120,0))
            contact.save(asset/'temporal-preview.jpg',quality=90)
            p.image(asset/'temporal-preview.jpg',52,140,525,265)
            p.text('Recorded / temporal / static, at -0.45 s',52,415,525,16,TEAL)
            p.text(f'{report["validation_images"]} supervised instants',610,160,290,23)
            p.text(f'{report["steps"]:,}-step trial',610,220,290,23)
            p.text('Flip remains incorrect',610,285,290,20,TEAL,True)
            p.text('No rotation measurement yet',610,360,290,20,TEAL)
        functions=[resolve(r) for r in refs.get(index,[])]
        for j,r in enumerate(functions):
            p.text(r['label'],52,454+j*22,856,13,TEAL)
            p.pdf.linkURL(r['url'],(52,H-(454+j*22)-18,908,H-(454+j*22)),relative=0)
            slide.shapes[-1].click_action.hyperlink.address=r['url']
        p.text(f'{index+1}/8',865,518,60,10,MUTED)
        slide.notes_slide.notes_text_frame.text=item['notes']+'\n\n'+ '\n'.join(r['url'] for r in functions)
        script.extend([Paragraph(f'{index+1}. '+escape(item['title']),styles['title']),Paragraph(f'About {item["seconds"]} seconds',styles['small']),Paragraph(escape(item['notes']),styles['body'])])
        if index<7:script.append(PageBreak())
        pdf.showPage()
    pdf.save();prs.save(dest/(name+'.pptx'))
    SimpleDocTemplate(str(dest/(prefix+'.script.en.pdf')),pagesize=A4).build(script)
    fr=[('Objectif','Reconstruire un replay en 3D avec le temps, pour choisir une caméra et un instant.'),
        ('Caméras','SIFT trouve des détails communs du décor. SfM estime R, t et des points 3D; le bundle adjustment réduit l’erreur de reprojection. PnP retrouve la caméra réservée dans la carte figée. Une petite erreur sur le fond ne garantit pas la géométrie de la planche.'),
        ('Gaussiennes','Ellipsoïdes avec centre, taille, rotation, opacité et couleur. Projection en empreintes 2D, mélange selon la profondeur, comparaison à l’image, gradients. Densification = ajouter/diviser les points utiles.'),
        ('Données actuelles','11 paires fond vide/replay extraites; l’essai utilise 6 caméras et une vue réservée. Cette vue est proche d’autres et a déjà servi plusieurs fois à la validation.'),
        ('Résultat statique','Fond appris puis figé. 20 000 points de fond et 1 101 de planche. Densification : fond réservé 16,47 → 22,30 dB. Planche plus reconnaissable, artefacts encore présents. Le PSNR mesure une erreur de pixels, pas directement la forme.'),
        ('Mouvement testé',f'Réseau officiel de déformation 4DGS adapté : {report["training_images"]} images de 6 caméras, {report["validation_images"]} instants, {report["steps"]:,} étapes. Décor et référence figés. Masque réservé : temporel {temporal:.1f} dB; statique {fixed:.1f} dB. La planche se fragmente et le flip reste incorrect : progrès de pixels, pas preuve de forme physique. Résultat temporel incomplet.'),
        ('Ce que tu ne dois pas affirmer','Pas de reconstruction physique parfaite, pas de mesure validée des rotations, pas de suivi fiable d’un point. L’interpolation entre les cinq instants n’a pas de vérité terrain.'),
        ('Priorité pour répéter','Lis une fois le script anglais, puis explique chaque diapo sans lire. Ouvre le GIF des instants observés avant l’oral; garde une capture fixe si la lecture échoue. En cas de question inconnue, distingue ce que tu as mesuré de ce qui reste une hypothèse.')]
    story=[Paragraph('Révision express — oral du projet',styles['title'])]
    for title,body in fr:story.extend([Paragraph('<b>'+escape(title)+'</b>',styles['small']),Paragraph(escape(body),styles['small'])])
    SimpleDocTemplate(str(dest/(prefix+'.revision.fr.pdf')),pagesize=A4,topMargin=35,bottomMargin=30).build(story)
    (dest/(name+'.json')).write_text(json.dumps(dict(slides=spec,temporal_metrics=report['metrics'],duration_seconds=sum(s['seconds'] for s in spec)),indent=2)+'\n')
    print('Built 8 slides, PDF/PPTX, English script, French revision and demo GIFs')

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('--run',type=Path,default=ROOT/'outputs/urgent-temporal-2026-12-03-r1')
    parser.add_argument('--name',default='oral-2026-12-03.en');args=parser.parse_args()
    build(args.run,args.name)
