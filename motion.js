/* Depth for the front page. Three layers (art, FREE, headline) shift by different amounts as the phone tilts or the page scrolls.
   With no tilt sensor the layers drift slowly on their own. Pointer movement drives the same layers on a computer.
   Nothing here touches data, forms or payments. */
(function(){
  if(window.matchMedia&&matchMedia('(prefers-reduced-motion:reduce)').matches)return;
  var root=document.documentElement,tx=0,ty=0,cx=0,cy=0,live=false,t0=performance.now();
  function clamp(v,a,b){return v<a?a:v>b?b:v}
  window.addEventListener('deviceorientation',function(e){
    if(e.gamma==null||e.beta==null)return;
    live=true;tx=clamp(e.gamma/30,-1,1);ty=clamp((e.beta-45)/30,-1,1);
  },{passive:true});
  window.addEventListener('pointermove',function(e){
    if(e.pointerType==='touch')return;
    live=true;tx=(e.clientX/innerWidth-.5)*2;ty=(e.clientY/innerHeight-.5)*2;
  },{passive:true});
  function frame(now){
    if(!live){var s=(now-t0)/1000;tx=Math.sin(s*.45)*.7;ty=Math.cos(s*.33)*.45}
    cx+=(tx-cx)*.08;cy+=(ty-cy)*.08;
    var sc=Math.min(window.scrollY||0,600)/600,st=root.style;
    st.setProperty('--k-jx',(cx*14).toFixed(2)+'px');
    st.setProperty('--k-jy',(cy*8+sc*-30).toFixed(2)+'px');
    st.setProperty('--k-jry',(cx*5).toFixed(2)+'deg');
    st.setProperty('--k-jrx',(-cy*3.5).toFixed(2)+'deg');
    st.setProperty('--k-fx',(cx*-6).toFixed(2)+'px');
    st.setProperty('--k-fy',(cy*-4+sc*-12).toFixed(2)+'px');
    st.setProperty('--k-hx',(cx*-2.5).toFixed(2)+'px');
    st.setProperty('--k-hy',(sc*-6).toFixed(2)+'px');
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
})();
