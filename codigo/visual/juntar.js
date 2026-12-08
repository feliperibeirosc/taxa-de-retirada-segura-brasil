// Conta do modo "Juntar dinheiro": guardar todo mês até parar de trabalhar e, depois, tirar todo mês até o fim do plano.
// Mesmos dados e mesmo sorteio do simulacao.py (blocos de meses seguidos, 12 em média), feitos no aparelho de quem usa.
// Tudo em dinheiro de hoje. O dinheiro é tratado como um fundo: guardar compra cotas e tirar vende cotas. O imposto
// incide sobre o ganho de cada cota vendida (preço médio). A divisão entre bolsa e renda fixa é refeita todo mês, sem imposto.
const JUNTAR=(()=>{
  const N=5000,IR=.15,CUSTO=.005,PASSO=0x6D2B79F5,SEMENTE=20261207;
  // rendimento real do fundo e inflação de cada mês da base; menos = pontos a menos por ano no juro real
  function serie(b,w,liq,menos){
    const n=b.ipca.length,fc=liq?(1-CUSTO)**(1/12):1;
    let g=1;for(let i=0;i<n;i++)g*=(1+b.selic[i])/(1+b.ipca[i]);
    g**=12/n;
    const k=((g-menos/100)/g)**(1/12);
    return {r:Float64Array.from(b.ipca,(p,i)=>(w*(1+b.ibov[i])+(1-w)*(1+b.selic[i])*k)*fc/(1+p)),p:Float64Array.from(b.ipca,p=>1+p)};
  }
  // sorteio da trajetória i: sempre igual, para que só o plano mude de uma conta para a outra
  function sorteio(i,nb){
    let s=SEMENTE+Math.imul(i*256,PASSO)|0,at=0,falta=0;
    const u=()=>{s=s+PASSO|0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};
    return ()=>{if(falta)at=(at+1)%nb;else{at=Math.floor(u()*nb);falta=1+Math.floor(Math.log(1-u())/Math.log(11/12))}falta--;return at};
  }
  // o: w (parte na bolsa), liq, menos, n (meses guardando), t (meses tirando), Z (já guardado), M (guarda por mês), G (quer tirar por mês),
  //    atrasos (meses até começar a guardar), anual (devolve o dinheiro ano a ano)
  function simular(b,o){
    const {n,t,Z,M,G,atrasos=[0]}=o,{r,p}=serie(b,o.w,o.liq,o.menos),ir=o.liq?IR:0,nb=r.length,A=(n+t)/12;
    const Q=new Float64Array(t+1),X=new Float64Array(t),teto=new Float64Array(N),pede=atrasos.map(()=>new Float64Array(N));
    const ano=o.anual?Array.from({length:A+1},()=>new Float32Array(N)):0,U0=new Float64Array(atrasos.length),C0=new Float64Array(atrasos.length);
    // cotas que é preciso ter ao parar para tirar R$ 1 por mês até o fim; a = preço médio pago por cota
    const cotas=a=>{let s=0;for(let k=0;k<t;k++){const g=Q[k]-a*X[k];s+=1/(g>0?Q[k]-ir*g:Q[k])}return s};
    for(let i=0;i<N;i++){
      const prox=sorteio(i,nb);
      let q=1,I=1,U=0,C=0;                                  // preço real da cota, índice de preços, cotas e custo de R$ 1 por mês
      for(let m=0;m<n;m++){
        for(let k=0;k<atrasos.length;k++)if(atrasos[k]===m){U0[k]=U;C0[k]=C}
        if(ano&&m%12===0)ano[m/12][i]=(Z+M*U)*q;
        U+=1/q;C+=I;
        const j=prox();q*=r[j];I*=p[j];
      }
      for(let k=0;k<t;k++){Q[k]=q;X[k]=1/I;const j=prox();q*=r[j];I*=p[j]}
      Q[t]=q;
      const tem=Z+M*U,a=tem?(Z+M*C)/tem:0,precisa=cotas(a);
      teto[i]=tem/precisa;
      if(ano){let s=0;for(let k=0;k<=t;k++){if(k%12===0)ano[(n+k)/12][i]=G*precisa<=tem||G*s<tem?Math.max(0,tem-G*s)*Q[k]:0;if(k<t){const g=Q[k]-a*X[k];s+=1/(g>0?Q[k]-ir*g:Q[k])}}}
      // quanto guardar por mês para dar certo nesta trajetória; o preço médio depende da resposta, então repete até assentar
      for(let k=0;k<atrasos.length;k++){
        const u=U-U0[k],c=C-C0[k];let v=0,m=c/u;
        for(let z=0;z<(Z?5:1);z++){v=Math.max(0,(G*cotas(m)-Z)/u);m=(Z+v*c)/(Z+v*u)}
        pede[k][i]=v;
      }
    }
    let sucessos=0;for(let i=0;i<N;i++)sucessos+=teto[i]>=G;
    return {sucessos,teto:teto.sort()[N*.05],guardar:pede.map(x=>x.sort()[N*.95-1]),
      pct:ano?ano.map(x=>(x.sort(),[x[N*.05],(x[N/2-1]+x[N/2])/2,x[N*.95-1]])):null};
  }
  return {N,simular,sorteio};
})();
