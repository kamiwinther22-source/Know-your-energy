/* ribbon frames: paper follows the same wavy path as the ribbons; picture folder chosen by window.__fmode */
window.kyeWavePts=function(w,h,off,WA,WN,PH,n){var a=w/2-off,b=h/2-off,T=2400,raw=[],cum=[0],L=0,i;
 for(i=0;i<T;i++){var t=2*Math.PI*i/T,c=Math.cos(t),s=Math.sin(t);raw.push([a*Math.sign(c)*Math.pow(Math.abs(c),2/n),b*Math.sign(s)*Math.pow(Math.abs(s),2/n),t]);}
 for(i=0;i<T;i++){var p=raw[i],q=raw[(i+1)%T];L+=Math.hypot(q[0]-p[0],q[1]-p[1]);cum.push(L);}
 var out=[];for(i=0;i<T;i++){var p=raw[(i-1+T)%T],q=raw[(i+1)%T],tx=q[0]-p[0],ty=q[1]-p[1],m=Math.hypot(tx,ty)||1,nx=ty/m,ny=-tx/m;
  if(nx*raw[i][0]+ny*raw[i][1]<0){nx=-nx;ny=-ny}
  var win=0.12+0.88*Math.exp(-Math.pow(Math.sin(2*raw[i][2])/0.62,2)),wv=WA*win*Math.sin(2*Math.PI*WN*(cum[i]/L)+PH);
  out.push([w/2+raw[i][0]+nx*wv,h/2+raw[i][1]+ny*wv]);}
 return out};
window.kyeWaveMask=function(w,h,off,WA){var P=kyeWavePts(w,h,off,WA,6,1.5708,window.__n||3.0);
 var d='M'+P.map(function(p){return p[0].toFixed(2)+','+p[1].toFixed(2)}).join(' L')+' Z';
 return 'url("data:image/svg+xml,'+encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="'+w+'" height="'+h+'" viewBox="0 0 '+w+' '+h+'"><path d="'+d+'" fill="#000"/></svg>')+'")'};
