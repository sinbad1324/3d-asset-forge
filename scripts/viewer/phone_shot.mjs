// Real-time phone-size screenshots of a local page (headless Chrome, DevTools protocol), then plays the second clip, then shows it without texture.
// node phone_shot.mjs <chrome.exe> <empty profile dir> <http://127.0.0.1:PORT/> <out prefix>   (serve the folder first: python -m http.server PORT --bind 127.0.0.1)
import {spawn} from 'child_process'; import fs from 'fs';
const [,,exe,dir,url,out]=process.argv, p=spawn(exe,['--headless=new','--remote-debugging-port=9333','--user-data-dir='+dir,'--window-size=412,860','about:blank'],{stdio:'ignore'}), w=t=>new Promise(r=>setTimeout(r,t));
try{ let t; for(let i=0;i<20&&!t;i++){await w(500); try{t=(await (await fetch('http://127.0.0.1:9333/json')).json()).find(x=>x.type==='page')}catch{}}
const s=new WebSocket(t.webSocketDebuggerUrl); await new Promise(r=>s.onopen=r); let id=0; const wait={}; s.onmessage=m=>{const d=JSON.parse(m.data); if(d.id)wait[d.id]?.(d.result); else if(/exception|entryAdded/.test(d.method))console.log(JSON.stringify(d.params).slice(0,400))};
const c=(method,params={})=>new Promise(r=>{wait[++id]=r; s.send(JSON.stringify({id,method,params}))}); const ev=async e=>(await c('Runtime.evaluate',{expression:e})).result?.value;
await c('Runtime.enable'); await c('Log.enable'); await c('Emulation.setDeviceMetricsOverride',{width:390,height:800,deviceScaleFactor:2,mobile:true}); await c('Page.navigate',{url});
let m; for(let i=0;i<40;i++){await w(500); m=await ev("document.getElementById('msg')?.textContent"); if(/triangles|pas charg/.test(m||''))break} console.log('STATUS',m);
const shot=async n=>fs.writeFileSync(out+n+'.png',Buffer.from((await c('Page.captureScreenshot')).data,'base64'));
await w(700); await shot(1); console.log('CLIPS',await ev("[...document.querySelectorAll('#clips button')].map(b=>b.textContent).join(', ')")); await ev("document.querySelectorAll('#clips button')[1]?.click()"); await w(600); await shot(2); await ev("document.getElementById('tex').click()"); await w(400); await shot(3);
}finally{p.kill()} process.exit(0)
