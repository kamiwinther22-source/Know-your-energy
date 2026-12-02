/* ?look=1 — results page look. A polished emerald-metal ground with real glints, and the two headings as lit blue metal.
   Everything is physically based metal rendered ONCE at load under the jewelry-studio light (studio-env.js); nothing keeps running.
   The glints are real: tiny polished facets in the metal, each tilted at random, which flash only where they happen to face a light. */
import * as THREE from 'three';
import {studio} from './studio-env.js';

function mkRenderer(w,h,alpha){
  const r=new THREE.WebGLRenderer({antialias:true,alpha:!!alpha,preserveDrawingBuffer:true});
  r.toneMapping=THREE.ACESFilmicToneMapping;r.toneMappingExposure=1;r.outputColorSpace=THREE.SRGBColorSpace;
  r.setPixelRatio(1);r.setSize(w,h,false);
  const eq=studio();eq.mapping=THREE.EquirectangularReflectionMapping;
  const pm=new THREE.PMREMGenerator(r),env=pm.fromEquirectangular(eq).texture;
  return {r,env,pm,done(){pm.dispose();r.dispose();r.forceContextLoss();}};
}
const HASH=`vec2 hash2(vec2 q){q=vec2(dot(q,vec2(127.1,311.7)),dot(q,vec2(269.5,183.3)));return fract(sin(q)*43758.5453);}`;

/* GROUND: W x H css px at PR. Slow sheen sweep (a large curved sheet) plus sparse polished facets that glint. */
export function ground(W,H,PR,o){
  o=o||{};
  const R=mkRenderer(Math.round(W*PR),Math.round(H*PR));
  const scene=new THREE.Scene();scene.environment=R.env;scene.environmentIntensity=o.env==null?.5:o.env;
  const D=H*.9,cam=new THREE.PerspectiveCamera(THREE.MathUtils.radToDeg(2*Math.atan(H/2/D)),W/H,10,5000);
  cam.position.set(W/2,-H/2,D);cam.lookAt(W/2,-H/2,0);
  const mat=new THREE.MeshPhysicalMaterial({color:o.color||'#0a6f66',metalness:1,roughness:o.rough==null?.07:o.rough,clearcoat:0});
  mat.onBeforeCompile=sh=>{
    sh.uniforms.uSize={value:new THREE.Vector2(W,H)};
    sh.vertexShader=sh.vertexShader.replace('#include <common>','#include <common>\nvarying vec2 vP;').replace('#include <begin_vertex>','#include <begin_vertex>\nvP=vec2(position.x,-position.y);');
    sh.fragmentShader=sh.fragmentShader.replace('#include <common>',`#include <common>\nvarying vec2 vP;uniform vec2 uSize;\n${HASH}
      void slope(vec2 p,out vec2 g){
        /* the sheet: one large slow curve, so the studio's strip lights slide across it */
        g=vec2(${(o.sx==null?.20:o.sx).toFixed(3)}*sin(p.y/610.+.5)+.06*sin(p.x/170.+p.y/330.),${(o.sy==null?.24:o.sy).toFixed(3)}*cos(p.x/300.+p.y/900.)+.08*sin(p.y/240.+1.));
        /* the facets: ~${Math.round((o.dens==null?.07:o.dens)*100)}% of 7px cells hold one small polished disc, tilted at random */
        float S=7.;vec2 id=floor(p/S);vec2 r=hash2(id),r2=hash2(id+9.1),r3=hash2(id+31.7);
        if(r.x<${(o.dens==null?.07:o.dens).toFixed(3)}){vec2 c=(id+.25+.5*r2)*S;float d=length(p-c);
          if(d<${(o.fr==null?1.9:o.fr).toFixed(2)}){g=(r3-.5)*${(o.tilt==null?.34:o.tilt).toFixed(2)}+g*.2;}}
      }`)
    .replace('#include <normal_fragment_maps>','#include <normal_fragment_maps>\n{vec2 g;slope(vP,g);normal=normalize(vec3(-g.x,g.y,1.));}');
  };
  const pl=new THREE.Mesh(new THREE.PlaneGeometry(W,H),mat);pl.position.set(W/2,-H/2,0);scene.add(pl);
  const kl=(c,x,y,z,i)=>{const L=new THREE.PointLight(c,i,0,2);L.position.set(x,y,z);scene.add(L);};
  const KS=o.ks==null?1:o.ks;
  [['#ffffff',-.2,.05,260],['#d8f0ff',1.2,-.2,240],['#ffffff',.5,.1,200],['#fff2d8',-.1,-.55,230],['#cfe8ff',1.1,-.8,250],['#ffffff',.4,-1.05,230],['#ffe9c8',.85,-.4,210]].forEach(a=>kl(a[0],W*a[1],H*a[2],a[3],(o.kk==null?3.2e4:o.kk)*KS));
  
  R.r.render(scene,cam);
  const url=R.r.domElement.toDataURL('image/jpeg',.92);R.done();return url;
}

