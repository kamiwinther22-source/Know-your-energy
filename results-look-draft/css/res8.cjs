// Renders the site's real results screens with sample data. usage: node results.js <outDir> <tag> [root]
const { chromium } = require('playwright');
const fs = require('fs'), pathm = require('path');
const out = process.argv[2], tag = process.argv[3] || 'r', ROOT = process.argv[4] || (process.env.KYE_REPO || process.cwd());
const S = (process.env.KYE_SCRATCH || '/tmp/kye-scratch');
const CACHE = S + '/fontcache';
const chart = JSON.parse(fs.readFileSync(S + '/chart.json', 'utf8'));
const MIME = { '.html':'text/html','.js':'text/javascript','.mjs':'text/javascript','.css':'text/css','.json':'application/json','.png':'image/png','.jpg':'image/jpeg','.webp':'image/webp','.svg':'image/svg+xml','.bin':'application/octet-stream' };
const report = { sections: [
  { eyebrow: 'Sample text', title: 'The two of you', body: 'This is placeholder reading text, used only to show how the reading card looks. It stands in for the written reading, which is generated for each person at the time of the reading.' },
  { eyebrow: 'Sample text', title: 'Where your two charts agree, and where they pull in different directions', body: 'A second placeholder paragraph, long enough to wrap onto several lines so the spacing, line length and contrast of the reading text can be judged on a phone screen.' },
  { eyebrow: 'Sample text', title: 'What to watch', body: 'A third placeholder paragraph. The real reading brings astrology, numerology and Human Design together into one piece.' } ],
  signature: 'Placeholder signature', references: ['Sample reference one', 'Sample reference two'] };
const P = (first, dob, d) => ({ first, mid: '', last: 'Sample', dob, time: '7:30 PM', city: 'New York', state: 'New York', country: 'United States', location: 'New York, New York', tz: 'America/New_York',
  numerology: d.numerology, astro: d.astrology, astroError: null, hdError: null });
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader'] });
  const ctx = await b.newContext({ viewport: { width: 412, height: 892 }, deviceScaleFactor: 2 });
  const p = await ctx.newPage();
  await p.route('**/*', route => {
    const u = new URL(route.request().url());
    if (u.hostname === 'fonts.googleapis.com' || u.hostname === 'fonts.gstatic.com') {
      const key = pathm.join(CACHE, require('crypto').createHash('md5').update(u.href).digest('hex'));
      if (!fs.existsSync(key)) { const r = require('child_process').spawnSync('curl', ['-s', '--max-time', '30', '-A', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36', u.href], { maxBuffer: 50e6 }); fs.writeFileSync(key, r.stdout); }
      return route.fulfill({ status: 200, contentType: u.hostname === 'fonts.googleapis.com' ? 'text/css' : 'font/woff2', body: fs.readFileSync(key), headers: { 'access-control-allow-origin': '*' } });
    }
    if (u.hostname !== 'kye.test') return route.abort();
    let f = pathm.join(ROOT, decodeURIComponent(u.pathname));
    if (!fs.existsSync(f) || fs.statSync(f).isDirectory()) return route.fulfill({ status: 404, body: 'nf' });
    route.fulfill({ status: 200, contentType: MIME[pathm.extname(f)] || 'application/octet-stream', body: fs.readFileSync(f) });
  });
  await p.addInitScript(()=>{localStorage.setItem('kye_passEmail','t@kye.device')});
  await p.route('**/check-pass',r=>r.fulfill({status:200,contentType:'application/json',headers:{'access-control-allow-origin':'*'},body:JSON.stringify({active:false,freeReadingUsed:true})}));
  p.on('pageerror', e => console.log('PAGEERR', e.message));
  await p.goto('http://kye.test/index.html', { waitUntil: 'load' });
  await p.waitForTimeout(2000);
  const shot = async (name, full) => { await p.screenshot({ path: `${out}/${tag}-${name}.png`, fullPage: !!full }); console.log('saved', name); };
  // loading screen
  await p.evaluate(() => { document.getElementById('hookStep').style.display = 'none'; document.getElementById('formStep').style.display = 'none'; document.getElementById('loading').style.display = 'block'; });
  await p.waitForTimeout(500); await shot('loading');
  // results (two-person)
  await p.evaluate(({ chart, report }) => {
    const mk = (first, dob, d, hd) => ({ first, mid: '', last: 'Sample', dob, time: '7:30 PM', city: 'New York', state: 'New York', country: 'United States', location: 'New York, New York', tz: 'America/New_York', numerology: d.numerology, astro: d.astrology, astroError: null, hd, hdError: null });
    const hd1 = { type: 'Manifesting Generator', profile: '3/5', authority: 'Emotional - Solar Plexus', incarnation_cross: 'Right Angle Cross of the Sphinx (13/7 | 1/2)', gates: [1,2,5,8,13,20,22,34,41,48,55,57] };
    const hd2 = { type: 'Projector', profile: '4/6', authority: 'Splenic', incarnation_cross: 'Right Angle Cross of Planning (37/40 | 9/16)', gates: [3,9,14,16,25,31,36,46,50,59,60,64] };
    const p1 = mk('Ava', '03/14/1990', chart.p1, hd1), p2 = mk('Leo', '11/29/1975', chart.p2, hd2);
    document.getElementById('loading').style.display = 'none';
    window.__p = [p1, p2];
    renderCharts(p1, p2);
    render(p1, p2, report, null, false, false, null);
  }, { chart, report });
  await p.waitForTimeout(2500);
  if(process.env.CSSFILE){const css=fs.readFileSync(process.env.CSSFILE,'utf8');
   const imp=css.replace(/\/\*[\s\S]*?\*\//g,'').replace(/\{([^{}]*)\}/g,(m,b)=>'{'+b.split(/;(?![^(]*\))/).map(d=>{d=d.trim();if(!d)return '';return /!important\s*$/.test(d)?d:d+' !important'}).join(';')+'}');
   await p.evaluate(c=>{const st=document.createElement('style');st.textContent='@layer mine,base;@layer mine{'+c+'}';document.head.insertBefore(st,document.head.firstChild)},imp);
   await p.waitForTimeout(800);}
  if(process.env.JSFILES){for(const j of process.env.JSFILES.split(',')){await p.addScriptTag({content:fs.readFileSync(j,'utf8')});} await p.waitForTimeout(1200);}
  await shot('results-top');
  await shot('results-full', true);
  await p.evaluate(()=>window.scrollTo(0,document.body.scrollHeight));await p.waitForTimeout(600);await p.screenshot({path:`${out}/${tag}-bottom.png`});
  await b.close();
})();
