const { chromium } = require('playwright');
(async () => { const b = await chromium.launch(); const p = await b.newPage({viewport:{width:1400,height:900}, deviceScaleFactor:2});
for (const n of process.argv.slice(2)) { await p.goto('file:///home/user/habdne/adrar/' + n + '.html'); await p.screenshot({path:'/home/user/habdne/adrar/' + n + '.png', fullPage:true}); }
await b.close(); })();
