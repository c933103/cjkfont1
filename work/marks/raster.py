"""Check inter-name gaps on actual Pillow/FreeType/RAQM output."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, features
from marks import annotate
import sys

def test(path):
    assert features.check('raqm')
    face = ImageFont.truetype(str(path),100)
    for vertical in (True,False):
        for wave in (True,False):
            s = annotate('李白',wave)+annotate('杜甫',wave)
            im = Image.new('L',(540,540),0)
            draw = ImageDraw.Draw(im)
            if vertical:
                draw.text((120,50),s,fill=255,font=face,anchor='mt',direction='ttb',language='zh')
                # Pillow centres the ink box. Include the entire mark but no Han ink.
                strip = im.crop((60,50,77,450)).transpose(Image.Transpose.TRANSPOSE)
            else:
                draw.text((50,100),s,fill=255,font=face,anchor='ls',direction='ltr',language='zh')
                strip = im.crop((50,114,450,126))
            hits = [strip.crop((x,0,x+1,strip.height)).getextrema()[1]>16 for x in range(400)]
            for a,b in [(9,191),(209,391)]:
                assert all(hits[a:b]),(path,vertical,wave,[i for i in range(a,b) if not hits[i]][:15])
            assert not any(hits[195:205]),(path,vertical,wave,'missing gap')
    print(path.name, 'four raster checks passed')

if __name__=='__main__':
    files = sorted(Path(sys.argv[1]).glob('CJKFont1Marks*.otf'))
    for path in files:
        test(path)
    assert len(files)==6
