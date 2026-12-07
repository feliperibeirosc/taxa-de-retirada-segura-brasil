// Captura páginas no Edge/Chrome pelo protocolo DevTools, sem dependências.
import {spawn} from 'node:child_process';import {mkdtempSync,rmSync} from 'node:fs';import {tmpdir} from 'node:os';import {join} from 'node:path';
const EXE=process.env.NAVEGADOR||'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
export async function abrir(){
  const dir=mkdtempSync(join(tmpdir(),'cap-')),porta=9300+Math.floor(Math.random()*500);
  const p=spawn(EXE,['--headless=new','--remote-debugging-port='+porta,'--user-data-dir='+dir,'--no-first-run','--allow-file-access-from-files','--hide-scrollbars','--force-color-profile=srgb','about:blank'],{stdio:'ignore'});
  let alvo;for(let i=0;i<80&&!alvo;i++){await new Promise(r=>setTimeout(r,150));try{alvo=(await(await fetch(`http://127.0.0.1:${porta}/json`)).json()).find(x=>x.type==='page')}catch{}}
  const ws=new WebSocket(alvo.webSocketDebuggerUrl);await new Promise(r=>ws.onopen=r);
  let id=0;const esp=new Map(),ev=new Map(),erros=[];
  ws.onmessage=m=>{const d=JSON.parse(m.data);if(d.id){const [ok,no]=esp.get(d.id);esp.delete(d.id);d.error?no(new Error(d.error.message)):ok(d.result)}else{if(d.method==='Runtime.exceptionThrown')erros.push(d.params.exceptionDetails.exception?.description||d.params.exceptionDetails.text);ev.get(d.method)?.()}};
  const cmd=(method,params={})=>new Promise((ok,no)=>{esp.set(++id,[ok,no]);ws.send(JSON.stringify({id,method,params}))});
  await cmd('Page.enable');await cmd('Runtime.enable');
  const js=async e=>{const r=await cmd('Runtime.evaluate',{expression:e,awaitPromise:true,returnByValue:true});if(r.exceptionDetails)throw new Error(r.exceptionDetails.exception?.description);return r.result.value};
  return {cmd,js,erros,
    tamanho:(width,height,deviceScaleFactor=1,mobile=false)=>cmd('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor,mobile}),
    ir:async url=>{const c=new Promise(r=>ev.set('Page.loadEventFired',r));await cmd('Page.navigate',{url});await c;await js('document.fonts.ready.then(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))))')},
    foto:async(clip,format='png')=>Buffer.from((await cmd('Page.captureScreenshot',{format,...(format==='jpeg'?{quality:96}:{}),...(clip?{clip:{scale:1,...clip},captureBeyondViewport:true}:{})})).data,'base64'),
    fechar:async()=>{try{await cmd('Browser.close')}catch{}await new Promise(r=>setTimeout(r,500));p.kill();try{rmSync(dir,{recursive:true,force:true})}catch{}}};
}
