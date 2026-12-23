const {chromium}=require('playwright');const fs=require('fs');const crypto=require('crypto');
(async()=>{const browser=await chromium.launch({executablePath:'/workspace/scratch/bbca2890f602/atlas-0240-projection/cft/chrome-headless-shell-linux64/chrome-headless-shell',headless:true,args:['--no-sandbox','--disable-dev-shm-usage']});
let results=[];
for(let dpr of [1,2]){
const page=await browser.newPage({deviceScaleFactor:dpr,viewport:{width:240,height:200}});let errors=[];page.on('console',msg=>{if(msg.type()=='error'||msg.type()=='warning')errors.push(msg.text())});
for(let w of [400,500,700,900]){
let fonts={};for(let kind of ['strike','control']) fonts[kind]=fs.readFileSync('private-'+kind+'-'+w+'.ttf').toString('base64');
let rows=await page.evaluate(async({w,fonts,dpr})=>{
for(let [kind,data] of Object.entries(fonts)){const face=new FontFace('Test'+w+kind,'url(data:font/ttf;base64,'+data+')');await face.load();document.fonts.add(face);}
const c=document.createElement('canvas');c.width=120*dpr;c.height=64*dpr;const x=c.getContext('2d',{willReadFrequently:true});
function render(kind,size,s){x.setTransform(dpr,0,0,dpr,0,0);x.clearRect(0,0,120,64);x.fillStyle='black';x.font=size+'px Test'+w+kind;x.textBaseline='alphabetic';x.fillText(s,20,32);const a=x.getImageData(0,0,c.width,c.height).data;let alpha=[];for(let i=3;i<a.length;i+=4)alpha.push(a[i]);return {alpha,ink:alpha.filter(z=>z).length,solid:alpha.filter(z=>z===255).length};}
let a=[];for(let size of [8,10,11,12,13,14,16,24]){
const r=render('strike',size,'啚\u{E0107}'),q=render('control',size,'啚\u{E0107}'),b=render('strike',size,'啚'),p=render('strike',size,'\uE013');let diff=(a,b)=>a.alpha.filter((v,i)=>v!==b.alpha[i]).length;
a.push({size,actualPixelSize:size*dpr,strikeVsOutlinePixels:diff(r,q),ivsVsBasePixels:diff(r,b),ivsVsAliasPixels:diff(r,p),strikeInk:r.ink,controlInk:q.ink,strikeSolid:r.solid,controlSolid:q.solid});}return a;
},{w,fonts,dpr});results.push({w,dpr,rows,errors:[...errors]});
}await page.close();}
await browser.close();fs.writeFileSync('browser.json',JSON.stringify(results,null,2)+'\n');console.log(results.map(x=>({w:x.w,dpr:x.dpr,rows:x.rows.filter(y=>[12,14].includes(y.size)),errors:x.errors})));
})().catch(e=>{console.error(e);process.exit(1)})
