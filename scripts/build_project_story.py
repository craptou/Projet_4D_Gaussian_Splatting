"""Build public slides; optionally compile a private, ignored LaTeX oral script."""
import argparse,json,subprocess
from pathlib import Path
from PIL import Image
from pptx import Presentation
from pptx.util import Pt
from reportlab.pdfgen import canvas
from build_progress_slides import Page,register_fonts,W,H,PAPER,TEAL,INK,MUTED,WHITE
from build_short_progress import ellipse,flow
from presentation_functions import resolve

ROOT=Path(__file__).resolve().parents[1]
NAME='project-story-2026-12-03.en'
PRIVATE=ROOT/'presentations/private-oral-2026-12-03'


def assets():
    out=ROOT/'presentations/project-story-2026-12-03-assets';out.mkdir(exist_ok=True)
    for old,new in [('kitchen-input.jpg','kitchen-input.jpg'),('kitchen-result.jpg','kitchen-result.jpg')]:
        with Image.open(ROOT/'presentations/oral-2026-12-03-assets'/old) as im:im.save(out/new,quality=93)
    with Image.open(ROOT/'docs/assets/clean-pilot-comparison.gif') as im:
        im.seek(6);im.convert('RGB').save(out/'own-baseline.jpg',quality=93)
    with Image.open(ROOT/'docs/assets/foreground-trial-training.jpg') as im:
        im.crop((0,456,900,912)).save(out/'foreground-trial.jpg',quality=93)
    with Image.open(ROOT/'docs/assets/near-clip-board.jpg') as im:
        im.crop((0,810,900,1080)).save(out/'near-clip-validation.jpg',quality=93)
    with Image.open(ROOT/'docs/assets/long-temporal-observed.jpg') as im:
        im.crop((0,648,540,972)).save(out/'temporal-example.jpg',quality=93)
    return out


def bullet_list(p,items,x=52,y=160,width=856,size=23,gap=18):
    for text in items:y+=p.text('- '+text,x,y,width,size)+gap
    if y-gap>439:raise ValueError('Body enters function band')


