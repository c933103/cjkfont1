"""CJKFont1 name/title-mark OpenType prototype for static fonts.

Adds the eleven documented private sequences without allocating PUA characters.
Works on complete full-em spans within one shaping run; refuses glyph overflow
and conflicting pre-existing UVS entries. The caller must select HK/MO/TC/SC.
"""
from copy import deepcopy
from math import sin, pi
from pathlib import Path
import argparse
from fontTools.ttLib import TTFont, TTCollection, newTable
from fontTools.ttLib.tables import otTables as ot
from fontTools.ttLib.tables._c_m_a_p import CmapSubtable
from fontTools.otlLib.builder import (buildLookup, buildSingleSubstSubtable,
                                     buildMultipleSubstSubtable)
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.pens.boundsPen import BoundsPen

REGIONS = ('HK', 'MO', 'TC', 'SC')
UNDERSCORE = 0xFF3F
PAIRS = ((0x300A, 0x300B), (0x3008, 0x3009))
BASES = (UNDERSCORE,) + tuple(c for pair in PAIRS for c in pair)
VS1, VS2, VS3 = 0xFE00, 0xFE01, 0xFE02
SEQUENCES = {(c, v) for c in BASES for v in (VS1, VS2)} | {(UNDERSCORE, VS3)}

class Glyphs:
    def __init__(self, f):
        self.f = f
        self.order = list(f.getGlyphOrder())
        self.used = set(self.order)
        self.cff = 'CFF ' in f
        self.cid = self.cff and hasattr(f['CFF '].cff.topDictIndex[0], 'FDSelect')
        if self.cff:
            self.top = f['CFF '].cff.topDictIndex[0]
            self.strings = self.top.CharStrings
        elif 'glyf' not in f:
            raise ValueError('only static CFF or TrueType outlines supported')
        self.upem = f['head'].unitsPerEm
        self.free = (f'cid{i:05d}' for i in range(1, 65536))
    def append(self, label, source=None, points=None, vertical=False):
        f = self.f
        if len(self.order) >= 65535:
            raise ValueError('no room for mark glyphs: reserve capacity before building')
        name = next(n for n in self.free if n not in self.used) if self.cid else 'ntm.'+label
        if name in self.used:
            raise ValueError('duplicate mark glyph '+name)
        self.used.add(name)
        if source is not None:
            h = f['hmtx'][source]
            v = f['vmtx'][source] if 'vmtx' in f else None
            origin = f['VORG'][source] if 'VORG' in f else None
            if self.cff:
                cs = self.strings[source]
                fd = self.top.FDSelect[self.order.index(source)] if self.cid else None
            else:
                glyph = deepcopy(f['glyf'][source])
        else:
            def draw(p):
                if points:
                    p.moveTo(points[0])
                    for pt in points[1:]: p.lineTo(pt)
                    p.closePath()
            p = BoundsPen(None); draw(p)
            bounds = p.bounds or (0,0,0,0)
            origin = -round(.12*self.upem) if vertical else round(.88*self.upem)
            h = (0, round(bounds[0])); v = (0, origin-round(bounds[3]))
            if self.cff:
                fd = 0 if self.cid else None
                priv = self.top.FDArray[fd].Private if self.cid else self.top.Private
                width = None if getattr(priv,'defaultWidthX',0)==0 else -getattr(priv,'nominalWidthX',0)
                p = T2CharStringPen(width, None); draw(p)
                cs = p.getCharString(priv, f['CFF '].cff.GlobalSubrs)
            else:
                p = TTGlyphPen(None); draw(p); glyph = p.glyph(); glyph.recalcBounds(f['glyf'])
        if self.cff:
            if self.strings.charStringsAreIndexed:
                self.strings.charStrings[name] = len(self.strings.charStringsIndex)
                self.strings.charStringsIndex.append(cs)
            else:
                self.strings.charStrings[name] = cs
            if self.cid: self.top.FDSelect.gidArray.append(fd)
        else: f['glyf'][name] = glyph
        self.order.append(name)
        f['hmtx'][name] = h
        if v is not None and 'vmtx' in f: f['vmtx'][name] = v
        if origin is not None and 'VORG' in f: f['VORG'][name] = origin
        return name
    def finish(self):
        f = self.f
        if self.cff:
            self.top.charset = self.order
            if self.cid: self.top.CIDCount = max(int(n[3:]) for n in self.order[1:])+1
        f.setGlyphOrder(self.order)
        f['maxp'].numGlyphs = len(self.order)
        # The zero-advance mark draws one cell back; retain its ink in font bounds.
        f['head'].xMin = min(f['head'].xMin, -self.upem)
        f['head'].yMin = min(f['head'].yMin, -round(.35*self.upem))
        f['hhea'].minLeftSideBearing = min(f['hhea'].minLeftSideBearing, -self.upem)
        if 'vhea' in f:
            f['vhea'].minTopSideBearing = min(f['vhea'].minTopSideBearing, -self.upem)
        if self.cff and hasattr(self.top,'FontBBox'):
            b = self.top.FontBBox
            self.top.FontBBox = [min(b[0],-self.upem),min(b[1],-.35*self.upem),b[2],max(b[3],self.upem)]


