// Compile a list of unencoded form IDs into simple quadratic glyphs.
// Input is a line of requested IDs followed by the editable stroke TSV.
const fs = require('node:fs');
const { Kage, Polygons } = require('@kurgm/kage-engine');
const [, , family, weight] = process.argv;
const gothic = family === 'Sans';
const engine = new Kage();
engine.kShotai = gothic ? engine.kGothic : engine.kMincho;
engine.kUseCurve = true;

const [ids, header, ...rows] = fs.readFileSync(0, 'utf8').trimEnd().split('\n');
const roots = new Map();
const names = new Set();
const components = new Set();
for (const row of rows) {
    const [id, name, strokes] = row.split('\t');
    if (!strokes || names.has(name) || roots.has(id)) throw Error(row);
    roots.set(id, name);
    names.add(name);
    engine.kBuhin.push(name, strokes);
    for (const stroke of strokes.split('$')) {
        const fields = stroke.split(':');
        if (+fields[0] === 99) components.add(fields[7]);
    }
}
for (const name of components) {
    if (!names.has(name)) throw Error('Missing component ' + name);
}

// Width is half the stroke in the 200-unit skeleton. Ease the gain on dense
// characters so adjacent stems keep a white channel at heavier weights.
const widths = {
    100: 2.3, 200: 3.6, 300: 4.7, 350: 5.4, 400: 6.3,
    500: 7.2, 600: 8.0, 700: 9.0, 900: 10.7,
};
function draw(name) {
    const strokes = engine.getEachStrokes(engine.kBuhin.search(name));
    const override=JSON.parse(process.env.CAAPH_OVERRIDES || '{}')[name] || {};
    if(override.outerBottomShift){
      const delta=override.outerBottomShift, st=strokes[12];
      if(strokes.length!==13||st.y1!==st.y2||!Number.isFinite(delta)||Math.abs(delta)>3)throw Error("outer bottom shift");
      st.y1+=delta;st.y2+=delta;
    }
    if(override.innerWidthExpansion){
      const [left,right]=override.innerWidthExpansion,[l,t,r,b]=strokes.slice(5,9);
      if(strokes.length!==13||l.x1!==l.x2||r.x1!==r.x2||t.x1!==l.x1||t.x2!==r.x1||b.x1!==l.x1||b.x2!==r.x1||![left,right].every(n=>Number.isFinite(n)&&n>=0&&n<=4))throw Error("inner width expansion");
      l.x1-=left;l.x2-=left;r.x1+=right;r.x2+=right;t.x1-=left;t.x2+=right;b.x1-=left;b.x2+=right;
    }
    if(override.innerHeightExpansion){
      if(strokes.length!==13)throw Error("root count");
      const [up,down]=override.innerHeightExpansion;
      if(![up,down].every(n=>Number.isFinite(n)&&n>=0&&n<=6))throw Error("unsafe height expansion");
      const [l,t,r,b]=strokes.slice(5,9);
      if(l.x1!==l.x2||r.x1!==r.x2||t.y1!==t.y2||b.y1!==b.y2||l.y1!==t.y1||r.y1!==t.y1||l.y2!==b.y1||r.y2!==b.y1)throw Error("unexpected closed inner topology");
      l.y1-=up;r.y1-=up;t.y1-=up;t.y2-=up;
      l.y2+=down;r.y2+=down;b.y1+=down;b.y2+=down;
    }
    if(override.innerTerminalTrim){
      if(strokes.length!==13)throw Error("root count");
      for (const [i,trim] of [[5,override.innerTerminalTrim[0]],[7,override.innerTerminalTrim[1]]]){
        const st=strokes[i];if(st.x1!==st.x2||st.y2<=st.y1||trim<0||trim>=st.y2-st.y1)throw Error("unexpected inner member");
        st.y2-=trim;
      }
    }
    const scale=Number(override.scale ?? process.env.CAAPH_SCALE ?? 1), dense=Number(override.densityPenalty ?? process.env.CAAPH_DENSE ?? 0);
    const width = widths[weight] * scale / (1 + Math.max(0, strokes.length - 10) * (0.016 + weight / 65000 + dense));
    const font = engine.kFont;
    font.kWidth = width;
    font.kMinWidthT = Math.max(3.2, width * 1.22);
    font.kMinWidthU = font.kMinWidthY = width * 0.37;
    font.kAdjustTateStep = Math.min(4, Math.floor(font.kMinWidthT - 1));
    const locked=override.lockedOuterCaps;
    if(locked && (!Array.isArray(locked)||locked.length!==13||!locked.every(n=>Number.isFinite(n)&&n>0&&n<=20)))throw Error("invalid outer caps");
    const capFor=(i,defaultWidth)=>locked && !(i>=5&&i<=8) ? locked[i] : defaultWidth;
    const paths = new Polygons();
    if (!gothic || !Number(override.clearance ?? process.env.CAAPH_CLEARANCE)) {
        const dd=font.getDrawers(strokes);for(let i=0;i<dd.length;i++){font.kWidth=capFor(i,width);const before=paths.array.length;dd[i](paths);console.error(JSON.stringify({stroke:i,contours:[before,paths.array.length],cap:font.kWidth,segments:strokes[i].getControlSegments()}));}font.kWidth=width;
    } else {
        // A common half-width ignores the geometry of close parallel stems.
        // Constrain only an overlapping, near-parallel pair; retain the
        // original centerlines and contour order. No variant-specific rules.
        const gap=Number(override.clearance ?? process.env.CAAPH_CLEARANCE);
        const getSegments=()=>strokes.flatMap((st,i)=>st.getControlSegments().flatMap(([x1,y1,x2,y2])=>{
            const dx=Math.abs(x2-x1),dy=Math.abs(y2-y1);
            if(dx>=8&&dy<=1.5)return [{i,axis:0,p:(y1+y2)/2,lo:Math.min(x1,x2),hi:Math.max(x1,x2)}];
            if(dy>=8&&dx<=1.5)return [{i,axis:1,p:(x1+x2)/2,lo:Math.min(y1,y2),hi:Math.max(y1,y2)}];
            return [];
        }));
        const go=Number(override.shift ?? process.env.CAAPH_SHIFT ?? 0);
        if(go>0){
            // Shared monotone coordinate warp: same original coordinate always
            // moves to the same location; connected endpoints stay connected.
            // Max movement is bounded in 200-unit KAGE coordinates.
            const initial=getSegments();
            const warp=(axis)=>{
                const seg=initial.filter(x=>x.axis===axis),pos=[...new Set(seg.map(x=>x.p))].sort((a,b)=>a-b);
                if(pos.length<2)return x=>x;
                const ix=new Map(pos.map((v,i)=>[v,i])),q=pos.slice(),constraints=[];
                for(let a=0;a<seg.length;a++)for(let b=a+1;b<seg.length;b++){
                    const A=seg[a],B=seg[b];if(A.i===B.i)continue;
                    const d=Math.abs(A.p-B.p),overlap=Math.min(A.hi,B.hi)-Math.max(A.lo,B.lo);
                    if(d<3||d>=2*width+gap||overlap<Math.max(4,.3*Math.min(A.hi-A.lo,B.hi-B.lo)))continue;
                    constraints.push([Math.min(ix.get(A.p),ix.get(B.p)),Math.max(ix.get(A.p),ix.get(B.p)),Math.min(2*width+gap,d+2*go)]);
                }
                // Keep all existing centerline orders; a gap without a
                // parallel constraint may compress only up to 35%.
                for(let i=1;i<pos.length;i++)constraints.push([i-1,i,Math.max(.3,(pos[i]-pos[i-1])*.65)]);
                const lo=pos.map(v=>v-go),hi=pos.map(v=>v+go);
                for(let t=0;t<48;t++)for(const [a,b,d] of constraints){
                    let need=d-(q[b]-q[a]); if(need<=.001)continue;
                    let L=Math.min(need/2,q[a]-lo[a]),R=Math.min(need-L,hi[b]-q[b]);
                    L=Math.min(need-R,q[a]-lo[a]); q[a]-=L;q[b]+=R;
                }
                // If strict global ordering is not feasible, keep the
                // original axis rather than altering the stroke topology.
                if(q.some((v,i)=>i&&v<=q[i-1]))return x=>x;
                return x=>{
                    if(!Number.isFinite(x))return x;
                    if(x<=pos[0])return x+q[0]-pos[0];
                    if(x>=pos.at(-1))return x+q.at(-1)-pos.at(-1);
                    let b=1;while(pos[b]<x)b++;
                    const t=(x-pos[b-1])/(pos[b]-pos[b-1]);return q[b-1]+t*(q[b]-q[b-1]);
                };
            };
            const wy=warp(0),wx=warp(1);
            for(const st of strokes)for(let j=1;j<=4;j++){
                st['x'+j]=wx(st['x'+j]);st['y'+j]=wy(st['y'+j]);
            }
        }
        const segments=getSegments();
        const caps=strokes.map(()=>width);
        for(let a=0;a<segments.length;a++)for(let b=a+1;b<segments.length;b++){
            const A=segments[a],B=segments[b];
            if(A.i===B.i||A.axis!==B.axis)continue;
            const separation=Math.abs(A.p-B.p);
            if(separation<3||separation>=2*width+gap)continue;
            const overlap=Math.min(A.hi,B.hi)-Math.max(A.lo,B.lo);
            if(overlap<Math.max(4,0.3*Math.min(A.hi-A.lo,B.hi-B.lo)))continue;
            const limit=Math.max(width*0.4,(separation-gap)/2);
            caps[A.i]=Math.min(caps[A.i],limit);
            caps[B.i]=Math.min(caps[B.i],limit);
        }
        // Parallel diagonal controls need clearance too. Conservatively skip
        // actual intersections and end-touching segments; cap the whole
        // participating stroke only when a substantial overlapping channel is
        // present. Keep the existing axis rule unchanged. A separate
        // candidate experiment; no glyph-specific edits.
        if(Number(override.oblique ?? process.env.CAAPH_OBLIQUE ?? 0)){
          const oblique=strokes.flatMap((st,i)=>st.getControlSegments().flatMap(([x1,y1,x2,y2])=>{
            const dx=x2-x1,dy=y2-y1,len=Math.hypot(dx,dy);
            if(len<8)return [];
            return [{i,x1,y1,x2,y2,dx,dy,len,ax:Math.min(Math.abs(dx),Math.abs(dy))<=1.5}];
          }));
          for(let a=0;a<oblique.length;a++)for(let b=a+1;b<oblique.length;b++){
            const A=oblique[a],B=oblique[b];if(A.i===B.i||(A.ax&&B.ax))continue;
            if(Math.abs((A.dx*B.dx+A.dy*B.dy)/(A.len*B.len))<.985)continue;
            const ux=A.dx/A.len,uy=A.dy/A.len,nx=-uy,ny=ux;
            const tx=(x,y)=>(x-A.x1)*ux+(y-A.y1)*uy;
            const ty=(x,y)=>(x-A.x1)*nx+(y-A.y1)*ny;
            const t1=tx(B.x1,B.y1),t2=tx(B.x2,B.y2),d1=ty(B.x1,B.y1),d2=ty(B.x2,B.y2);
            const lo=Math.max(0,Math.min(t1,t2)),hi=Math.min(A.len,Math.max(t1,t2));
            if(hi-lo<Math.max(4,.3*Math.min(A.len,Math.abs(t2-t1))))continue;
            const interp=t=>d1+(d2-d1)*(t-t1)/(t2-t1);
            const low=interp(lo),high=interp(hi);
            if(low*high<=0)continue;
            const separation=Math.min(Math.abs(low),Math.abs(high));
            if(separation<3||separation>=2*width+gap)continue;
            const limit=Math.max(width*.4,(separation-gap)/2);
            caps[A.i]=Math.min(caps[A.i],limit);caps[B.i]=Math.min(caps[B.i],limit);
          }
        }
        const drawers=font.getDrawers(strokes);
        for(let i=0;i<drawers.length;i++){font.kWidth=capFor(i,caps[i]);const before=paths.array.length;drawers[i](paths);if(i===2&&override.inspectLocal){console.error(JSON.stringify({inspect:paths.array[before].array}));}console.error(JSON.stringify({stroke:i,contours:[before,paths.array.length],cap:font.kWidth,segments:strokes[i].getControlSegments()}));}
        font.kWidth=width;
    }
    return paths.array.map(p => p.array);
}