def build():
    register_fonts();a=assets()
    spec=json.loads((ROOT/'presentations'/f'{NAME}.json').read_text(encoding='utf-8'))
    assert all('notes' not in s and 'script' not in s for s in spec['slides'])
    prs=Presentation();prs.slide_width=Pt(W);prs.slide_height=Pt(H)
    prs.core_properties.title=spec['title'];prs.core_properties.author='Raphael Landry'
    pdf=canvas.Canvas(str(ROOT/'presentations'/f'{NAME}.pdf'),pagesize=(W,H));pdf.setTitle(spec['title'])
    layouts=[]
    for i,item in enumerate(spec['slides'],1):
        slide=prs.slides.add_slide(prs.slide_layouts[6]);p=Page(pdf,slide)
        p.rect(0,0,W,H,PAPER);p.rect(0,0,12,H,TEAL)
        p.text(item['section'].upper(),52,25,700,11,TEAL,True);p.text('03 DEC 2026 / EN',775,25,145,10,MUTED)
        if p.text(item['title'],52,64,856,29,INK,True)>72:raise ValueError('Title too tall')
        key=item['id']
        if key=='goal':
            flow(p,['Reference test','Cameras + scene','Limits + trials','Latest results'],y=150)
            bullet_list(p,item['bullets'],y=265,size=23)
            p.text('Raphael Landry',52,408,856,20,TEAL,True)
        elif key=='baseline':
            for x,label,filename in [(52,'Reference image','kitchen-input.jpg'),(490,'Our trained example','kitchen-result.jpg')]:
                p.text(label,x,135,418,20,TEAL,True);p.image(a/filename,x,170,418,205)
            p.text('DyNeRF / Li et al., CVPR 2022 / CC BY-NC 4.0',52,386,856,10,MUTED)
            p.text('Supplied cameras and synchronization; small pilot, not a matched skate benchmark.',52,406,856,17)
            demo_link(p,'Open the kitchen animation on GitHub',ROOT/'docs/assets/4d-demo-time.gif',442)
        elif key=='gaussians':
            ellipse(p,92,207,208,82,-25);ellipse(p,190,175,90,165,22)
            p.text('3D ellipsoids -> soft image footprints',52,384,400,17,MUTED)
            bullet_list(p,item['bullets'],x=457,y=170,width=450,size=23,gap=26)
        elif key=='learning':
            flow(p,['Project','Blend by depth','Image error','Gradients'],y=150)
            bullet_list(p,['Parameters learn from image differences.','Densification adds or splits useful Gaussians.','Rendering a good image does not prove physical shape.'],y=265,size=23)
        elif key=='cameras':
            flow(p,['Match background','SfM + triangulation','Bundle adjustment'],y=145)
            p.text('Xcamera = R Xworld + t',65,245,830,28,TEAL,True)
            p.text('u = f x/z + cx       v = f y/z + cy',65,297,830,26)
            p.text('PnP: localize the reserved view in the frozen map.',52,365,856,21)
            p.text('Background reprojection consistency is not board-geometry ground truth.',52,408,856,16,MUTED)
        elif key=='time':
            flow(p,['Reference Gaussians','Time t -> network','Deformed Gaussians'],y=150)
            bullet_list(p,['Time is an extra input, not a fourth spatial direction.','Our latest adaptation deforms only the board.','Both temporal methods still require camera poses.'],y=265,size=23)
        elif key=='acquisition':
            p.image(ROOT/'docs/assets/paired-capture-1.jpg',52,140,418,280)
            bullet_list(p,item['bullets'],x=495,y=150,width=413,size=21,gap=23)
        elif key=='limits':
            p.image(a/'own-baseline.jpg',52,140,856,255)
            p.text('Earlier capture: recording / 2,000 steps / 5,000 steps',52,400,856,18,TEAL)
            p.text('Tiny, fast-moving board; approximate poses and time alignment.',52,427,856,18)
        elif key=='masks':
            p.text('Full-image error + additional candidate-foreground error',52,140,856,23,TEAL,True)
            p.image(a/'foreground-trial.jpg',52,185,856,215)
            p.text('Earlier view19 training: ~12 -> 25 dB in the mask, but the board became a smear.',52,412,856,17)
        elif key=='geometry':
            p.text('Earlier static validation: recording / before fix / safe scale',52,140,856,20,TEAL)
            p.image(a/'near-clip-validation.jpg',52,180,856,210)
            p.text('Scale points and translations by 4: same projection, safer depth.',52,397,856,19)
            p.text('Board-specific seeds also use approximate multi-view silhouette volumes.',52,428,856,16)
        elif key=='alternatives':
            cards=[('Restrict deformation','Calmer background; motion still incorrect.'),
                   ('Keep appearance persistent','No temporal color/opacity deformation; motion still failed.'),
                   ('Dynamic 3D Gaussians','Better first state; airborne board then lost.')]
            for row,(title,body) in enumerate(cards):
                y=143+row*96;p.rect(52,y,856,80,WHITE)
                p.text(title,68,y+10,330,20,TEAL,True);p.text(body,415,y+13,475,20)
        elif key=='freezing':
            flow(p,['Empty views','Learn background','Freeze parameters','Learn board'],y=145)
            bullet_list(p,['Verify every frozen tensor with hashes.','Compare with an unfrozen control.','2,000 -> 30,000 steps: better environment, remaining artifacts.'],y=260,size=22)
        elif key=='density':
            p.image(ROOT/'docs/assets/background-densification-board.jpg',52,140,856,238)
            p.text('Recorded | Fixed/frozen | Dense/frozen | Fixed/joint | Dense/joint',52,386,856,17,TEAL)
            p.text('Background 3,336 -> 20,000; reserved empty-view PSNR 16.47 -> 22.30 dB.',52,416,856,18)
        elif key=='motion':
            p.image(a/'temporal-example.jpg',52,140,500,285)
            p.text('Recorded / temporal / static, at -0.45 s',52,422,500,15,TEAL)
            bullet_list(p,['17 instants, 102 training images','30,000 actor-only temporal steps','The board still fragments'],x=590,y=160,width=318,size=22,gap=24)
        elif key=='virtual':
            p.image(ROOT/'docs/assets/virtual-camera-poster.jpg',52,140,530,280)
            bullet_list(p,item['bullets'],x=615,y=155,width=293,size=20,gap=24)
            demo_link(p,'Open the new-view GIF on the repository homepage',ROOT/'README.md',424)
        elif key=='conclusion':
            bullet_list(p,item['bullets'],y=160,size=25,gap=28)
            p.text('Next investigations: timing, masks, geometry and stronger motion constraints.',52,407,856,18,TEAL)
        references=[resolve(r) for r in item.get('functions',[])]
        for j,r in enumerate(references):
            y=456+j*22;p.text(r['label'],52,y,856,13,TEAL)
            p.pdf.linkURL(r['url'],(52,H-y-18,908,H-y),relative=0)
            slide.shapes[-1].click_action.hyperlink.address=r['url']
        p.text(f'{i:02d} / {len(spec["slides"]):02d}',839,518,80,10,MUTED)
        # Public notes contain sources only. The private spoken script is never embedded.
        slide.notes_slide.notes_text_frame.text='Evidence and code:\n'+'\n'.join(item['sources']+[r['url'] for r in references])
        layouts.append(dict(slide=i,id=key,elements=p.elements))
        pdf.showPage()
    pdf.save();prs.save(ROOT/'presentations'/f'{NAME}.pptx')
    out=ROOT/'outputs/project-story-review';out.mkdir(exist_ok=True)
    (out/'layout.json').write_text(json.dumps(layouts,indent=2)+'\n')
    print('Public deck built:',len(spec['slides']),'slides;',sum(s['seconds'] for s in spec['slides']),'suggested seconds; no spoken script in notes')
    return spec