def contour(upem, wave, trim, vertical, level=0):
    lo, hi = -1000+(70 if trim&1 else 0), -(70 if trim&2 else 0)
    def point(x,y):
        if vertical: x,y = y-380,-120-x
        return (round(x*upem/1000),round(y*upem/1000))
    def edge(x, sign):
        return -194 - 90*level + (32*sin(4*pi*x/1000) if wave else 0) + 16*sign
    xs = [lo+(hi-lo)*i/32 for i in range(33)] if wave else [lo,hi]
    return [point(x,edge(x,1)) for x in xs] + [point(x,edge(x,-1)) for x in reversed(xs)]

class Layout:
    def __init__(self,f):
        self.f=f
        if 'GSUB' not in f:
            t=ot.GSUB();t.Version=0x10000;t.ScriptList=ot.ScriptList();t.ScriptList.ScriptRecord=[];t.ScriptList.ScriptCount=0
            t.FeatureList=ot.FeatureList();t.FeatureList.FeatureRecord=[];t.FeatureList.FeatureCount=0
            t.LookupList=ot.LookupList();t.LookupList.Lookup=[];t.LookupList.LookupCount=0
            f['GSUB']=newTable('GSUB');f['GSUB'].table=t
        self.t=f['GSUB'].table
        if getattr(self.t,'FeatureVariations',None): raise ValueError('variable GSUB not supported')
    def cov(self, gs):
        c=ot.Coverage();c.glyphs=sorted(set(gs),key=self.f.getGlyphID);return c
    def add(self, subs, markset=None):
        li=self.t.LookupList.Lookup; i=len(li)
        li.append(buildLookup(subs,table='GSUB',extension=True,markFilterSet=markset));self.t.LookupList.LookupCount=len(li);return i
    def single(self, mapping): return self.add([buildSingleSubstSubtable(mapping)])
    def multiple(self, mapping):
        # Each multiple-substitution subtable uses 16-bit offsets internally.
        items=sorted(mapping.items(),key=lambda x:self.f.getGlyphID(x[0]));return self.add([buildMultipleSubstSubtable(dict(items[i:i+2500])) for i in range(0,len(items),2500)])
    def chain(self, back, inputs, ahead, lookup):
        sub=ot.ChainContextSubst();sub.Format=3
        sub.BacktrackCoverage=[self.cov(g) for g in reversed(back)]
        sub.InputCoverage=[self.cov(g) for g in inputs];sub.LookAheadCoverage=[self.cov(g) for g in ahead]
        rec=ot.SubstLookupRecord();rec.SequenceIndex=0;rec.LookupListIndex=lookup;sub.SubstLookupRecord=[rec]
        return sub
    def reverse(self,mapping,ahead):
        sub=ot.ReverseChainSingleSubst();sub.Format=1;sub.Coverage=self.cov(mapping)
        sub.BacktrackCoverage=[];sub.LookAheadCoverage=[self.cov(g) for g in ahead]
        sub.Substitute=[mapping[g] for g in sub.Coverage.glyphs];return sub
    def feature(self, tag, indices):
        t=self.t; records=t.FeatureList.FeatureRecord
        # Add one record covering every language; existing feature records remain intact.
        old=[i for i,r in enumerate(records) if r.FeatureTag==tag]
        if old:
            for i in old:
                f=records[i].Feature;f.LookupListIndex+=indices;f.LookupCount=len(f.LookupListIndex)
            return
        idx=sum(r.FeatureTag<tag for r in records)
        r=ot.FeatureRecord();r.FeatureTag=tag;r.Feature=ot.Feature();r.Feature.FeatureParams=None;r.Feature.LookupListIndex=list(indices);r.Feature.LookupCount=len(indices)
        records.insert(idx,r);t.FeatureList.FeatureCount=len(records)
        if not t.ScriptList.ScriptRecord:
            sr=ot.ScriptRecord();sr.ScriptTag='DFLT';sr.Script=ot.Script();sr.Script.LangSysRecord=[];sr.Script.LangSysCount=0
            ls=ot.LangSys();ls.LookupOrder=None;ls.ReqFeatureIndex=65535;ls.FeatureIndex=[];ls.FeatureCount=0;sr.Script.DefaultLangSys=ls
            t.ScriptList.ScriptRecord=[sr];t.ScriptList.ScriptCount=1
        for sr in t.ScriptList.ScriptRecord:
            for l in [sr.Script.DefaultLangSys]+[r.LangSys for r in sr.Script.LangSysRecord]:
                if l is None:continue
                l.FeatureIndex=sorted([n+(n>=idx) for n in l.FeatureIndex]+[idx]);l.FeatureCount=len(l.FeatureIndex)
                if idx<=l.ReqFeatureIndex<65535:l.ReqFeatureIndex+=1


