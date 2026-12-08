const { chromium } = require('playwright');
(async () => { const b = await chromium.launch(); const p = await b.newPage({viewport:{width:1300,height:900}, deviceScaleFactor:2});
await p.goto('file:///home/user/habdne/adrar/esquisse4.html'); await p.screenshot({path:'/home/user/habdne/adrar/esquisse4.png', fullPage:true}); await b.close(); })();
