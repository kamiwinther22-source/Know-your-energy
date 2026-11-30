const { chromium } = require('playwright');
const fs=require('fs'),pathm=require('path'),cp=require('child_process'),crypto=require('crypto');
const ROOT=process.env.KYE_REPO||process.cwd(), S=process.env.S;
const CACHE=S+'/fontcache';fs.mkdirSync(CACHE,{recursive:true});
const MIME={'.html':'text/html','.js':'text/javascript','.mjs':'text/javascript','.css':'text/css','.json':'application/json','.png':'image/png','.jpg':'image/jpeg','.webp':'image/webp','.woff2':'font/woff2','.bin':'application/octet-stream','.exr':'application/octet-stream','.svg':'image/svg+xml'};
(async()=>{
 const out=process.argv[2], tag=process.argv[3]||'cur', css=process.argv[4]?fs.readFileSync(process.argv[4],'utf8'):'';
 const b=await chromium.launch({args:['--use-gl=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
 for(const [w,h] of [[412,770],[375,629],[320,568]]){
  const ctx=await b.newContext({viewport:{width:w,height:h},deviceScaleFactor:3});
  const p=await ctx.newPage();
  await p.route('**/*',r=>{const u=new URL(r.request().url());
   if(/fonts\.(googleapis|gstatic)\.com/.test(u.hostname)){const k=pathm.join(CACHE,crypto.createHash('md5').update(u.href).digest('hex'));
     if(!fs.existsSync(k)){const x=cp.spawnSync('curl',['-s','--max-time','30','-A','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36',u.href],{maxBuffer:50e6});fs.writeFileSync(k,x.stdout);}
     return r.fulfill({status:200,contentType:u.hostname.includes('apis')?'text/css':'font/woff2',body:fs.readFileSync(k),headers:{'access-control-allow-origin':'*'}});}
   if(u.hostname!=='kye.test')return r.abort();
   let f=pathm.join(ROOT,decodeURIComponent(u.pathname));if(u.pathname.startsWith('/__m/'))f=pathm.join(process.env.S,'m',u.pathname.slice(5));
   if(!fs.existsSync(f)||fs.statSync(f).isDirectory())return r.fulfill({status:404,body:'nf'});
   r.fulfill({status:200,contentType:MIME[pathm.extname(f)]||'application/octet-stream',body:fs.readFileSync(f)});});
  await p.goto('http://kye.test/index.html',{waitUntil:'load'});
  if(css)await p.addStyleTag({content:css});
  await p.waitForTimeout(3500);if(process.argv[5])for(const j of process.argv[5].split(",").filter(Boolean))await p.addScriptTag({content:fs.readFileSync(j,"utf8")});await p.waitForTimeout(800);
  await p.evaluate(()=>window.dispatchEvent(new Event('resize')));
  await p.waitForTimeout(500);
  await p.screenshot({path:`${out}/${tag}-${w}x${h}.png`});
  await ctx.close();}
 await b.close();})();
