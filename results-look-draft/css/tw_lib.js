/* silver ribbon frames: paper mask (exact superellipse) + frame picture per element */
window.kyeSuperPath=function(w,h,off,n){var a=w/2-off,b=h/2-off,pts=[],T=240;for(var i=0;i<T;i++){var t=2*Math.PI*i/T,c=Math.cos(t),s=Math.sin(t);pts.push([w/2+a*Math.sign(c)*Math.pow(Math.abs(c),2/n),h/2+b*Math.sign(s)*Math.pow(Math.abs(s),2/n)]);}
 return 'M'+pts.map(function(p){return p[0].toFixed(2)+','+p[1].toFixed(2)}).join(' L')+' Z'};
window.kyeMaskURI=function(w,h,off,n){return 'url("data:image/svg+xml,'+encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="'+w+'" height="'+h+'" viewBox="0 0 '+w+' '+h+'"><path d="'+kyeSuperPath(w,h,off,n)+'" fill="#000"/></svg>')+'")'};