/* LETTERING: text as bevelled, polished metal. The letter shapes are a height field (soft-edged mask), lit under the same studio. */
export function lettering(text,font,w,h,PR,color,o){
  o=o||{};
  const cw=Math.round(w*PR),ch=Math.round(h*PR);
  const mk=(blur)=>{const c=document.createElement('canvas');c.width=cw;c.height=ch;const x=c.getContext('2d');x.scale(PR,PR);x.fillStyle='#000';x.fillRect(0,0,w,h);
    x.filter=blur?`blur(${blur}px)`:'none';x.fillStyle='#fff';x.font=font;x.textAlign='center';x.textBaseline='middle';x.fillText(text,w/2,h/2+(o.dy||0));return c;};
  const sharp=mk(0),soft=mk(o.blur==null?1.1:o.blur);
  const R=mkRenderer(cw,ch,true);R.r.setClearColor(0,0);
  const scene=new THREE.Scene();scene.environment=R.env;scene.environmentIntensity=o.env==null?3.2:o.env;
  const cam=new THREE.OrthographicCamera(0,w,0,-h,1,2000);cam.position.z=600;
  const tx=c=>{const t=new THREE.CanvasTexture(c);t.minFilter=t.magFilter=THREE.LinearFilter;t.generateMipmaps=false;return t;};
  const ts=tx(sharp),tb=tx(soft);
  const mat=new THREE.MeshPhysicalMaterial({color:color||'#1566e8',metalness:1,roughness:o.rough==null?.1:o.rough,clearcoat:0,transparent:true});
  mat.onBeforeCompile=sh=>{
    sh.uniforms.uS={value:ts};sh.uniforms.uB={value:tb};sh.uniforms.uPx={value:new THREE.Vector2(1/cw,1/ch)};
    sh.vertexShader=sh.vertexShader.replace('#include <common>','#include <common>\nvarying vec2 vU;').replace('#include <begin_vertex>','#include <begin_vertex>\nvU=uv;');
    sh.fragmentShader=sh.fragmentShader.replace('#include <common>','#include <common>\nvarying vec2 vU;uniform sampler2D uS,uB;uniform vec2 uPx;')
      .replace('#include <normal_fragment_maps>',`#include <normal_fragment_maps>
      {float k=${(o.bevel==null?14:o.bevel).toFixed(1)};vec2 e=uPx*2.;
       float dx=texture2D(uB,vU+vec2(e.x,0.)).r-texture2D(uB,vU-vec2(e.x,0.)).r,dy=texture2D(uB,vU+vec2(0.,e.y)).r-texture2D(uB,vU-vec2(0.,e.y)).r;
       normal=normalize(vec3(-dx*k+${(o.tx||0).toFixed(3)},-dy*k+${(o.ty||0).toFixed(3)},1.));}`)
      .replace('#include <opaque_fragment>','diffuseColor.a=smoothstep(.35,.65,texture2D(uS,vU).r);\n#include <opaque_fragment>');
  };
  const pl=new THREE.Mesh(new THREE.PlaneGeometry(w,h),mat);pl.position.set(w/2,-h/2,0);scene.add(pl);
  const kl=(c,x,y,z,i)=>{const L=new THREE.PointLight(c,i,0,2);L.position.set(x,y,z);scene.add(L);};
  kl('#ffffff',w*.2,h*.6,260,o.k1==null?2.2e5:o.k1);kl('#cfe6ff',w*.85,-h*1.6,240,o.k2==null?1.5e5:o.k2);
  R.r.render(scene,cam);const url=R.r.domElement.toDataURL('image/png');R.done();return url;
}

async function apply(){
  const res=document.getElementById('resultsWrap');if(!res)return;
  await (document.fonts&&document.fonts.ready);
  const W=document.documentElement.clientWidth,H=Math.max(document.documentElement.scrollHeight,innerHeight),PR=Math.min(2,Math.max(1,devicePixelRatio));
  const qs=new URLSearchParams(location.search);const P=(k,d)=>qs.has('p_'+k)?parseFloat(qs.get('p_'+k)):d;
  const g=ground(W,H,PR,{env:P('env',.22),dens:P('dens',.05),tilt:P('tilt',.34),k1:P('k1',5e4),k2:P('k2',3.5e4),k3:P('k3',1.2e5),sx:P('sx',.2),sy:P('sy',.24)});
  let css=`html.red,html.red body,html.red:has(#resultsWrap[style*="block"]),html.red:has(#resultsWrap[style*="block"]) body{background:#03281f url(${g}) 0 0/100% 100% no-repeat !important}`;
  const head=(el,sel,i)=>{if(!el)return;const cs=getComputedStyle(el),r=el.getBoundingClientRect();
    const font=`${cs.fontStyle==='italic'?'italic ':''}${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`;
    const w=Math.ceil(r.width),h=Math.ceil(r.height);
    const url=lettering(el.textContent.trim(),font,w,h,PR,'#3a8cff',{});
    css+=`${sel}{color:transparent !important;-webkit-text-fill-color:transparent !important;background:url(${url}) center/100% 100% no-repeat !important;text-shadow:none !important}`;};
  head(res.querySelector('.ttl'),'#resultsWrap .ttl');
  head(res.querySelector('.xpass .h'),'#resultsWrap .xpass .h');
  const st=document.createElement('style');st.textContent=css;document.head.appendChild(st);
  window.__lookDone=true;
}
window.__kyeLook=apply;