def demo_link(p,label,path,y):
    url='https://github.com/craptou/Projet_4D_Gaussian_Splatting/blob/main/'+path.relative_to(ROOT).as_posix()
    p.text(label,52,y,856,15,TEAL)
    p.pdf.linkURL(url,(52,H-y-20,908,H-y),relative=0)
    p.slide.shapes[-1].click_action.hyperlink.address=url


def tex_escape(text):
    replacements={'\\':r'\textbackslash{}','&':r'\&','%':r'\%','$':r'\$','#':r'\#','_':r'\_','{':r'\{','}':r'\}','~':r'\textasciitilde{}','^':r'\textasciicircum{}'}
    return ''.join(replacements.get(c,c) for c in text)


def private_script(spec):
    speech=json.loads((PRIVATE/'narration.en.json').read_text(encoding='utf-8'))
    if set(speech)!=set(s['id'] for s in spec['slides']):raise ValueError('Private narration does not match slide IDs')
    content=[r'\documentclass[12pt,a4paper]{article}',r'\usepackage[T1]{fontenc}',
        r'\usepackage[utf8]{inputenc}',r'\usepackage[margin=23mm]{geometry}',
        r'\setlength{\parindent}{0pt}',r'\setlength{\parskip}{0.7em}',r'\linespread{1.12}',
        r'\begin{document}',r'\begin{center}\Large\textbf{Project presentation -- English oral script}\end{center}',
        r'\textit{Private local copy. Target: 10--12 minutes, including short demonstrations.}',r'\bigskip']
    for i,item in enumerate(spec['slides'],1):
        if i>1 and i%2==1:content.append(r'\newpage')
        content.extend([r'\section*{'+tex_escape(f'Slide {i}: '+item['title'])+'}',
            r'\textit{Suggested slide time: '+str(item['seconds'])+r' seconds.}',
            r'\textbf{Main point:} '+tex_escape(item['bullets'][0]),
            tex_escape(speech[item['id']]),r'\medskip'])
    content.append(r'\end{document}')
    path=PRIVATE/'script.en.tex';path.write_text('\n\n'.join(content)+'\n',encoding='utf-8')
    with (PRIVATE/'compilation.txt').open('w',encoding='utf-8') as log:
        for _ in range(2):
            subprocess.run(['pdflatex','--disable-installer','-interaction=nonstopmode','-halt-on-error',
                '-output-directory='+str(PRIVATE),str(path)],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True)
    print('Private LaTeX script compiled:',PRIVATE/'script.en.pdf','words:',sum(len(v.split()) for v in speech.values()))


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--private-script',action='store_true')
    args=parser.parse_args();spec=build()
    if args.private_script:private_script(spec)
