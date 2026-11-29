import concurrent.futures, hashlib, json, re, subprocess, urllib.parse
from pathlib import Path

SITE = 'https://y-sensei-study-library.mxe05064.chatgpt.site'
manifest = json.loads(Path('recovery-manifest.json').read_text())
files = manifest['objects']

def download(path):
    local = Path(path)
    assert not local.is_absolute() and '..' not in local.parts
    if path.startswith('articles/'):
        source = '/api/articles/' + local.parts[1] + '/content'
    elif path == 'catalog.json':
        source = '/api/catalog'
    elif path == 'special/orofacial-pain/index.html':
        source = '/special/orofacial-pain/'
    else:
        assert path.startswith('special/orofacial-pain/')
        source = '/' + urllib.parse.quote(path)
    local.parent.mkdir(parents=True, exist_ok=True)
    response = subprocess.run(['curl', '--fail', '--silent', '--show-error', '--retry', '4', '--max-time', '100', SITE + source, '-o', path, '-w', '%{http_code} %{content_type} %{url_effective}'], check=True, capture_output=True, text=True)
    data = local.read_bytes()
    entry = files[path]
    if len(data) != entry['bytes'] or hashlib.sha256(data).hexdigest() != entry['sha256'] or hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest() != entry['gitBlobSha1']:
        landing = re.search(br'<title[^>]*>([^<]{1,120})</title>', data[:16000], re.I)
        print(f"Mismatch: {path}; {response.stdout}; bytes={len(data)}; sha256={hashlib.sha256(data).hexdigest()}; title={landing.group(1) if landing else None}", flush=True)
        raise ValueError('Published data differs from the verified recovery point: ' + path)

with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
    list(pool.map(download, files))
print(f"Verified {len(files)} objects against the pre-change production snapshot")
