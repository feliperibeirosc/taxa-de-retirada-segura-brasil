// node visual/gerar.mjs                      : carrosséis (PNG) das peças 1 a 5 em ../../pecas/carrosseis e ../publicar/site/og.png
// node visual/gerar.mjs qr                   : folha com o QR code e o endereço do site em ../../E3-G04-qr-code.pdf
// node visual/gerar.mjs 4                    : vídeo narrado da peça 4 em ../../pecas/videos (precisa do ffmpeg)
// node visual/gerar.mjs 4 pasta 3 20 45      : só fotos de amostra nesses segundos
import {abrir} from './captura.mjs';
import {spawn} from 'node:child_process';
import {writeFileSync,mkdirSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
const raiz=fileURLToPath(new URL('../../pecas/',import.meta.url)),audio=fileURLToPath(new URL('../audio/',import.meta.url));
const [v,pasta,...am]=process.argv.slice(2),n=await abrir(),url=new URL('cenas.html',import.meta.url).href,esp=t=>new Promise(r=>setTimeout(r,t));
if(v==='qr'){
  await n.ir(new URL('qr.html',import.meta.url).href);
  writeFileSync(fileURLToPath(new URL('../../E3-G04-qr-code.pdf',import.meta.url)),Buffer.from((await n.cmd('Page.printToPDF',{printBackground:true,preferCSSPageSize:true})).data,'base64'));
}else if(!v){
  await n.tamanho(1080,1350);await n.ir(url);await esp(900);
  await n.js(`document.head.insertAdjacentHTML('beforeend','<style id=med>.q::before{display:none}</style>')`);
  const qs=await n.js(`[...document.querySelectorAll('.q')].map(s=>({id:s.id,nome:PECAS[s.id[1]].nome,y:s.offsetTop,estouro:Math.max(s.scrollHeight-s.clientHeight,...[...s.querySelectorAll('.m')].map(m=>m.scrollHeight-m.clientHeight)),larg:s.scrollWidth-s.clientWidth}))`);
  await n.js('med.remove()');
  for(const s of qs){
    const d=`${raiz}carrosseis/${s.nome}`;mkdirSync(d,{recursive:true});
    writeFileSync(`${d}/quadro-${s.id.split('-')[1]}.png`,await n.foto({x:0,y:s.y,width:1080,height:1350}));
    if(s.estouro>0||s.larg>0)console.log('ESTOURO',s);
  }
  // imagem que aparece quando o endereço do site é compartilhado (WhatsApp, redes sociais)
  await n.tamanho(1200,630);await n.ir(new URL('og.html',import.meta.url).href);await esp(500);
  const site=fileURLToPath(new URL('../publicar/site/',import.meta.url));mkdirSync(site,{recursive:true});
  writeFileSync(site+'og.png',await n.foto());
}else{
  await n.tamanho(1080,1920);await n.ir(url+'?v='+v);await esp(1200);
  const D=await n.js('DUR'),P=await n.js(`({nome:PECAS[${v}].nome,fx:PECAS[${v}].fx})`);
  if(am.length)for(const t of am){for(let k=0;k<3;k++){await n.js(`quadro(${t})`);await esp(350)}writeFileSync(`${pasta}/v${v}_${t.padStart(4,'0')}.png`,await n.foto())}
  else{
    mkdirSync(raiz+'videos',{recursive:true});
    // mistura: voz em primeiro plano, trilha baixa que cede à voz, efeitos discretos
    const G={moeda:-9,passagem:8,acerto:-11,alerta:-11,toque:-8};
    const ent=['-i',`${audio}voz${v}.mp3`,'-stream_loop','-1','-i',audio+'trilha.mp3',...P.fx.flatMap(f=>['-i',`${audio}${f[0]}.mp3`])];
    const fc=[
      `[1:a]aresample=48000,aformat=channel_layouts=stereo,apad,atrim=0:${D},asplit[vz][sc]`,
      `[2:a]aresample=48000,volume=-13dB,atrim=0:${D},afade=t=in:d=0.6,afade=t=out:st=${D-1.8}:d=1.8[m0]`,
      `[m0][sc]sidechaincompress=threshold=0.03:ratio=5:attack=40:release=500[m]`,
      ...P.fx.map((f,i)=>`[${i+3}:a]aresample=48000,aformat=channel_layouts=stereo,volume=${G[f[0]]}dB,adelay=${Math.round(f[1]*1000)}:all=1[f${i}]`),
      `[vz][m]${P.fx.map((_,i)=>`[f${i}]`).join('')}amix=inputs=${P.fx.length+2}:normalize=0:duration=longest,atrim=0:${D},loudnorm=I=-15:TP=-1.5:LRA=9,aresample=48000[a]`].join(';');
    const f=spawn('ffmpeg',['-y','-loglevel','error','-f','image2pipe','-framerate','30','-c:v','mjpeg','-i','-',...ent,'-filter_complex',fc,'-map','0:v','-map','[a]','-c:v','libx264','-crf','19','-preset','medium','-pix_fmt','yuv420p','-vf','scale=in_range=pc:out_range=tv','-color_range','tv','-c:a','aac','-b:a','192k','-movflags','+faststart','-t',String(D),`${raiz}videos/${P.nome}.mp4`],{stdio:['pipe','inherit','inherit']});
    f.stdin.on('error',()=>{});
    for(let k=0;k<D*30;k++){await n.js(`quadro(${k/30});new Promise(r=>requestAnimationFrame(r))`);if(!f.stdin.write(await n.foto(null,'jpeg')))await new Promise(r=>f.stdin.once('drain',r))}
    f.stdin.end();await new Promise(r=>f.on('close',r));
  }
}
console.log('ok',v||'carrosséis',n.erros);await n.fechar();
