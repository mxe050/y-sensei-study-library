#!/usr/bin/env python3
"""Stage OralCare Navi without touching the published library or source repository."""
from pathlib import Path
import argparse, hashlib, json, os, re, shutil, subprocess, tempfile

SOURCE = 'https://github.com/mxe050/Oral-Care-app.git'
COMMIT = '5cb6807a04a7892379a95b4ef257c58e54fcde9d'
BASE = '/special/oral-care/'
MEDIA = {
 'images/tongue/溝圧痕があるが湿潤正常.jpg': (162152,'8e651b753a666cf47cc01a1bac70ff110d30ac6a'),
 'images/tongue/舌扁桃正常.jpg': (145148,'7f450ab69d2649202cdd7345a954b4a4e71c3993'),
 'images/tongue/舌潰瘍病的.jpg': (125083,'087d0c8e2d16a7a8c7993d2089a9b5e7cccf514e'),
 'images/tongue/舌白色パッチ病的.jpg': (92371,'cc9541599dab6251e7e7aaf5c929bee99592f726'),
 'images/tongue/舌苔やや不良.jpg': (287663,'92da94dbd85f3d1bb0961d9ec769f6edfeb6a8c0'),
 'images/tongue/舌赤みが強い光沢やや不良.jpg': (407240,'1cd14cf45145e00e018e5c881fe703e458d37e4b'),
 'videos/meal-care/ng1.mp4': (280572,'8511249c42320325b328be86c107e0c0c99a1023'),
 'videos/meal-care/ng2.mp4': (8255648,'9817e71f4c1d4e53a705cb4ce2f1dc09b6c18279'),
 'videos/meal-care/ng3.mp4': (3347723,'9aa8f230649779ddd673a419bf184e13b8fd7fb9'),
 'videos/meal-care/ng4.mp4': (1267535,'6f9470aef6fbe26750e2280660392690765848eb'),
}

def run(*args, cwd=None, env=None, capture=False):
    return subprocess.run(list(map(str,args)), cwd=cwd, env=env, check=True,
        text=True, stdout=subprocess.PIPE if capture else None).stdout

def check_media(root):
    records=[]
    for name,(size,sha) in MEDIA.items():
        b=(root/name).read_bytes()
        actual=hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()
        if (len(b),actual)!=(size,sha):
            raise RuntimeError('Media mismatch: '+name)
        records.append({'path':name,'bytes':size,'git_blob_sha1':sha,'sha256':hashlib.sha256(b).hexdigest()})
    return records

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    out=a.out.resolve()
    if out.exists():
        raise RuntimeError('Refusing to overwrite staging directory')
    with tempfile.TemporaryDirectory(prefix='oral-care-stage-') as t:
        repo=Path(t)/'source'
        run('git','clone','--no-checkout','--',SOURCE,repo)
        run('git','checkout','--detach',COMMIT,cwd=repo)
        if run('git','rev-parse','HEAD',cwd=repo,capture=True).strip()!=COMMIT:
            raise RuntimeError('Source commit mismatch')
        check_media(repo/'public')
        out.mkdir(parents=True)
        # Preserve the exact original source (all tracked files; not full Git history).
        run('git','archive','--format=tar.gz','--output',out/'original-source.tar.gz',COMMIT,cwd=repo)
        html=repo/'index.html'
        h=html.read_text(encoding='utf-8')
        anchor='    <div id="root"></div>'
        if h.count(anchor)!=1 or 'y-study-return' in h:
            raise RuntimeError('Unexpected index.html')
        h=h.replace(anchor,'    <nav class="y-study-return" aria-label="公開書斎へのナビゲーション"><a href="/#catalog">← Y先生文献の書斎に戻る</a></nav>\n'+anchor)
        html.write_text(h,encoding='utf-8')
        css=repo/'src/index.css'
        css.write_text(css.read_text(encoding='utf-8')+'\n.y-study-return{padding:.5rem 1rem;background:#ecfdf5;border-bottom:1px solid #a7d8d1}.y-study-return a{color:#0f766e;font-weight:600;text-decoration:underline}.dark .y-study-return{background:#134e4a}.dark .y-study-return a{color:#ccfbf1}\n',encoding='utf-8')
        config=repo/'vite.config.ts'
        s=config.read_text(encoding='utf-8')
        missing=[x for x in ['icons/icon-192.png','icons/icon-512.png','icons/icon-maskable-512.png'] if not (repo/'public'/x).exists()]
        icon_note='Original icons retained'
        if missing:
            if len(missing)!=3 or not (repo/'public/favicon.svg').is_file():
                raise RuntimeError('Unexpected PWA icon configuration')
            s,n=re.subn(r"icons: \[\s*\{ src: 'icons/icon-192\.png'.*?\],","icons: [{ src: 'favicon.svg', sizes: 'any', type: 'image/svg+xml', purpose: 'any' }],",s,flags=re.S)
            if n!=1: raise RuntimeError('PWA manifest patch mismatch')
            config.write_text(s,encoding='utf-8')
            icon_note='Original PNG manifest icons missing; reuse existing favicon.svg; browser installation requires testing'
        env=dict(os.environ,BASE_URL=BASE)
        run('npm','ci',cwd=repo,env=env)
        run('npm','run','build',cwd=repo,env=env)
        dist=repo/'dist'
        media=check_media(dist)
        rendered=(dist/'index.html').read_text(encoding='utf-8')
        if 'href="/#catalog"' not in rendered:
            raise RuntimeError('Missing return link')
        assets=re.findall(r'(?:src|href)="([^"\s]+\.(?:js|css)(?:\?[^"\s]*)?)"',rendered)
        if not any(x.startswith(BASE) and '.js' in x for x in assets):
            raise RuntimeError('Missing expected base URL')
        for asset in assets:
            if asset.startswith('/') and (not asset.startswith(BASE) or not (dist/asset[len(BASE):].split('?')[0]).is_file()):
                raise RuntimeError('Invalid asset path: '+asset)
        manifest=json.loads((dist/'manifest.webmanifest').read_text(encoding='utf-8'))
        for key in ('scope','start_url'):
            v=manifest.get(key,'./')
            if v not in ('./','.') and not v.startswith(BASE):
                raise RuntimeError('Manifest scope violation: '+v)
        for icon in manifest.get('icons',[]):
            src=icon['src']
            if src.startswith('/') and not src.startswith(BASE):
                raise RuntimeError('Manifest icon outside prefix')
            rel=src[len(BASE):] if src.startswith(BASE) else src.removeprefix('./')
            if not (dist/rel).is_file(): raise RuntimeError('Missing icon')
        if not (dist/'sw.js').is_file(): raise RuntimeError('Missing SW')
        shutil.copytree(dist,out/'special'/'oral-care')
        report={'source_commit':COMMIT,'base':BASE,'media':media,'assets':assets,
          'icon_note':icon_note,'original_archive_sha256':hashlib.sha256((out/'original-source.tar.gz').read_bytes()).hexdigest(),
          'status':'Static build and checks only; NOT deployed; browser/media playback tests pending'}
        (out/'build-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__': main()
