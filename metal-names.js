/* Names and the title as real polished metal script. The visitor's own letters are extruded from the Alex Brush outlines (alexbrush-glyphs.json),
   given a rounded bevel, and rendered once under the same jewelry-studio light as the solar system (studio-env.js); the result replaces the plain
   text as an image. Metal goes by POSITION (first person, second person), never by gender. If WebGL or a glyph is missing the plain text stays. */
import * as THREE from 'three';
import {studio} from './studio-env.js';
const METALS={   // from the owner's metallic palette
  silver:    {color:'#f1f4f9',rough:.05,env:1.35},
  champagne: {color:'#ecd5ae',rough:.06,env:1.35},
  blue:      {color:'#5b9aea',rough:.06,env:1.6}};
let G=null,R=null,ENV=null;
async function glyphs(){if(!G)G=await (await fetch('alexbrush-glyphs.json?v=1')).json();return G}
function setup(){
  if(R)return;
  R=new THREE.WebGLRenderer({antialias:true,alpha:true,preserveDrawingBuffer:true});
  R.toneMapping=THREE.ACESFilmicToneMapping;R.toneMappingExposure=1.25;R.outputColorSpace=THREE.SRGBColorSpace;
  const eq=studio(1024,512,true);eq.mapping=THREE.EquirectangularReflectionMapping;
  const pm=new THREE.PMREMGenerator(R);ENV=pm.fromEquirectangular(eq).texture;
}
function shapesOf(path){
  const sp=new THREE.ShapePath();
  for(const c of path){
    if(c[0]==='M')sp.moveTo(c[1],c[2]);else if(c[0]==='L')sp.lineTo(c[1],c[2]);
    else if(c[0]==='Q')sp.quadraticCurveTo(c[1],c[2],c[3],c[4]);else if(c[0]==='C')sp.bezierCurveTo(c[1],c[2],c[3],c[4],c[5],c[6]);}
  return sp.toShapes(false);
}
/* returns {url,w,h} (css px) or null */
export async function metalText(text,metal,px,targetW){
  const g=await glyphs();setup();const M=METALS[metal]||METALS.silver,up=g.upm;let k=px/up;
  const mat=new THREE.MeshStandardMaterial({color:M.color,metalness:1,roughness:M.rough,envMapIntensity:M.env});
  const grp=new THREE.Group();let x=0;
  for(const ch of text){
    const gl=g.g[ch];if(!gl)return null;
    if(gl.p.length){
      const geo=new THREE.ExtrudeGeometry(shapesOf(gl.p),{depth:34,bevelEnabled:true,bevelThickness:22,bevelSize:11,bevelOffset:-6,bevelSegments:10,curveSegments:16});
      geo.translate(x,0,0);grp.add(new THREE.Mesh(geo,mat));}
    x+=gl.w;}
  grp.rotation.set(-.42,0,0);grp.updateMatrixWorld(true);const box=new THREE.Box3().setFromObject(grp),pad=up*.08;if(targetW)k=targetW/(box.max.x-box.min.x+2*pad);
  const w=(box.max.x-box.min.x+2*pad)*k,h=(box.max.y-box.min.y+2*pad)*k,PR=Math.min(3,window.devicePixelRatio||1)*1.5;
  R.setPixelRatio(1);R.setSize(Math.round(w*PR),Math.round(h*PR),false);R.setClearColor(0,0);
  const cam=new THREE.OrthographicCamera(box.min.x-pad,box.max.x+pad,box.max.y+pad,box.min.y-pad,10,4000);cam.position.set(0,0,1500);
  const sc=new THREE.Scene();sc.environment=ENV;sc.add(grp);R.clear();R.render(sc,cam);
  const url=R.domElement.toDataURL('image/png');grp.traverse(o=>{if(o.geometry)o.geometry.dispose()});mat.dispose();
  return {url,w,h,bottom:(box.min.y-pad)*k,top:(box.max.y+pad)*k};
}
/* Replace an element's text with its metal rendering. position 0/1 picks the metal; 'title' is silver. */
export async function applyMetal(el,which,px,targetW){
  try{
    const text=el.getAttribute('data-plain')||el.textContent.trim();if(!text||el.dataset.metal===text)return;
    const metal=which==='title'?'blue':(which===0?'silver':'champagne');
    const r=await metalText(text,metal,px,targetW);if(!r)return;
    el.setAttribute('data-plain',text);el.dataset.metal=text;el.setAttribute('aria-label',text);
    el.innerHTML='';const im=new Image();im.src=r.url;im.alt=text;im.style.cssText='display:inline-block;width:'+r.w+'px;height:'+r.h+'px;vertical-align:middle';el.appendChild(im);
  }catch(e){/* keep plain text */}
}
window.kyeMetal={applyMetal};
