const {chromium}=require('playwright'),fs=require('fs');
(async()=>{const b=await chromium.launch({executablePath:'/workspace/scratch/bbca2890f602/atlas-0240-projection/cft/chrome-headless-shell-linux64/chrome-headless-shell',headless:true,args:['--no-sandbox']});
const grids=JSON.parse(fs.readFileSync('native.json'));let result=[];
for(let dpr of [1,2]){const p=await b.newPage({deviceScaleFactor:dpr,viewport:{width:240,height:200}});let errors=[];p.on('console',m=>{if(['error','warning'].includes(m.type()))errors.push(m.text())});
for(let [s,data] of Object.entries(grids)){let size=Number(s),font=fs.readFileSync('private-grid-'+size+'.ttf').toString('base64');let r=await p.evaluate(async({size,dpr,font,grid:dataGrid})=>{
 const f=new FontFace('Pixel'+size,'url(data:font/ttf;base64,'+font+')');await f.load();document.fonts.add(f);
 const c=document.createElement('canvas');c.width=100*dpr;c.height=64*dpr;const x=c.getContext('2d',{willReadFrequently:true});
 function render(s){x.setTransform(dpr,0,0,dpr,0,0);x.clearRect(0,0,100,64);x.font=(size/dpr)+'px Pixel'+size;x.textBaseline='alphabetic';x.fillStyle='#000';x.fillText(s,20,32);const a=x.getImageData(20*dpr,32*dpr-Math.round(.88*size),size,size).data;let arr=[];for(let i=3;i<a.length;i+=4)arr.push(a[i]);return {arr,width:x.measureText(s).width*dpr};}
 const val=render('\u555a\u{e0107}'),alias=render('\ue013'),base=render('\u555a');
 const expected=dataGrid.flatMap(row=>[...row].map(x=>x==='#'?255:0));
 const delta=val.arr.reduce((n,x,i)=>n+(x!==expected[i]),0);
 return {size,dpr,actualCSSSize:size/dpr,differentPixels:delta,maximumError:Math.max(...val.arr.map((x,i)=>Math.abs(x-expected[i]))),ivsAliasEqual:val.arr.every((x,i)=>x===alias.arr[i]),baseDistinct:val.arr.some((x,i)=>x!==base.arr[i]),width:val.width,alpha:val.arr};
 },{size,dpr,font,grid:data.grid});result.push({...r,errors:[...errors]});
}
await p.close();}
await b.close();fs.writeFileSync('browser.json',JSON.stringify(result,null,2)+'\n');console.log(result.map(({alpha,...r})=>r));
})().catch(e=>{console.error(e);process.exit(1)})
