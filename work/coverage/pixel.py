"""Compose authored native-cell components and check every target against its HK source CID."""
import csv
from pathlib import Path
import sys

from PIL import Image, ImageDraw
from fontTools.ttLib import TTFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0,str(HERE.parent/'formats'))
from bitmap import main as make_fonts


def designs():
    result = {n:{} for n in (8,10,12)}
    for line in (HERE/'pixel-components.txt').read_text().splitlines():
        if not line or line.startswith('#'):
            continue
        key,*commands=line.split('|')
        role,ch=key.split()
        for size,command in zip(result,commands,strict=True):
            width={'L':size//2-1,'R':size//2,'F':size}[role]
            im=Image.new('1',(width,size))
            draw=ImageDraw.Draw(im)
            for stroke in command.split():
                points=[(int(p[0],16),int(p[1],16)) for p in stroke.split('.')]
                assert all(0<=x<width and 0<=y<size for x,y in points),(key,size,points)
                if len(points)==1:
                    draw.point(points[0],fill=1)
                else:
                    draw.line(points,fill=1)
            rows=tuple(''.join('#' if im.getpixel((x,y)) else '.' for x in range(width)) for y in range(size))
            assert key not in result[size]
            result[size][key]=rows
    return result


def grids(out,ttc,recipes):
    out.mkdir(parents=True,exist_ok=True)
    with TTFont(ttc,fontNumber=4) as f:
        cmap=f.getBestCmap()
        rows=list(csv.DictReader(recipes.open(),delimiter='\t'))
        art=designs()
        for n,parts in art.items():
            prior=(ROOT/f'work/formats/grids/HK-{n}.txt').read_text()
            pictures={ord(block[0]):tuple(block.splitlines()[1:]) for block in prior.strip().split('\n\n')}
            for key,shape in parts.items():
                if key.startswith('F '):
                    cp=ord(key[-1])
                    assert cp in cmap and cp not in pictures
                    pictures[cp]=shape
            for row in rows:
                cp=int(row['target'],16)
                assert cmap[cp]==row['hk_cid'] and cp not in pictures
                left=parts['L '+row['left']]
                right=parts['R '+row['right']]
                pictures[cp]=tuple(l+'.'+r for l,r in zip(left,right))
            unique={}
            for cp,shape in pictures.items():
                if shape in unique:
                    raise ValueError(f'{n}px collision U+{cp:04X}/U+{unique[shape]:04X}')
                unique[shape]=cp
            (out/f'HK-{n}.txt').write_text('\n\n'.join(chr(cp)+'\n'+'\n'.join(grid) for cp,grid in sorted(pictures.items()))+'\n')
    return len(pictures)
