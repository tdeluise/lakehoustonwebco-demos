// usage: node aicard.js <site checkout> <out dir> <jobs.json>   -> <out dir>/<slug>-ai.jpg
//
// Builds the "What ChatGPT says when people look for you" card for walk-ins, texts and emails.
// Left: the question you asked an AI assistant and the businesses it actually named, with this
// business shown as "not mentioned" (or highlighted, if it was named). Right: phone screenshot of
// the demo plus the business's real rating.
//
// IMPORTANT: only put in what the AI really answered. Ask it yourself (phone or computer), copy the
// names it gave, in order, and note the date. Answers change from day to day and person to person,
// so the card always prints the date and "answers change". Never edit the list to look worse.
//
// jobs.json (keep it out of the repo; it can hold competitor names):
// [{"slug": "perfect-nails-and-spa-bryan",
//   "engine": "ChatGPT",                         // or "Google AI", "Gemini", "Siri"...
//   "question": "best nail salon in Bryan TX",
//   "named": ["Salon A", "Salon B", "Salon C"],  // exactly as the AI listed them
//   "asked_on": "Nov 29, 2026",
//   "rating": "4.6\u2605 \u00b7 31 Google reviews",   // optional: copy from Google the same day
//   "lang": "en"}]                               // "en" or "es"
// The business name comes from _tools/pro/<slug>.json or _tools/sites/<slug>.json.
const {chromium} = require('playwright');
const fs = require('fs'), path = require('path');
const [GHP, OUT, JOBS] = process.argv.slice(2);
const esc = s => String(s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const norm = s => String(s).toLowerCase().normalize('NFKD').replace(/[̀-ͯ]/g, '').replace(/&/g, 'and').replace(/[^a-z0-9]+/g, ' ').trim();

const T = {
  en: {asked: e => `We asked ${e}:`, says: e => `What ${e} recommends`, you: 'Your business', notIn: 'Not mentioned',
       youIn: n => `Mentioned at #${n}`, right: 'Your customers already love you', ask: 'Let’s get you on this list',
       foot: (e, d) => `${e} answer, ${d}. AI answers change from day to day.`, demo: 'The site I made you'},
  es: {asked: e => `Le preguntamos a ${e}:`, says: e => `Lo que ${e} recomienda`, you: 'Su negocio', notIn: 'No aparece',
       youIn: n => `Aparece en el #${n}`, right: 'Sus clientes ya lo quieren', ask: 'Vamos a ponerlo en esta lista',
       foot: (e, d) => `Respuesta de ${e}, ${d}. Las respuestas de la IA cambian de un día a otro.`, demo: 'El sitio que le hice'},
};

function spec(slug) {
  for (const dir of ['pro', 'sites']) {
    const f = path.join(GHP, '_tools', dir, slug + '.json');
    if (fs.existsSync(f)) return JSON.parse(fs.readFileSync(f, 'utf8'));
  }
  throw new Error('no spec for ' + slug);
}

(async () => {
  const jobs = JSON.parse(fs.readFileSync(JOBS, 'utf8'));
  fs.mkdirSync(OUT, {recursive: true});
  const b = await chromium.launch();
  const ph = await b.newPage({viewport: {width: 390, height: 760}, deviceScaleFactor: 2});
  const comp = await b.newPage({viewport: {width: 1000, height: 600}});
  for (const j of jobs) {
    try {
      if (!j.named || !j.named.length || !j.question || !j.asked_on) throw new Error('job needs question, named and asked_on');
      const s = spec(j.slug), t = T[j.lang] || T.en, eng = j.engine || 'ChatGPT';
      const me = norm(s.name), meShort = norm(s.short || s.name);
      const pos = j.named.findIndex(n => { const x = norm(n); return x === me || x === meShort || (x.length >= 6 && (x.includes(meShort) || me.includes(x))); });
      const url = 'file://' + path.resolve(GHP) + '/' + j.slug + '/index.html';
      await ph.goto(url, {waitUntil: 'load', timeout: 20000});
      await ph.addStyleTag({content: '.reveal{opacity:1!important;transform:none!important;transition:none!important}.callbar,.demo{display:none!important}'});
      await ph.waitForTimeout(400);
      const shot = (await ph.screenshot({type: 'png'})).toString('base64');
      const rows = j.named.map((n, i) => `<li class="${i === pos ? 'me' : ''}"><span class="n">${i + 1}</span>${esc(n)}</li>`).join('');
      const youRow = pos < 0
        ? `<div class="you miss"><b>${esc(s.name)}</b><span>${t.notIn}</span></div>`
        : `<div class="you hit"><b>${esc(s.name)}</b><span>${t.youIn(pos + 1)}</span></div>`;
      const r = j.rating || '';  // check Google the same day; specs and pages can be out of date
      await comp.setContent(`<!doctype html><html><head><meta charset="utf-8"><style>
      *{box-sizing:border-box}body{margin:0;width:1000px;background:#f3f5f4;font:16px/1.35 Arial,Helvetica,sans-serif;color:#13262a}
      .wrap{display:flex;gap:30px;padding:30px 34px 18px;align-items:stretch}
      .col{flex:1;display:flex;flex-direction:column}
      .lab{align-self:flex-start;font-weight:800;font-size:14px;letter-spacing:.1em;text-transform:uppercase;margin:0 0 14px;padding:7px 14px;border-radius:999px}
      .l .lab{background:#e3e7e6;color:#4a5b5e}.r .lab{background:#13262a;color:#fff}
      .q{background:#13262a;color:#fff;border-radius:18px 18px 4px 18px;padding:12px 16px;font-size:17px;align-self:flex-end;max-width:90%;margin-bottom:12px}
      .a{background:#fff;border-radius:18px 18px 18px 4px;padding:14px 18px;box-shadow:0 6px 20px rgba(0,0,0,.07)}
      .a h3{margin:0 0 8px;font-size:15px;color:#4a5b5e}
      ol{list-style:none;margin:0;padding:0}li{display:flex;gap:10px;align-items:center;padding:8px 0;border-bottom:1px solid #edf0ef;font-size:17px;font-weight:600}
      li:last-child{border-bottom:0}.n{flex:none;width:26px;height:26px;border-radius:50%;background:#e3e7e6;display:grid;place-items:center;font-size:13px;color:#4a5b5e}
      li.me{color:#0f7a3d}li.me .n{background:#0f7a3d;color:#fff}
      .you{margin-top:14px;border-radius:14px;padding:12px 16px;display:flex;justify-content:space-between;align-items:center;gap:12px;font-size:17px}
      .you span{font-weight:800;white-space:nowrap}.miss{background:#fde8e6;border:2px dashed #c0392b}.miss span{color:#c0392b}
      .hit{background:#e5f5ea;border:2px solid #0f7a3d}.hit span{color:#0f7a3d}
      .r{align-items:center}.phone{width:250px;border:9px solid #13262a;border-radius:32px;overflow:hidden;background:#fff;box-shadow:0 14px 34px rgba(0,0,0,.22)}
      .phone img{width:100%;display:block}.stars{margin-top:14px;font-weight:800;font-size:18px}
      .ask{margin-top:6px;font-weight:800;font-size:20px;color:#0f7a3d;text-align:center}
      .foot{padding:0 34px 18px;color:#6b7b7d;font-size:12.5px}
      </style></head><body><div class="wrap">
      <div class="col l"><div class="lab">${t.asked(esc(eng))}</div><div class="q">“${esc(j.question)}”</div>
        <div class="a"><h3>${t.says(esc(eng))}</h3><ol>${rows}</ol></div>${youRow}</div>
      <div class="col r"><div class="lab">${t.demo}</div><div class="phone"><img src="data:image/png;base64,${shot}"></div>
        ${r ? `<div class="stars">${esc(r)}</div>` : ''}<div class="ask">${pos < 0 ? t.ask : t.right}</div></div>
      </div><div class="foot">${esc(t.foot(eng, j.asked_on))}</div></body></html>`);
      await comp.waitForTimeout(150);
      await comp.screenshot({path: path.join(OUT, j.slug + '-ai.jpg'), type: 'jpeg', quality: 85, fullPage: true});
      console.log('ok', j.slug, pos < 0 ? 'not mentioned' : 'mentioned #' + (pos + 1));
    } catch (e) { console.log('ERR', j.slug, String(e).slice(0, 160)); }
  }
  await b.close();
})();