def mark_sets(f, states, empty):
    if 'GDEF' not in f:
        f['GDEF']=newTable('GDEF');d=ot.GDEF();d.Version=0x10002
        d.GlyphClassDef=d.AttachList=d.LigCaretList=d.MarkAttachClassDef=None
        d.MarkGlyphSetsDef=None;f['GDEF'].table=d
    d=f['GDEF'].table;d.Version=max(d.Version,0x10002)
    if d.GlyphClassDef is None:d.GlyphClassDef=ot.ClassDef();d.GlyphClassDef.classDefs={}
    if getattr(d,'MarkGlyphSetsDef',None) is None:
        d.MarkGlyphSetsDef=ot.MarkGlyphSetsDef();d.MarkGlyphSetsDef.MarkSetTableFormat=1;d.MarkGlyphSetsDef.Coverage=[]
    sets=d.MarkGlyphSetsDef.Coverage
    d.GlyphClassDef.classDefs[empty]=3
    indices=[]
    for _,_,p,ms,vm in states:
        own=[p]+ms+vm
        for n in own:d.GlyphClassDef.classDefs[n]=3
        cov=ot.Coverage();cov.glyphs=sorted(own,key=f.getGlyphID)
        indices.append(len(sets));sets.append(cov)
    d.MarkGlyphSetsDef.MarkSetCount=len(sets)
    return indices


