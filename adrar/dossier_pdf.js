// Impression de chaque pièce du dossier en PDF A3 paysage avec cartouche (pied de page), échelle ajustée pour que chaque dessin tienne sur une page.
const { chromium } = require('playwright');
const fs = require('fs');
const DIR = '/home/user/habdne/adrar/';
const TMP = process.argv[2];
const SHEETS = JSON.parse(fs.readFileSync(DIR + 'dossier_sheets.json', 'utf8'));
const PROJ = 'Immeuble mixte R+3 — Adrar · Dossier d\'exécution';
const IND = 'D', DATE = '15/12/2026';
const esc = s => s.replace(/&/g, '&amp;').replace(/</g, '&lt;');
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 4000, height: 1200 } });
  const pages = [];
  for (const [code, file, title, lot] of SHEETS) {
    await p.goto('file://' + DIR + file + '.html');
    const isAnnex = file.startsWith('dossier_');
    const info = await p.evaluate(([code, title, isAnnex, lot]) => {
      const st = document.createElement('style');
      st.textContent = '*{-webkit-print-color-adjust:exact;print-color-adjust:exact} body{margin:0 !important} svg{break-inside:avoid;page-break-inside:avoid} ' +
        'tr{break-inside:avoid} h2{break-after:avoid} table{break-inside:auto}';
      document.head.appendChild(st);
      if (!isAnnex) {
        let h = document.querySelector('body > h2');
        if (!h) { h = document.createElement('h2'); h.style.cssText = 'font-size:16px;margin:0 0 6px'; document.body.insertBefore(h, document.body.firstChild); }
        if (lot === 'Architecture') h.textContent = code + ' — ' + title;
      }
      let w = 0, hmax = 0;
      document.querySelectorAll('svg').forEach(s => { if (s.parentElement.closest('svg')) return; const r = s.getBoundingClientRect(); hmax = Math.max(hmax, r.height); });
      document.querySelectorAll('.row').forEach(r => {
        const cs = getComputedStyle(r);
        if (cs.flexWrap === 'nowrap') { let t = 0; const k = [...r.children]; k.forEach(c => t += c.getBoundingClientRect().width); w = Math.max(w, t + (parseFloat(cs.columnGap) || 0) * (k.length - 1) + 30); }
        else r.querySelectorAll(':scope > svg').forEach(s => { w = Math.max(w, s.getBoundingClientRect().width); });
      });
      document.querySelectorAll('body > svg, table').forEach(s => { w = Math.max(w, s.getBoundingClientRect().width); });
      return { w, hmax };
    }, [code, title, isAnnex, lot]);
    // zone imprimable A3 paysage, marges 10 / 10 / 10 / 24 mm → 400 × 263 mm ≈ 1511 × 994 px
    let scale = isAnnex ? 1 : Math.min(1, 1500 / Math.max(info.w, 1), 930 / Math.max(info.hmax + 40, 1));
    scale = Math.max(0.3, Math.round(scale * 1000) / 1000);
    const foot = `<div style="width:100%;margin:0 10mm;font-family:'DejaVu Sans',sans-serif;font-size:8px;color:#222;-webkit-print-color-adjust:exact">
      <table style="width:100%;border-collapse:collapse;border:1.2px solid #1f4e79"><tr>
      <td style="border:1px solid #1f4e79;padding:2px 5px;width:24%">${esc(PROJ)}</td>
      <td style="border:1px solid #1f4e79;padding:2px 5px;width:9%;font-size:11px;font-weight:bold;text-align:center;background:#e8eef7">${esc(code)}</td>
      <td style="border:1px solid #1f4e79;padding:2px 5px;font-size:9px;font-weight:bold">${esc(title)}</td>
      <td style="border:1px solid #1f4e79;padding:2px 5px;width:9%;text-align:center">${esc(lot)}</td>
      <td style="border:1px solid #1f4e79;padding:2px 5px;width:11%;text-align:center">Indice ${IND} · ${DATE}</td>
      <td style="border:1px solid #1f4e79;padding:2px 5px;width:12%;text-align:center">Visa ingénieur / CTC :</td>
      <td style="border:1px solid #1f4e79;padding:2px 5px;width:7%;text-align:center">p. <span class="pageNumber"></span> / <span class="totalPages"></span></td>
      </tr></table></div>`;
    const out = `${TMP}/${String(pages.length).padStart(2, '0')}_${code}.pdf`;
    const opts = s => ({ format: 'A3', landscape: true, printBackground: true, scale: s,
                  margin: { top: '10mm', right: '10mm', bottom: '24mm', left: '10mm' },
                  displayHeaderFooter: true, headerTemplate: '<span></span>', footerTemplate: foot });
    const npages = buf => (buf.toString('latin1').match(/\/Type\s*\/Page[^s]/g) || []).length;
    let buf = await p.pdf(opts(scale)), n0 = npages(buf);
    // évite une dernière page presque vide : réduit l'échelle (jusqu’à −12 %, pour rester lisible) si cela supprime une page
    for (let k = 1; k <= 3 && n0 > 1; k++) {
      const s2 = Math.round(scale * (1 - 0.04 * k) * 1000) / 1000;
      const b2 = await p.pdf(opts(s2));
      if (npages(b2) < n0) { buf = b2; scale = s2; break; }
    }
    fs.writeFileSync(out, buf);
    pages.push({ code, title, file: out, scale });
    console.log(code, file, 'w', Math.round(info.w), 'h', Math.round(info.hmax), 'scale', scale);
  }
  fs.writeFileSync(`${TMP}/index.json`, JSON.stringify(pages));
  await b.close();
})();
