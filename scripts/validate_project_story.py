"""Check the public deck and, when present, the ignored local LaTeX script."""
import hashlib,json,re,subprocess
from pathlib import Path
from zipfile import ZipFile
from PIL import Image
from pptx import Presentation
import pypdfium2 as pdfium
from presentation_functions import resolve

ROOT=Path(__file__).resolve().parents[1]

def main():
    name='project-story-2026-12-03.en';private=ROOT/'presentations/private-oral-2026-12-03'
    spec=json.loads((ROOT/'presentations'/f'{name}.json').read_text())
    prs=Presentation(ROOT/'presentations'/f'{name}.pptx')
    doc=pdfium.PdfDocument(ROOT/'presentations'/f'{name}.pdf')
    assert len(prs.slides)==len(doc)==len(spec['slides'])==16
    seconds=sum(s['seconds'] for s in spec['slides']);assert 600<=seconds<=720
    expected=['goal','baseline','gaussians','learning','cameras','time','acquisition','limits','masks','geometry','alternatives','freezing','density','motion','virtual','conclusion']
    assert [s['id'] for s in spec['slides']]==expected
    refs=[resolve(r) for s in spec['slides'] for r in s.get('functions',[])]
    out=ROOT/'outputs/project-story-review';out.mkdir(exist_ok=True)
    overview=Image.new('RGB',(4*480,4*270),'white')
    public_text=[]
    for i,(slide,page,item) in enumerate(zip(prs.slides,doc,spec['slides'])):
        text=page.get_textpage().get_text_range();public_text.append(text)
        assert item['title'][:20] in text
        assert not re.search(r'Course:|\bpp\.',text,re.I)
        assert 'notes' not in item and 'script' not in item
        assert slide.notes_slide.notes_text_frame.text.startswith('Evidence and code:')
        for shape in slide.shapes:
            assert shape.left>=0 and shape.top>=0 and shape.left+shape.width<=prs.slide_width+100 and shape.top+shape.height<=prs.slide_height+100
        for source in item['sources']:assert (ROOT/source).exists()
        bitmap=page.render(scale=1);bitmap.to_pil().save(out/f'slide-{i+1:02d}.png')
        overview.paste(bitmap.to_pil().resize((480,270)),((i%4)*480,(i//4)*270));bitmap.close()
    overview.save(out/'overview.jpg',quality=94)
    with ZipFile(ROOT/'presentations'/f'{name}.pptx') as package:
        assert not any(n.endswith('.mp4') for n in package.namelist())
        notes=' '.join(package.read(n).decode('utf-8') for n in package.namelist() if n.startswith('ppt/notesSlides/') and n.endswith('.xml'))
    local_script=False;private_pages=None
    if (private/'narration.en.json').exists():
        speech=json.loads((private/'narration.en.json').read_text())
        assert all(body not in notes and body not in ' '.join(public_text) for body in speech.values())
        for filename in ['narration.en.json','script.en.tex','script.en.pdf']:
            subprocess.run(['git','check-ignore','--quiet',str(private/filename)],cwd=ROOT,check=True)
            tracked=subprocess.check_output(['git','ls-files','--',str(private/filename)],cwd=ROOT)
            assert not tracked
        script=pdfium.PdfDocument(private/'script.en.pdf');private_pages=len(script)
        assert private_pages==8
        for i,page in enumerate(script):
            text=page.get_textpage().get_text_range()
            assert f'Slide {i*2+1}:' in text and f'Slide {i*2+2}:' in text
            page.render(scale=1).to_pil().save(out/f'private-script-{i+1:02d}.png')
        log=(private/'script.en.log').read_text(errors='replace')
        assert 'pdfTeX' in log and 'Overfull' not in log
        local_script=True
    result=dict(slides=16,nominal_seconds=seconds,function_references=len(refs),
        slide_order_verified=True,slide_bounds_checked=True,pdf_pages_rendered=16,
        no_embedded_movies=True,public_notes_sources_only=True,private_script_checked_locally=local_script,
        private_script_pages=private_pages,private_latex_compilation_verified=local_script,
        private_script_ignored_and_untracked=local_script,
        pptx_sha256=hashlib.sha256((ROOT/'presentations'/f'{name}.pptx').read_bytes()).hexdigest())
    (ROOT/'docs/evidence/project-story-validation-2026-12-03.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
