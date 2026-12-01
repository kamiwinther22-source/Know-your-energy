window.kyeFr=function(){var d=window.__fr;if(!d)return;
 var jobs=[['.fan-card>.quad-item','fL'],['.fan-reading>.panel-auto','fS'],['.fan-reading>.panel-error','fS'],['.xcard','fS']];
 jobs.forEach(function(j){[].forEach.call(document.querySelectorAll(j[0]),function(el){var w=el.offsetWidth,h=el.offsetHeight;if(!w||!h)return;var k=d+w+'x'+h;if(el.__f===k)return;el.__f=k;var m=kyeMaskURI(w,h,7,6);
  el.style.setProperty('--fimg','url(/img/'+d+'/'+j[1]+'.png)');el.style.setProperty('--fmask',m);
  if(j[0]==='.xcard'){var i=el.querySelector('i');if(i)i.style.setProperty('--fmask',m);}});});};
kyeFr();setInterval(kyeFr,400);