// KAGE strokes can have opposite winding. Use the same outer contour
// direction for each filled stroke and set OVERLAP_SIMPLE on the first point.
function geometry(paths, name) {
    let left = 200, right = 0, top = 200, bottom = 0;
    for (const path of paths) {
        for (const {x, y} of path) {
            left = Math.min(left, x);
            right = Math.max(right, x);
            top = Math.min(top, y);
            bottom = Math.max(bottom, y);
        }
    }
    const dx = Math.max(0, 3 - left, right - 197);
    const dy = Math.max(0, 3 - top, bottom - 197);
    const scale = 500 / (100 + Math.max(dx, dy));
    if (!Number.isFinite(scale) || scale < 3.5) throw Error('Invalid bounds ' + name);
    const points = [], ends = [];
    for (const path of paths) {
        const contour = [];
        for (const p of path) {
            const x = Math.round(500 + (p.x - 100) * scale);
            const y = Math.round(380 - (p.y - 100) * scale);
            const prev = contour.at(-1);
            if (prev && prev.x === x && prev.y === y && prev.off === p.off) continue;
            contour.push({x, y, off: p.off});
        }
        if (contour.length < 3) continue;
        let area = 0, prev = contour.at(-1);
        for (const p of contour) {
            area += prev.x * p.y - prev.y * p.x;
            prev = p;
        }
        if (!area) continue;
        if (area > 0) contour.reverse();
        points.push(...contour);
        ends.push(points.length - 1);
    }
    if (!points.length) throw Error('Empty drawing ' + name);
    return {points, ends};
}

