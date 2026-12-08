const { chromium } = require('playwright');
(async () => { const b = await chromium.launch(); const p = await b.newPage({viewport:{width:1150,height:900}, deviceScaleFactor:2});
await p.goto('file:///home/user/habdne/adrar/esquisse3.html'); await p.screenshot({path:'/home/user/habdne/adrar/esquisse3.png', fullPage:true}); await b.close(); })();
