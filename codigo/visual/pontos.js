// Desenhos em pontos, no estilo do projeto Moonphase: 100 pessoas e figuras em retícula.
const PONTOS=(()=>{
  const pessoa='<circle cx="10" cy="6" r="4.6"/><path d="M2 24v-5.2C2 14.6 5.4 12.4 10 12.4s8 2.2 8 6.4V24a1.6 1.6 0 0 1-1.6 1.6H3.6A1.6 1.6 0 0 1 2 24Z"/>';
  // grade de pessoas: as n primeiras acesas; col = pessoas por linha
  const pessoas=(n,{col=20,total=100,extra=''}={})=>`<svg class="gente ${extra}" viewBox="0 0 ${col*24-4} ${Math.ceil(total/col)*32-5}" aria-hidden="true">${Array.from({length:total},(_,i)=>`<g class="${i<n?'':'f'}" transform="translate(${i%col*24} ${Math.floor(i/col)*32})">${pessoa}</g>`).join('')}</svg>`;
  const acender=(svg,n)=>svg.querySelectorAll('g').forEach((g,i)=>g.classList.toggle('f',i>=n));
  // figura: desenho em um quadro de 200x200 transformado em pontos cujo tamanho segue a área coberta
  const FIG={
    moeda:g=>{g.beginPath();g.arc(100,100,92,0,7);g.fill();g.globalCompositeOperation='destination-out';g.lineWidth=7;g.beginPath();g.arc(100,100,74,0,7);g.stroke();g.font='700 78px Outfit';g.textAlign='center';g.fillText('R$',100,128)},
    cofre:g=>{g.beginPath();g.ellipse(98,104,72,54,0,0,7);g.fill();g.fillRect(52,140,20,38);g.fillRect(122,140,20,38);g.beginPath();g.moveTo(134,62);g.lineTo(162,34);g.lineTo(164,78);g.fill();g.beginPath();g.ellipse(168,104,20,17,0,0,7);g.fill();g.lineWidth=8;g.beginPath();g.arc(20,92,14,0,5);g.stroke();g.globalCompositeOperation='destination-out';g.fillRect(74,56,44,9);g.beginPath();g.arc(144,88,6,0,7);g.fill()},
    texto:(g,t)=>{let s=200;g.textAlign='center';do g.font=`600 ${--s}px Outfit`;while(g.measureText(t).width>188);g.fillText(t,100,100+s*.35)},
  };
  function figura(cv,nome,{n=46,es=.22,t}={}){
    const S=Math.round(cv.clientWidth*Math.max(1,Math.min(devicePixelRatio||1,2)));if(!S)return;cv.width=cv.height=S;
    const o=document.createElement('canvas');o.width=o.height=400;const h=o.getContext('2d',{willReadFrequently:true});h.scale(2,2);FIG[nome](h,t);
    const d=h.getImageData(0,0,400,400).data,p=400/n,e=S/n,g=cv.getContext('2d'),cs=getComputedStyle(cv),mx=e*(parseFloat(cs.getPropertyValue('--dot-scale'))||.5);
    g.fillStyle=cs.getPropertyValue('--dot').trim();
    for(let l=0,y=p/2;y<400;y+=p*.866,l++)for(let x=l%2?p:p/2;x<400;x+=p){let a=0;for(let j=-2;j<3;j++)for(let i=-2;i<3;i++){const X=Math.round(x+i*p/5),Y=Math.round(y+j*p/5);if(X>=0&&Y>=0&&X<400&&Y<400)a+=d[(Y*400+X)*4+3]}a/=6375;
      const dentro=Math.hypot(x-200,y-200)<198;if(a<.08&&!dentro)continue;g.globalAlpha=a<.08?es:1;g.beginPath();g.arc(x*S/400,y*S/400,a<.08?e*.09:mx*Math.sqrt(a),0,7);g.fill()}
    g.globalAlpha=1;
  }
  return {pessoas,acender,figura};
})();
