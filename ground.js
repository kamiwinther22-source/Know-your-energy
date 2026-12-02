/* ?ground=a|b|c — the page ground as a real sculpted metal surface.
   The surface is a height field (machined or hammered metal), lit by the same jewelry-studio light as the solar system (studio-env.js) plus
   two hard key lights, rendered ONCE at load as physically based metal, and handed to the page as a picture. Nothing keeps running. */
import * as THREE from 'three';
import {studio} from './studio-env.js';

/* GLSL: each ground defines  float H(vec2 p, out vec2 g)  — height in px and its slope, p in css px from the page's top-left. */
const SURF = {
/* A: engine-turned guilloché. Overlapping ring-grooves cut from rosette centres, the way a watch dial or a Bentley fascia is machined. */
a:{color:'#0b46d0',rough:.14,env:1.0,key:[1.1,.8],fn:`
float H(vec2 p,out vec2 g){
  float h=0.;g=vec2(0.);
  vec2 cell=vec2(150.,150.);vec2 ci=floor(p/cell);
  for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++){
    vec2 c=(ci+vec2(float(i),float(j))+.5)*cell;
    for(int k=0;k<30;k++){
      float a=float(k)*6.2831853/30.;
      vec2 o=c+22.*vec2(cos(a),sin(a));
      vec2 d=p-o;float L=length(d);float r=L-62.;
      float w=.85;float e=exp(-r*r/(2.*w*w));
      h-=.8*e;g+=.8*e*(r/(w*w))*d/max(L,.001);
    }
  }
  return h;
}`},
/* B: hand-hammered (planished) metal. Every hammer blow is a separate bowl with its own size and depth. */
b:{color:'#047a52',rough:.1,env:1.0,key:[1.2,.8],fn:`
vec2 hash2(vec2 q){q=vec2(dot(q,vec2(127.1,311.7)),dot(q,vec2(269.5,183.3)));return fract(sin(q)*43758.5453);}
float H(vec2 p,out vec2 g){
  float h=0.;g=vec2(0.);
  float S=38.;vec2 ci=floor(p/S);
  for(int i=-2;i<=2;i++)for(int j=-2;j<=2;j++){
    vec2 id=ci+vec2(float(i),float(j));vec2 r=hash2(id);vec2 r2=hash2(id+17.3);
    vec2 c=(id+.2+.6*r)*S;float R=S*(.5+.38*r2.x);
    vec2 d=p-c;float L=length(d);
    if(L<R){float t=L/R;float depth=3.2*(.55+.45*r2.y);
      float s=1.-t*t;h-=depth*s*s;g+=depth*2.*s*2.*t/R*d/max(L,.001);
      /* raised rim where the hammer face stops */
      float rim=exp(-pow((t-.94)*16.,2.));h+=.9*rim;g+=.9*rim*(-2.*(t-.94)*16.*16.)/R*d/max(L,.001);}
  }
  return h;
}`},
/* D: polished liquid metal: large slow sculpted swells, mirror finish */
d:{color:'#06b07a',rough:.06,env:.7,key:[.9,.7],fn:`
float F(vec2 p){vec2 q=p/300.;vec2 w=q+.75*vec2(sin(q.y*1.7+1.),cos(q.x*1.3+.4));
  float a=sin(w.x*2.1+w.y*1.4)+.55*sin(w.y*3.3-w.x*1.1+2.)+.25*sin((w.x+w.y)*5.7);return 70.*a;}
float H(vec2 p,out vec2 g){float e=1.5;g=vec2(F(p+vec2(e,0.))-F(p-vec2(e,0.)),F(p+vec2(0.,e))-F(p-vec2(0.,e)))/(2.*e);return F(p);}
`},
/* E: same swells in metallic sapphire */
e:{color:'#1a62ff',rough:.06,env:.7,key:[.9,.7],fn:`
float F(vec2 p){vec2 q=p/300.;vec2 w=q+.75*vec2(sin(q.y*1.7+1.),cos(q.x*1.3+.4));
  float a=sin(w.x*2.1+w.y*1.4)+.55*sin(w.y*3.3-w.x*1.1+2.)+.25*sin((w.x+w.y)*5.7);return 70.*a;}
float H(vec2 p,out vec2 g){float e=1.5;g=vec2(F(p+vec2(e,0.))-F(p-vec2(e,0.)),F(p+vec2(0.,e))-F(p-vec2(0.,e)))/(2.*e);return F(p);}
`},
/* C: stepped, fluted Art-Deco sunburst on polished platinum: terraces stepped down from the top of the page, cut by radial flutes. */
c:{color:'#8fb8f0',rough:.06,env:1.5,key:[1.4,1.0],fn:`
float H(vec2 p,out vec2 g){
  vec2 o=vec2(uCenter);vec2 d=p-o;float L=length(d);float th=atan(d.y,d.x);
  float N=70.;
  float fl=cos(th*N);                       /* flutes */
  float dfl=-sin(th*N)*N;
  float ring=L/26.;float fr=fract(ring);   /* terraces */
  float step_=floor(ring);
  float bev=smoothstep(.0,.16,fr)*(1.-smoothstep(.84,1.,fr));
  float h=-step_*2.4+bev*2.4;                /* each terrace is a raised, chamfered band */
  float dh_dL=((fr>.0&&fr<.16)?(2.4/.16):0.)/26.+((fr>.84)?(-2.4/.16):0.)/26.;
  float flute=1.0*fl*(.4+.6*bev);
  vec2 er=d/max(L,.001);vec2 et=vec2(-er.y,er.x);
  g=er*dh_dL+et*(1.0*dfl*(.4+.6*bev)/max(L,1.));
  return h+flute;
}`}
};

