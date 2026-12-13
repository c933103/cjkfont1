"""Fail on conflicts or incomplete inputs. Parse data as text, never as code."""
import hashlib
import json
from pathlib import Path
import re
import sys
from urllib.parse import quote
from urllib.request import urlopen
from marks import check_codes

def points(path, text):
    if path.endswith('UTF32-H'):
        data = set()
        for block in re.findall(r'begin(?:cidchar|cidrange)(.*?)endcid', text, re.S):
            for lo, hi in re.findall(r'<([\da-fA-F]{8})>\s*(?:<([\da-fA-F]{8})>)?\s*\d+',block):
                data.update(range(int(lo,16),int(hi or lo,16)+1))
        if 'usecmap' in text:
            raise ValueError('resolve inherited CMap before accepting')
        return data
    if path.endswith('.txt'):
        return {int(row.split()[-1],16) for row in text.splitlines() if row.strip()}
    return {int(x,16) for x in re.findall(r'U\+([0-9A-Fa-f]{4,6})\b',text)}

def run(cache):
    cache.mkdir(parents=True,exist_ok=True)
    for item in json.loads(Path(__file__).with_name('sources.json').read_text()):
        file = cache / item['blob']
        if not file.exists():
            url = 'https://raw.githubusercontent.com/{repo}/{ref}/'.format(**item) + quote(item['path'])
            with urlopen(url,timeout=60) as stream:
                file.write_bytes(stream.read())
        raw = file.read_bytes()
        if hashlib.sha1(b'blob %d\0'%len(raw)+raw).hexdigest()!=item['blob']:
            raise ValueError('unexpected source bytes: '+item['path'])
        used = points(item['path'],raw.decode('utf-8-sig'))
        if len(used)<1000:
            raise ValueError('empty or malformed mapping')
        check_codes(used, item['path'])
        print(item['path'],len(used),'values, zero conflicts')
    try:
        check_codes({0x103D6D}, 'negative control')
    except ValueError:
        print('Synthetic collision rejected')
    else:
        raise RuntimeError('broken collision detection')

if __name__ == '__main__':
    run(Path(sys.argv[1]))
