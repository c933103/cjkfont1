const {firefox}=require('playwright'),fs=require('fs');
(async()=>{
 const b=await firefox.launch({executablePath:'/workspace/scratch/bbca2890f602/atlas-firefox-test/browsers/firefox-1497/firefox/firefox',headless:true,timeout:20000,firefoxUserPrefs:{'webgl.disabled':true,'gfx.webrender.software':true}});
 const result=[];
 for(let dpr of [1]){const p=await b.newPage({viewport:null});
  for(let size of [12,13]){
   const grids=JSON.parse(fs.readFileSync('patterns-'+size+'.json'));
   for(let name of Object.keys(grids).filter(x=>x!=='M8005')){
    const font=fs.readFileSync('private-'+name+'-'+size+'.ttf').toString('base64');
    const r=await p.evaluate(async({size,dpr,font,name,j,m})=>{
     if(window.devicePixelRatio!==dpr)throw new Error("DPR mismatch "+window.devicePixelRatio);const family='Pair'+name.replaceAll('-','')+size;
     const f=new FontFace(family,'url(data:font/ttf;base64,'+font+')');await f.load();document.fonts.add(f);
     const c=document.createElement('canvas');c.width=100*dpr;c.height=64*dpr;const x=c.getContext('2d',{willReadFrequently:true});
     function render(s){x.setTransform(dpr,0,0,dpr,0,0);x.clearRect(0,0,100,64);x.font=(size/dpr)+'px '+family;x.textBaseline='alphabetic';x.fillStyle='#000';x.fillText(s,20,32);const a=x.getImageData(20*dpr,32*dpr-Math.round(.88*size),size,size).data;let arr=[];for(let i=3;i<a.length;i+=4)arr.push(a[i]);return {arr,width:x.measureText(s).width*dpr};}
     let data=[];
     for(let [key,vs,alias,grid] of [['M8005','\u{e0106}','\ue012',m],[name,'\u{e0107}','\ue013',j]]){
      const val=render('\u555a'+vs),alt=render(alias);const expected=grid.flatMap(row=>[...row].map(x=>x==='#'?255:0));
      const delta=val.arr.reduce((n,x,i)=>n+(x!==expected[i]),0);
      data.push({key,dpr,size,differentPixels:delta,maximumError:Math.max(...val.arr.map((x,i)=>Math.abs(x-expected[i]))),aliasEqual:alt.arr.every((x,i)=>x===val.arr[i]),width:val.width,alpha:val.arr});
     }
     const pairDistinct=data[0].alpha.some((x,i)=>x!==data[1].alpha[i]);
     x.setTransform(dpr,0,0,dpr,0,0);x.clearRect(0,0,100,64);
     x.font=(size/dpr)+'px '+family;x.textBaseline='alphabetic';
     const pair='\u555a\u{e0106}\u555a\u{e0107}\u555a\u{e0106}';
     x.fillText(pair,20,32);const a=x.getImageData(20*dpr,32*dpr-Math.round(.88*size),size*3+6,size).data;
     const w=size*3+6; const expected=[m,j,m].map(p=>p.map(row=>[...row].map(z=>z==='#'?255:0)));
     let diff=0;
     for(let yy=0;yy<size;yy++)for(let xx=0;xx<w;xx++){let idx=Math.floor(xx/size);let v=idx<3?expected[idx][yy][xx%size]:0;if(a[4*(yy*w+xx)+3]!==v)diff++;}
     const multiRun={width:x.measureText(pair).width*dpr,expectedWidth:3*size,maskDiffFromConsecutiveCells:diff};
     document.fonts.delete(f);
     return {name,size,dpr,pairDistinct,data,multiRun};
    },{size,dpr,font,name,j:grids[name],m:grids.M8005});
    result.push(r);
   }
  }
  await p.close();
 }
 await b.close();
 
 fs.writeFileSync('firefox.json',JSON.stringify(result,null,2)+'\n');console.log(JSON.stringify(result.map(r=>({name:r.name,size:r.size,dpr:r.dpr,pairDistinct:r.pairDistinct,individual:r.data.map(x=>[x.differentPixels,x.aliasEqual,x.width]),multiRun:r.multiRun})),null,2));
})().catch(e=>{console.error(e);process.exit(1)})