export async function renderGround(kind,W,H,PR,maskCanvas,opt){opt=opt||{};
  const S=SURF[kind];if(!S)return null;
  const renderer=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});
  renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=.85;renderer.outputColorSpace=THREE.SRGBColorSpace;
  renderer.setPixelRatio(1);renderer.setSize(Math.round(W*PR),Math.round(H*PR),false);
  const eq=studio();eq.mapping=THREE.EquirectangularReflectionMapping;
  const pm=new THREE.PMREMGenerator(renderer);
  const scene=new THREE.Scene();scene.environment=pm.fromEquirectangular(eq).texture;scene.environmentIntensity=S.env;
  const D=H*.9,fov=THREE.MathUtils.radToDeg(2*Math.atan(H/2/D));
  const cam=new THREE.PerspectiveCamera(fov,W/H,10,5000);cam.position.set(W/2,-H/2,D);cam.lookAt(W/2,-H/2,0);
  const mat=new THREE.MeshPhysicalMaterial({color:S.color,metalness:1,roughness:S.rough,clearcoat:0});
  const uni={uCenter:{value:new THREE.Vector2(W*.72,H*.14)},uPR:{value:PR}};
  const mtex=new THREE.CanvasTexture(maskCanvas||Object.assign(document.createElement('canvas'),{width:2,height:2}));mtex.minFilter=mtex.magFilter=THREE.LinearFilter;mtex.generateMipmaps=false;
  const K=maskCanvas?(opt.bevel==null?-9:opt.bevel):0,CALM=opt.calm||[0,-.1];
  mat.onBeforeCompile=sh=>{
    sh.uniforms.uCenter=uni.uCenter;sh.uniforms.uMask={value:mtex};sh.uniforms.uSize={value:new THREE.Vector2(W,H)};
    sh.vertexShader=sh.vertexShader.replace('#include <common>','#include <common>\nvarying vec2 vP;').replace('#include <begin_vertex>','#include <begin_vertex>\nvP=vec2(position.x,-position.y);');
    sh.fragmentShader=sh.fragmentShader.replace('#include <common>','#include <common>\nvarying vec2 vP;uniform vec2 uCenter;uniform sampler2D uMask;uniform vec2 uSize;\n'+S.fn.replace('float H(vec2 p,out vec2 g){','float H0(vec2 p,out vec2 g){')+`
float MK(vec2 p){return texture2D(uMask,vec2(p.x/uSize.x,1.-p.y/uSize.y)).r;}
float H(vec2 p,out vec2 g){float h=H0(p,g);g+=vec2(.30*sin(p.y/430.+1.),.26*cos(p.x/210.+p.y/700.));
  float m=MK(p);float e=3.;vec2 gm=vec2(MK(p+vec2(e,0.))-MK(p-vec2(e,0.)),MK(p+vec2(0.,e))-MK(p-vec2(0.,e)))/(2.*e);
  g=g*(1.-m)+m*vec2(${CALM[0].toFixed(3)},${CALM[1].toFixed(3)})+${K.toFixed(2)}*gm;return h;}
`)
      .replace('#include <normal_fragment_maps>','#include <normal_fragment_maps>\n{vec2 g;H(vP,g);normal=normalize(vec3(-g.x,g.y,1.));}');
  };
  const plane=new THREE.Mesh(new THREE.PlaneGeometry(W,H),mat);plane.position.set(W/2,-H/2,0);scene.add(plane);
  /* two hard key lights: the glints on the edges of the cut */
  const k1=new THREE.PointLight('#ffffff',S.key[0]*0.9e5,0,2);k1.position.set(W*-.2,H*.05,420);scene.add(k1);
  const k2=new THREE.PointLight('#bfe4ff',S.key[1]*0.9e5,0,2);k2.position.set(W*1.2,-H*.7,380);scene.add(k2);
  renderer.render(scene,cam);
  const url=renderer.domElement.toDataURL('image/jpeg',.9);
  pm.dispose();renderer.dispose();renderer.forceContextLoss();
  return url;
}