// Simple glyf format, no instructions. Each output record has a uint32 length.
// Encoding here avoids round-tripping tens of millions of points through JSON.
function encode({points, ends}) {
    const xs = points.map(p => p.x), ys = points.map(p => p.y);
    const buf = Buffer.alloc(16 + ends.length * 2 + 5 * points.length + 1);
    let pos = 4;
    for (const n of [ends.length, Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)]) {
        pos = buf.writeInt16BE(n, pos);
    }
    for (const end of ends) pos = buf.writeUInt16BE(end, pos);
    pos += 2; // instruction length
    const flags = pos;
    for (const p of points) buf[pos++] = p.off ? 0 : 1;
    buf[flags] |= 0x40;
    for (const [axis, short, same] of [[xs, 2, 16], [ys, 4, 32]]) {
        let prev = 0;
        for (let i = 0; i < axis.length; ++i) {
            const delta = axis[i] - prev;
            if (delta === 0) buf[flags+i] |= same;
            else if (Math.abs(delta) <= 255) {
                buf[flags+i] |= short | (delta > 0 ? same : 0);
                buf[pos++] = Math.abs(delta);
            } else pos = buf.writeInt16BE(delta, pos);
            prev = axis[i];
        }
    }
    pos += pos & 1;
    buf.writeUInt32BE(pos - 4, 0);
    return buf.subarray(0, pos);
}

for (const id of ids.split(' ')) {
    const name = roots.get(id);
    if (!name) throw Error('No skeleton for ' + id);
    const record = encode(geometry(draw(name), name));
    let offset = 0;
    while (offset < record.length) offset += fs.writeSync(1, record, offset);
}
