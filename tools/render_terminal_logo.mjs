// Build-time only: rasterize the editable SVG with an installed Chromium.
import fs from 'node:fs/promises';
import path from 'node:path';
import os from 'node:os';
import {spawn} from 'node:child_process';
import {fileURLToPath} from 'node:url';

const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const chrome=process.argv[2];
if(!chrome)throw new Error('Usage: node tools/render_terminal_logo.mjs PATH_TO_CHROMIUM');
const assets=path.join(root,'host/cli/src/rtostwin_cli/assets');
const svg=await fs.readFile(path.join(assets,'ring-logo.svg'),'utf8');
const spec=JSON.parse(await fs.readFile(path.join(assets,'logo-motion.json'),'utf8'));
if(spec.pose_count!==25 || spec.width!==264 || spec.height!==264)throw new Error('Unexpected logo specification');
const profile=await fs.mkdtemp(path.join(os.tmpdir(),'rtostwin-logo-'));
const child=spawn(chrome,['--headless','--no-first-run','--disable-extensions',
  '--disable-background-networking','--remote-debugging-port=0',`--user-data-dir=${profile}`],
  {stdio:'ignore',windowsHide:true});
let ws;
try {
  let lines;
  for(let n=0;n<150;n++){
    try{lines=(await fs.readFile(path.join(profile,'DevToolsActivePort'),'utf8')).trim().split('\n');break}catch{}
    await new Promise(r=>setTimeout(r,100));
  }
  if(!lines)throw new Error('Chromium debugging endpoint did not become ready');
  ws=new WebSocket(`ws://127.0.0.1:${lines[0]}${lines[1]}`);
  await new Promise((resolve,reject)=>{ws.onopen=resolve;ws.onerror=reject});
  let id=0;const pending=new Map();
  ws.onmessage=event=>{const value=JSON.parse(event.data);if(pending.has(value.id)){
    const entry=pending.get(value.id);pending.delete(value.id);clearTimeout(entry.timer);
    value.error?entry.reject(new Error(JSON.stringify(value.error))):entry.resolve(value.result);
  }};
  const call=(method,params={},sessionId)=>new Promise((resolve,reject)=>{
    const key=++id;const timer=setTimeout(()=>{pending.delete(key);reject(new Error(`Timeout: ${method}`))},10000);
    pending.set(key,{resolve,reject,timer});ws.send(JSON.stringify({id:key,method,params,...(sessionId?{sessionId}:{})}));
  });
  const {targetId}=await call('Target.createTarget',{url:'about:blank'});
  const {sessionId}=await call('Target.attachToTarget',{targetId,flatten:true});
  const page=(method,params={})=>call(method,params,sessionId);
  await page('Emulation.setDeviceMetricsOverride',{width:72,height:72,deviceScaleFactor:2,mobile:false});
  await page('Emulation.setDefaultBackgroundColorOverride',{color:{r:0,g:0,b:0,a:0}});
  // Keep the exported SVG's intrinsic size and every path unchanged. Scale its
  // wrapper to the terminal slot, and rotate only the named Figma ring groups.
  await page('Runtime.evaluate',{expression:`document.body.style.cssText='margin:0;background:transparent;overflow:hidden';document.body.innerHTML='<div id="slot"></div>';const slot=document.getElementById('slot');slot.innerHTML=${JSON.stringify(svg)};slot.style.cssText='width:264px;height:264px;transform:scale(${72/spec.width});transform-origin:0 0';`});
  for(let pose=0;pose<spec.pose_count;pose++){
    const transforms=spec.rings.map(ring=>({id:ring.id,angle:ring.rotation_degrees*pose/(spec.pose_count-1)}));
    await page('Runtime.evaluate',{expression:`for(const ring of ${JSON.stringify(transforms)}){const node=document.getElementById(ring.id);if(!node)throw Error('Missing Figma ring '+ring.id);node.setAttribute('transform','rotate('+ring.angle+' ${spec.center[0]} ${spec.center[1]})');}`});
    const {data}=await page('Page.captureScreenshot',{format:'png',captureBeyondViewport:false,clip:{x:0,y:0,width:72,height:72,scale:1}});
    await fs.writeFile(path.join(assets,`logo-${pose}.png`),Buffer.from(data,'base64'));
  }
  await call('Browser.close');
  process.stdout.write('Rendered 25 transparent 144px PNG poses from the Figma SVG and hover specification.\n');
} finally {
  ws?.close();
  if(child.exitCode===null)child.kill();
}