/* preview: load the real page with ?ground=a|b|c and the ground replaces the page's background */
const m=location.search.match(/[?&]ground=([abcde])\b/);
if(m){
  window.__kyeGround=async()=>{await go();};
  const go=async()=>{
    try{
      const W=document.documentElement.clientWidth,H=Math.max(document.documentElement.scrollHeight,innerHeight);
      const res=document.querySelector('#resultsWrap');let mc=null;
      if(res&&getComputedStyle(res).display!=='none'&&res.getBoundingClientRect().height>200){
        mc=document.createElement('canvas');const sc=.5;mc.width=Math.round(W*sc);mc.height=Math.round(H*sc);const c=mc.getContext('2d');c.scale(sc,sc);c.fillStyle='#000';c.fillRect(0,0,W,H);c.filter='blur(5px)';c.fillStyle='#fff';
        for(const el of document.querySelectorAll('#resultsWrap .ttl,#resultsWrap .fan-name,#resultsWrap .xglobe,#resultsWrap .xpass,#resultsWrap .bottom-btns')){const r=el.getBoundingClientRect();if(r.width<4)continue;const x=r.x+scrollX-8,y=r.y+scrollY-6,w=r.width+16,h=r.height+12,q=16;
          c.beginPath();c.roundRect(x,y,w,h,q);c.fill();}
      }
      window.__mask=mc?mc.toDataURL():null;const url=await renderGround(m[1],W,H,Math.min(2,Math.max(1,devicePixelRatio)),mc);
      const st=document.createElement('style');
      st.textContent=`html.red,html.red body,html.red:not(:has(#resultsWrap[style*="block"])) body,html.red:has(#resultsWrap[style*="block"]),html.red:has(#resultsWrap[style*="block"]) body{background:#05122e url(${url}) 0 0/100% 100% no-repeat !important}`+(new URLSearchParams(location.search).get('ink')?`#resultsWrap .ttl,#resultsWrap .fan-name,#resultsWrap .xglobe *,#resultsWrap .xpass,#resultsWrap .xpass *,#resultsWrap .bottom-btns,#resultsWrap .bottom-btns *{color:#031640 !important;-webkit-text-fill-color:#031640 !important}`:'');
      document.head.appendChild(st);
    }catch(e){console.error('ground failed',e);}
  };
  if(document.readyState==='complete')setTimeout(go,300);else addEventListener('load',()=>setTimeout(go,300));
}