def install(f, region, marked_default=False):
    if region not in REGIONS: raise ValueError('region not eligible')
    cmap=f.getBestCmap()
    if not set(BASES)<=set(cmap): raise ValueError('all five delimiter bases must be in one font part')
    oldseq={(cp,vs) for t in f['cmap'].tables if t.format==14 for vs,rs in t.uvsDict.items() for cp,_ in rs}
    if SEQUENCES & oldseq: raise ValueError('conflicting or already installed UVS pairs')
    g=Glyphs(f);initial_count=len(g.order); originals={c:cmap[c] for c in BASES}; em=g.upem
    # All full-em glyphs, including existing IVS-selected glyphs, are eligible.
    full=[n for n in g.order[1:] if f['hmtx'][n][0]==em and ('vmtx' not in f or f['vmtx'][n][0]==em)]
    state=[]; uv={}; restores={}; nominal={}; literal={}
    for i,(a,b) in enumerate(((UNDERSCORE,UNDERSCORE),)+PAIRS):
        op=g.append(f'o{i}',source=originals[a]);cl=g.append(f'c{i}',source=originals[b]);candidate=g.append(f'p{i}')
        marks=[g.append(f'm{i}{j}',points=contour(em,i!=0,j,False,int(i==1))) for j in range(4)]
        vm=[g.append(f'v{i}{j}',points=contour(em,i!=0,j,True,int(i==1)),vertical=True) for j in range(4)]
        state.append((op,cl,candidate,marks,vm)); restores.update({op:originals[a],cl:originals[b]})
        if i==0:
            uv[a,VS1]=op; uv[b,VS2]=cl;nominal[a]=op
            glyph=g.append('literal',source=originals[a]);uv[a,VS3]=glyph;literal[glyph]=originals[a]
        else:
            uv[a,VS1]=op;uv[b,VS1]=cl;nominal[a]=op;nominal[b]=cl
            for c in (a,b):
                glyph=g.append(f'literal{c:x}',source=originals[c]);uv[c,VS2]=glyph;literal[glyph]=originals[c]
    # A bare underscore in default mode is its own glyph, initially an opener.
    bare=g.append('bare',source=originals[UNDERSCORE]);restores[bare]=originals[UNDERSCORE];nominal[UNDERSCORE]=bare
    empty=g.append('empty');g.finish()
    for t in f['cmap'].tables:
        if marked_default and t.isUnicode() and t.format!=14:
            t.cmap.update({c:n for c,n in nominal.items() if c in t.cmap})
    subtables=[t for t in f['cmap'].tables if t.format==14]
    if len(subtables)>1: raise ValueError('multiple UVS tables')
    if not subtables:
        t=CmapSubtable.newSubtable(14);t.platformID,t.platEncID,t.language=0,5,0xff;t.cmap={};t.uvsDict={};f['cmap'].tables.append(t)
    else:t=subtables[0]
    for (c,v),n in sorted(uv.items()):t.uvsDict.setdefault(v,[]).append((c,n))
    for entries in t.uvsDict.values():entries.sort()
    l=Layout(f);steps=[];rules=[];full=set(full)-set(originals.values())
    # ccmp restores literal delimiters after the source vertical lookup may
    # already have run. Reapply only their known vertical single substitutions.
    source_vertical={}
    for rec in l.t.FeatureList.FeatureRecord:
        if rec.FeatureTag in ('vert','vrt2'):
            for idx in rec.Feature.LookupListIndex:
                for sub in l.t.LookupList.Lookup[idx].SubTable:
                    sub=getattr(sub,'ExtSubTable',sub)
                    source_vertical.update({k:v for k,v in getattr(sub,'mapping',{}).items() if k in originals.values()})
    # Process inner levels first. Mark filtering makes their zero-advance
    # line segments and hidden delimiters transparent to enclosing levels.
    # Use a second baseline for the primary title so both waves remain visible.
    filters=mark_sets(f,state,empty)
    full |= set(originals.values()) | set(literal)
    for i in (0,2,1):
        op,cl,cand,ms,vm=state[i]
        starts=[op]+([bare] if i==0 and marked_default else [])
        contents=full | {n for j,(a,b,*_) in enumerate(state) if j!=i for n in (a,b)}
        markset=filters[i];rules=[]
        if i==0 and marked_default:
            rules.append(l.chain([[cand,op]],[[bare]],[],l.single({bare:cl})))
        rule=l.multiple({n:[n,cand] for n in contents})
        rules.append(l.chain([starts+[cand]],[contents],[],rule))
        steps.append(l.add(rules,markset))
        steps.append(l.add([l.reverse({cand:ms[2]},[[cl]]),l.reverse({cand:ms[0]},[contents,[ms[0],ms[2]]])],markset))
        steps.append(l.add([l.chain([starts,contents],[[ms[0],ms[2]]],[],l.single({ms[0]:ms[1],ms[2]:ms[3]}))],markset))
        steps.append(l.add([l.chain([[ms[2],ms[3]]],[[cl]],[],l.single({cl:empty})),l.chain([], [starts], [contents,[ms[1],ms[3]]],l.single({n:empty for n in starts}))],markset))
    steps.append(l.single({**restores,**literal,**{p:empty for _,_,p,_,_ in state}}))
    l.feature('ccmp',steps)
    vlookup=l.single({**source_vertical,**{n:v for _,_,_,ms,vm in state for n,v in zip(ms,vm)}})
    l.feature('vert',[vlookup]);l.feature('vrt2',[vlookup])
    return {'sequences':len(uv),'new_glyphs':len(g.order)-initial_count,'glyphs':len(g.order)}


def rename(f):
    tab=f['name'];suffix=' Name and Title Mark'
    for rec in list(tab.names):
        if rec.nameID in (1,4,16,21):
            value=rec.toUnicode();value=value.replace(' Part ',suffix+' Part ',1) if ' Part ' in value else value+suffix
        elif rec.nameID in (3,6):
            old=rec.toUnicode();value=old+'-NTM'
            if rec.nameID==6 and len(value)>63:
                from hashlib import sha256
                value=old[:46]+'-'+sha256(old.encode()).hexdigest()[:10]+'-NTM'
        else:continue
        tab.setName(value,rec.nameID,rec.platformID,rec.platEncID,rec.langID)
    if 'CFF ' in f:
        top=f['CFF '].cff.topDictIndex[0];ps=tab.getDebugName(6)
        f['CFF '].cff.fontNames[0]=ps
        if hasattr(top,'FamilyName'):top.FamilyName=tab.getDebugName(1)
        if hasattr(top,'FullName'):top.FullName=tab.getDebugName(4)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('output',type=Path);p.add_argument('region',choices=REGIONS);p.add_argument('--face',type=int,default=0);p.add_argument('--marked-default',action='store_true');a=p.parse_args()
    f=TTFont(a.source,fontNumber=a.face,recalcBBoxes=False,recalcTimestamp=False);install(f,a.region,a.marked_default)
    if a.marked_default:rename(f)
    a.output.parent.mkdir(parents=True,exist_ok=True);f.save(a.output)

if __name__=='__main__':main()
