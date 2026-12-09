(function(){
const D=window.DATA,NEWS=window.NEWS||{},$=s=>document.querySelector(s);
const esc=s=>String(s==null?'':s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const ys=o=>Object.keys(o).sort(),SY=ys(D.sector.s),FY=ys(D.sector.f),SLY=SY[SY.length-1],SLP=SY[SY.length-2],FLY=FY[FY.length-1],YRS=ys(Object.assign({},D.sector.s,D.sector.f));
const U='https://www.hesa.ac.uk/data-and-analysis';
const SS={l:'HESA Student Table 1',u:U+'/students/table-1'},SF={l:'HESA Finance Table 1',u:U+'/finances/table-1'},S6={l:'HESA Finance Table 6',u:U+'/finances/table-6'};
const a=(s)=>`<a href="${s.u}" target="_blank" rel="noopener">${s.l}</a>`;
const pct=(x,y)=>(x==null||y==null||y===0)?null:x/y*100;
const chg=(x,y)=>(x==null||y==null||y===0)?null:(x/y-1)*100;
const f1=n=>n==null?'Not available':n.toFixed(1)+'%',f2=n=>n==null?'Not available':n.toFixed(2)+'%';
const num=n=>n==null?'Not available':Math.round(n).toLocaleString('en-GB');
const gbp=n=>'£'+Math.round(n).toLocaleString('en-GB');
const fmtD=d=>new Date(d+'T12:00:00Z').toLocaleDateString('en-GB',{day:'numeric',month:'short',year:'numeric'});
const items=(rows)=>rows.map((r,i)=>`<div class="item"><div class="n">${r.n??''}</div><div class="b"><div>${r.name}</div>${r.d?`<div class="d">${r.d}</div>`:''}</div>${r.v?`<div class="v">${r.v}</div>`:''}</div>`).join('');
const callout=(t,b)=>`<div class="callout"><b>${t}</b>${b}</div>`;
const facts=r=>`<div class="facts">${r.map(x=>`<div><span>${x[0]}</span><span>${x[1]}</span></div>`).join('')}</div>`;
const btns=(opts,val,attr)=>`<div class="row">${opts.map(o=>`<button class="${o[0]===val?'sel':''}" data-${attr}="${esc(o[0])}">${esc(o[1])}</button>`).join('')}</div>`;

/* ---- BD ---- */
const prov=Object.entries(D.prov).filter(([,p])=>p.s[SLY]&&p.s[SLY][0]>0).map(([id,p])=>({id,n:p.n,tot:p.s[SLY][0]})).sort((x,y)=>y.tot-x.tot);
function metrics(id){const p=D.prov[id],sec=D.sector,s24=p.s[SLY]||[],s23=p.s[SLP]||[],f24=p.f[FLY]||[],ss24=sec.s[SLY],ss23=sec.s[SLP],sf24=sec.f[FLY];
const sE=(s23[5]??0)<100,sP=(s23[6]??0)<100;
return[
{id:'intl',label:'International student fees, share of total income',sector:pct(sf24[5],sf24[0]),val:pct(f24[5],f24[0]),hw:true,band:5,src:S6,year:FLY,angle:'Heavy reliance on international fees. OfS names over-reliance on international fee income as a persistent risk, so lead with diversification: new markets, transnational education, UK and research growth.'},
{id:'tui',label:'Tuition fees and education contracts, share of total income',sector:pct(sf24[1],sf24[0]),val:pct(f24[1],f24[0]),hw:true,band:5,src:SF,year:FLY,angle:'Income is concentrated in fees. Pitch an income-diversification review: research, commercial, philanthropy and professional education.'},
{id:'uk',label:'Students with a UK permanent address, share of enrolments',sector:pct(ss24[1],ss24[0]),val:pct(s24[1],s24[0]),hw:false,band:5,src:SS,year:SLY,angle:'A large non-UK student base means more exposure to visa and market shifts. Offer international market and pipeline research.'},
{id:'neu',label:'Non-EU entrants, change on previous year',sector:chg(ss24[5],ss23[5]),val:sE?null:chg(s24[5],s23[5]),hw:false,band:3,src:SS,year:SLY+' vs '+SLP,angle:'International recruitment is falling faster than the sector. Offer a recruitment diagnostic: proposition, pricing and agent or partner channels.',caution:sE?'Fewer than 100 non-EU entrants last year, so the change is too noisy to use.':''},
{id:'pgt',label:'Postgraduate taught entrants, change on previous year',sector:chg(ss24[6],ss23[6]),val:sP?null:chg(s24[6],s23[6]),hw:false,band:3,src:SS,year:SLY+' vs '+SLP,angle:"Postgraduate taught demand is weakening. Offer a portfolio and pricing review of Master's courses.",caution:sP?'Fewer than 100 postgraduate taught entrants last year, so the change is too noisy to use.':''},
{id:'sur',label:'Surplus or deficit for the year, share of total income',sector:pct(sf24[4],sf24[0]),val:pct(f24[4],f24[0]),hw:false,band:3,src:SF,year:FLY+' (includes pension adjustments)',angle:'A weak or negative result puts cost and income resilience first. Offer a recovery and income-plan review.'}];}
function status(m,v){if(v==null||m.sector==null)return'No data';const w=m.hw?v-m.sector:m.sector-v;return w>m.band?'Pressure signal':w<-m.band?'Ahead of sector':'In line';}
function series(id,kind){const p=D.prov[id],sec=D.sector;return(kind==='income'?YRS.filter(y=>D.sector.f[y]):YRS.filter(y=>D.sector.s[y])).map(y=>{let v=null;
if(kind==='enrol')v=pct(p.s[y]?.[0],sec.s[y]?.[0]);else if(kind==='nonuk'){const x=p.s[y],z=sec.s[y];v=x&&z&&x[2]!=null&&x[3]!=null?pct(x[2]+x[3],z[2]+z[3]):null}else v=pct(p.f[y]?.[0],sec.f[y]?.[0]);return{y,v}});}
function chart(data,label){const W=360,H=250,L=22,R=22,T=52,B=34;const vs=data.filter(d=>d.v!=null).map(d=>d.v);if(!vs.length)return'';
let lo=Math.min(...vs),hi=Math.max(...vs);const pad=(hi-lo)*.12||.05;lo-=pad;hi+=pad;
const X=i=>L+(data.length>1?i*(W-L-R)/(data.length-1):(W-L-R)/2),Y=v=>T+(hi-v)*(H-T-B)/(hi-lo);
let path='',pen=false;data.forEach((d,i)=>{if(d.v==null){pen=false;return}path+=(pen?'L':'M')+X(i).toFixed(1)+' '+Y(d.v).toFixed(1);pen=true});
const dots=data.map((d,i)=>d.v==null?'':`<circle cx="${X(i).toFixed(1)}" cy="${Y(d.v).toFixed(1)}" r="3.5" fill="#f7941d"><title>${d.y}: ${d.v.toFixed(2)}%</title></circle><text transform="translate(${(X(i)+4).toFixed(1)} ${(Y(d.v)-9).toFixed(1)}) rotate(-90)" text-anchor="start" font-size="11.5" font-weight="600" fill="#00264d" stroke="#ffffff" stroke-width="3" paint-order="stroke" stroke-linejoin="round">${d.v.toFixed(2)}%</text>`).join('');
const xl=[0,Math.floor(data.length/2),data.length-1].map(i=>`<text x="${X(i).toFixed(1)}" y="${H-8}" text-anchor="${i===0?'start':i===data.length-1?'end':'middle'}">${data[i].y}</text>`).join('');
return`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(label)}" width="100%"><path d="${path}" fill="none" stroke="#f7941d" stroke-width="2.5"/>${dots}${xl}</svg>
<details><summary>View chart data</summary><table>${data.map(d=>`<tr><td>${d.y}</td><td>${d.v==null?'No data':d.v.toFixed(2)+'%'}</td></tr>`).join('')}</table></details>`;}
const TOP={cuts:['Cost and portfolio restructuring','Offer a fast course-viability and cost review: which programmes carry their cost, which markets sustain income, and what to protect.'],
finance:['Income resilience','Open a conversation on financial planning: income mix, scenarios for fee and recruitment shocks, and which choices to make first.'],
intl:['International recruitment and partnerships','Offer market intelligence and a diversification plan: which countries, partner types and routes to grow, and what to cut back.'],
tne:['Transnational education','Offer a benchmark of partnership and transnational models: economics, quality risk and which markets fit.'],
partner:['Partnership value','Offer a review of what the partnership should deliver: pipeline, income, research and reputation, and how to measure it.'],
research:['Research impact and commercialisation','Offer research positioning work: where the institution is strong, who funds it, and how to turn it into income and partnerships.'],
funding:['Funding wins and delivery','Offer support to turn new funding into evidence: outcomes measures, delivery plans and the case for the next bid.'],
studentsvc:['Student experience and retention','Offer a student-voice and retention study: what drives continuation and satisfaction, and what to prioritise.'],
ai:['AI strategy and skills','Offer an AI readiness review for teaching, research and operations, with peer benchmarks.'],
governance:['Reputation and policy governance','Offer a stakeholder and policy review: how decisions are made, tested and explained to students, staff and regulators.'],
cyber:['Resilience and trust after a data incident','Offer a resilience and communications review: continuity planning, student and staff trust, and sector lessons.'],
rank:['Using recognition in recruitment','Offer positioning work: how to turn awards and rankings into recruitment and partnership messages that applicants and partners act on.'],
strategy:['Strategy and sector outlook',"Offer a horizon scan: demand, funding and policy scenarios for the next five years, tied to the institution's strategy."],
outcomes:['Student outcomes',"Offer a student outcomes benchmark: continuation, completion and progression against peers, and the regulator's expectations."],
recruit:['Course demand and recruitment','Offer demand forecasting for health and professional courses: where recruitment is weak, where to invest.'],
capital:['Estates and capital programmes','Offer a business-case review for new facilities: demand, utilisation, funding and return.'],
enterprise:['Enterprise and regional growth','Offer an engagement and enterprise review: which regional and industry links create income and student opportunities.'],
engage:['Public and community engagement','Offer an impact framework for engagement work, so it can be shown to funders and regulators.'],
heritage:['Institutional reputation and community','Offer a stakeholder perception study, covering communities, alumni and partners.']};
const bd={mode:'share',sel:(prov.find(p=>p.n.includes('University of Manchester'))||prov[0]).id,q:'',kind:'enrol',edits:{}};
function bdView(){
const p=D.prov[bd.sel];
const m=bd.q.trim().length>1?prov.filter(x=>x.n.toLowerCase().includes(bd.q.trim().toLowerCase())).slice(0,6):prov.slice(0,6);
let h=`<h2 class="hb">Higher education benchmarker</h2>`+
btns([['share','Market share, benchmarks and news'],['screen','Prospect screener']],bd.mode,'mode');
h+=`<h2>Provider: ${esc(p.n)}</h2><label>Search providers<input type="text" id="q" value="${esc(bd.q)}" placeholder="e.g. Leeds, Open University, Warwick"></label>
<div class="row">${m.map(x=>`<button class="sm ${x.id===bd.sel?'dark':''}" data-pick="${x.id}">${esc(x.n)}</button>`).join('')}</div>
<p class="cap">${bd.q.trim().length>1?m.length+' match'+(m.length===1?'':'es')+' shown':'Showing the six largest by '+SLY+' enrolments. Type to search all 300 or so providers.'}</p>`;
return h+(bd.mode==='share'?shareView():screenView());}
const sum2=o=>o&&o[2]!=null&&o[3]!=null?o[2]+o[3]:null;
function stat(id,k){const p=D.prov[id],sec=D.sector,y1=k==='income'?FLY:SLY,y0='2019/20',g=(o,y)=>k==='income'?o.f[y]?.[0]:k==='nonuk'?sum2(o.s[y]):o.s[y]?.[0],S=(y)=>sec.f[y]||sec.s[y];
const sx=y=>k==='income'?sec.f[y]?.[0]:k==='nonuk'?sum2(sec.s[y]):sec.s[y]?.[0];
const x1=g(p,y1),x0=g(p,y0),s1=pct(x1,sx(y1)),s0=pct(x0,sx(y0));return{share:s1,dp:s1!=null&&s0!=null?s1-s0:null,gp:chg(x1,x0)};}
const RKC={};function rkAll(k){return RKC[k]||(RKC[k]=Object.keys(D.prov).map(id=>Object.assign({id},stat(id,k))));}
function rankIn(rows,key,id){const r=Math.round,vs=rows.map(x=>[x.id,x[key]]).filter(x=>x[1]!=null&&isFinite(x[1])),me=vs.find(x=>x[0]===id);if(!me)return null;const m=r(me[1]*1e4),gt=vs.filter(x=>r(x[1]*1e4)>m).length,eq=vs.filter(x=>r(x[1]*1e4)===m).length-1;return(eq?'joint ':'')+(gt+1)+'/'+vs.length;}
const rk=t=>t?`<span class="rk">rank ${t}</span>`:'';
let MC=null;function metAll(){return MC||(MC=Object.keys(D.prov).map(id=>{try{return{id,m:metrics(id)}}catch(e){return null}}).filter(Boolean));}
let LC=null;function latAll(){return LC||(LC=Object.keys(D.prov).map(id=>{const p=D.prov[id];return{id,e:p.s[SLY]?.[0]>0?p.s[SLY][0]:null,n:sum2(p.s[SLY]),i:p.f[FLY]?.[0]>0?p.f[FLY][0]:null}}));}
const LIVE={};
const coreN=n=>n.trim().replace(/^the\s+/i,'');
function nameIn(nm,title){const re=new RegExp(nm.replace(/[.*+?^${}()|[\]\\]/g,'\\$&'),'g');let m;while((m=re.exec(title))){const before=title.slice(0,m.index).replace(/\bthe\s*$/i,'').replace(/ +$/,'');if(!before)return true;if(/[,:;\-\u2013\u2014('"\u2018\u201C|]/.test(before.slice(-1)))return true;const last=before.split(' ').pop();if(/^[A-Z]/.test(last)&&!['at','in','to','by','of'].includes(last.toLowerCase()))continue;return true}return false}
const nkey=t=>t.toLowerCase().replace(/\W+/g,'').slice(0,60);
function allNews(id){const base=NEWS[id]||[],lv=(LIVE[id]&&LIVE[id].items)||[],seen=new Set(),out=[];for(const x of base.concat(lv).sort((p,q)=>q.d<p.d?-1:q.d>p.d?1:0)){const k=nkey(x.t);if(seen.has(k))continue;seen.add(k);out.push(x)}return out.slice(0,5)}
function newsStatus(id){const l=LIVE[id];if(!l||l==='loading')return'Checking for newer headlines now.';if(l.err)return'The live headline check did not respond just now, so these are the latest saved headlines.';const t=new Date(l.at).toLocaleTimeString('en-GB',{hour:'2-digit',minute:'2-digit'});return`Live check at ${t}: ${l.n} matching headline${l.n===1?'':'s'} from the last 14 days.`}
let gNext=0;const gdWait=()=>{const n=Date.now(),t=Math.max(n,gNext);gNext=t+5500;return new Promise(r=>setTimeout(r,t-n))};
function gdGet(url,tries,ok){return gdWait().then(()=>{if(ok&&!ok())throw'stale';const ctl=new AbortController(),to=setTimeout(()=>ctl.abort(),25000);return fetch(url,{signal:ctl.signal}).then(r=>{clearTimeout(to);if(!r.ok)throw 0;return r.json()},er=>{clearTimeout(to);throw er})}).catch(er=>{if(tries>0&&er!=='stale')return gdGet(url,tries-1,ok);throw er})}
function liveNews(id){if(LIVE[id]&&(LIVE[id]==='loading'||Date.now()-LIVE[id].at<(LIVE[id].err?60000:600000)))return;LIVE[id]='loading';const nm=coreN(D.prov[id].n);
gdGet('https://api.gdeltproject.org/api/v2/doc/doc?mode=artlist&format=json&maxrecords=75&timespan=14d&sort=datedesc&query='+encodeURIComponent('"'+nm+'" sourcelang:eng'),2,()=>bd.sel===id).then(j=>{const it=[];for(const x of (j.articles||[])){const t=String(x.title||'').replace(/\s+/g,' ').trim();if(!t||!nameIn(nm,t)||!/^https?:/.test(x.url))continue;const s=x.seendate||'';it.push({t,u:x.url,d:s.slice(0,4)+'-'+s.slice(4,6)+'-'+s.slice(6,8),src:x.domain})}LIVE[id]={items:it,n:it.length,at:Date.now()}}).catch(er=>{LIVE[id]=er==='stale'?undefined:{items:[],err:1,at:Date.now()}}).then(()=>{if(!LIVE[id]||bd.sel!==id||bd.mode!=='share')return;const el=$('#newsstatus');if(LIVE[id].items.some(x=>!(NEWS[id]||[]).some(y=>nkey(y.t)===nkey(x.t))))bdRender();else if(el)el.textContent=newsStatus(id)})}
function naoBlock(p,ms){const nm=p&&p.n,i=ms&&ms.find(x=>x.id==='intl'&&x.val!=null&&x.sector!=null);
const link=i?`<p class="naolink"><b>For ${nm}:</b> international fees are ${i.val.toFixed(1)}% of income, against ${i.sector.toFixed(1)}% across the sector. ${i.val>i.sector?'The NAO finding on international income applies more strongly here.':'The NAO finding on international income applies less strongly here.'}</p>`:'';
return`<div class="nao"><div class="kick">What the NAO says</div><h3>National Audit Office, 9 December 2026</h3><ul><li><b>45%</b> of tuition fee income now comes from international students, up from 28% in 2017/18. International enrolment peaked in 2022/23 and has begun to fall.</li><li><b>1 in 4</b> providers (73) are assessed by the Office for Students as at risk of market exit, against 11% in November 2024.</li><li><b>32%</b> of larger and medium-sized providers reported a deficit in 2024/25.</li><li><b>157</b> providers cannot cover debt payments from operating cashflow, up from 103 in 2020/21.</li></ul>${link}<p class="cap">Source: <a href="https://www.nao.org.uk/wp-content/uploads/2026/12/Planning-for-provider-failure-in-the-higher-education-market.pdf" target="_blank" rel="noopener">Planning for provider failure in the higher education market</a> (HC 773), England only.</p></div>`}
function cruxBlock(p,ms,r1,ddp){const nm=p.n,sgn=n=>(n>=0?'+':'')+n.toFixed(1)+'%',pc=n=>n.toFixed(1)+'%';
const sc=ms.filter(x=>['intl','tui','sur','neu'].includes(x.id)&&x.val!=null&&x.sector!=null).map(x=>({x,s:(x.hw?x.val-x.sector:x.sector-x.val)/x.band})).sort((a,b)=>b.s-a.s);
const ch=['neu','pgt'];let txt,big,lab,sub;
const shareLine='';
const T=(m,exp)=>{const v=m.val,s=m.sector;switch(m.id){
case'intl':return exp?`${nm} gets ${pc(v)} of its income from international student fees, against ${pc(s)} across the sector. A fall in overseas recruitment would hit it harder than most.`:`International fees are only ${pc(v)} of ${nm}'s income, against ${pc(s)} across the sector. It is less exposed to overseas shocks than most.`;
case'tui':return exp?`${pc(v)} of ${nm}'s income comes from tuition fees (sector ${pc(s)}), so there is little other income to fall back on if student numbers drop.`:`Only ${pc(v)} of ${nm}'s income comes from tuition fees (sector ${pc(s)}), so it is better diversified than most.`;
case'uk':return exp?`Only ${pc(v)} of ${nm}'s students have a UK address, against ${pc(s)} across the sector, so visa and overseas market changes matter more here.`:`${pc(v)} of ${nm}'s students have a UK address (sector ${pc(s)}), which shields it from overseas market swings.`;
case'neu':return exp?`Non-EU entrants at ${nm} changed by ${sgn(v)} last year while the sector changed by ${sgn(s)}. International recruitment is the pressure point.`:`Non-EU entrants at ${nm} changed by ${sgn(v)} last year, against ${sgn(s)} for the sector. International recruitment is holding up.`;
case'pgt':return exp?`Postgraduate taught entrants at ${nm} changed by ${sgn(v)} last year, against ${sgn(s)} for the sector. Master's demand is the pressure point.`:`Postgraduate taught entrants at ${nm} changed by ${sgn(v)} last year, against ${sgn(s)} for the sector. Master's demand is holding up.`;
default:return exp?`${nm} ${v<0?'ran a deficit of '+pc(-v):'made a surplus of '+pc(v)} of income, against ${pc(s)} for the sector. The financial cushion is thin.`:`${nm} made a surplus of ${pc(v)} of income, against ${pc(s)} for the sector. The financial cushion is stronger than most.`}};
const top=sc[0],bot=sc[sc.length-1];let m=null,exp=true;
if(top&&top.s>1){m=top.x}else if(bot&&bot.s<-1){m=bot.x;exp=false}
let kick='The crux';
if(m){txt=T(m,exp);const c=ch.includes(m.id);big=c?sgn(m.val):pc(m.val);lab=m.label;sub=`Sector: ${c?sgn(m.sector):pc(m.sector)} (${m.year})`;if(!exp)kick='The strength'}
else{const su=ms.find(x=>x.id==='sur'),it=ms.find(x=>x.id==='intl');if(su&&su.val!=null&&su.sector!=null){txt=`${nm} is close to the sector on finances and international fee dependence, so no single exposure stands out. Surplus margin is ${pc(su.val)} of income against ${pc(su.sector)} for the sector${it&&it.val!=null?`, and international fees are ${pc(it.val)} of income (sector ${pc(it.sector)})`:''}.`;big=pc(su.val);lab=su.label;sub=`Sector: ${pc(su.sector)} (${su.year})`}else{txt=`${nm} has too little finance data in HESA for a clear read on margin or fee dependence.`;big='n/a';lab='Finance data';sub=''}}
return`<section class="answer"><div class="kick">${kick}</div><h2 class="hl">${txt}</h2><div class="crux"><b>${big}</b><span>${esc(lab)}</span><em>${sub}</em></div>${m&&shareLine?`<p class="cap">${shareLine}</p>`:''}</section>`;}
function marginView(id){const p=D.prov[id],sec=D.sector,yrs=FY.filter(y=>p.f[y]&&p.f[y][0]>0);
if(!yrs.length)return`<div class="kick">Supporting point 4</div><h2>Margin and revenue</h2><div class="callout"><b>No finance data</b>HESA has no finance figures for this provider.</div>`;
const mg=yrs.map(y=>({y,v:pct(p.f[y][4],p.f[y][0])})),ly=yrs[yrs.length-1],f=p.f[ly],sf=sec.f[ly],y0=yrs.includes('2019/20')?'2019/20':yrs[0];
const secMg=pct(sf[4],sf[0]),pm=pct(f[4],f[0]),m0=mg.find(d=>d.y===y0).v,sm0=pct(sec.f[y0][4],sec.f[y0][0]);
const mix=o=>{const inc=o[0],intl=o[5]||0,tui=o[1]||0,res=o[2]||0,fb=o[3]||0,home=Math.max(tui-intl,0),oth=Math.max(inc-home-intl-res-fb,0);return[['Home and other tuition',home],['International fees',intl],['Research grants and contracts',res],['Funding body grants',fb],['Other income',oth]].map(x=>[x[0],pct(x[1],inc)])};
const mp=mix(f),ms2=mix(sf),cols=['#00264d','#f7941d','#4a7fb5','#9fb2c8','#d9dee5'];
const bar=r=>`<div class="stack" role="img" aria-label="Income mix">${r.map((x,i)=>x[1]>0?`<i style="width:${x[1].toFixed(1)}%;background:${cols[i]};color:${i===0||i===2?'#fff':'#0b1d33'}" title="${x[0]} ${x[1].toFixed(1)}%">${x[1]>=7?Math.round(x[1])+'%':''}</i>`:'').join('')}</div>`;
const leg=r=>`<div class="legend lg2">${r.map((x,i)=>`<span><i style="background:${cols[i]}"></i>${x[0]} <b>${f1(x[1])}</b></span>`).join('')}</div>`;
const gI=chg(f[0],p.f[y0][0]),gS=chg(sf[0],sec.f[y0][0]);
const rows=mp.map((x,i)=>({n:i+1,name:x[0],d:`Sector ${f1(ms2[i][1])}`,v:f1(x[1])}));
let h=`<div class="kick">Supporting point 4</div><h2>Margin and revenue</h2>`;
h+=`<p class="cap" style="margin-top:8px">Surplus or deficit for the year as a share of total income, ${yrs[0]} to ${ly}. Includes pension adjustments.</p>`+chart(mg,'Surplus margin')+facts([[`Surplus margin, ${ly}`,f1(pm)+(pm!=null&&secMg!=null?' (sector '+f1(secMg)+')':'')],[`Change since ${y0}`,(m0==null||pm==null?'Not available':(pm-m0>=0?'+':'')+(pm-m0).toFixed(1)+' points')+(sm0!=null&&secMg!=null?' (sector '+(secMg-sm0>=0?'+':'')+(secMg-sm0).toFixed(1)+' points)':'')],[`Total income, ${ly}`,'\u00a3'+Math.round(f[0]/1000).toLocaleString('en-GB')+'m'],[`Income growth since ${y0}`,sg0(gI)+' (sector '+sg0(gS)+')'],['Providers in deficit, sector',sf[6]!=null&&sf[7]?Math.round(sf[6]/sf[7]*100)+'% ('+sf[6]+' of '+sf[7]+')':'Not available']]);
h+=`<p class="cap" style="margin-top:16px">Where the income comes from, ${ly}.</p><div class="blab">${p.n}</div>${bar(mp)}${leg(mp)}<div class="blab">Sector average</div>${bar(ms2)}${leg(ms2)}`+`<p class="cap">Home and other tuition is tuition fees less international fees. Other income is what is left after the four named lines. Margin is a share of income, so a small provider can swing widely. Staff costs and expenditure are not in the data this site loads, so cost-to-income views are not shown. Sources: ${a(SF)}, ${a(S6)}.</p>`;
return h;}
const sg0=n=>n==null?'n/a':(n>=0?'+':'')+n.toFixed(1)+'%';
function shareView(){const id=bd.sel,p=D.prov[id],sec=D.sector,k=bd.kind,data=series(id,k),have=data.filter(d=>d.v!=null);
const ms=metrics(id);
const nw=allNews(id),flag=ms.filter(x=>status(x,x.val)==='Pressure signal'),tags=[...new Set(nw.map(n=>n.tag).filter(t=>t&&TOP[t]))];
const sr0=series(id,'enrol').filter(d=>d.v!=null),r0=sr0.find(d=>d.y==='2019/20'),r1=sr0[sr0.length-1],ddp=r0&&r1?r1.v-r0.v:null;
const ANS=cruxBlock(p,ms,r1,ddp);
let h=ANS+naoBlock(p,ms)+`<div class="kick">Supporting point 1</div><h2>What to discuss: suggested BD discussion topics</h2>`+((tags.length||flag.length)?`<ol class="l">${tags.map(t=>`<li><b>${TOP[t][0]}</b> (from the news below): ${TOP[t][1]}</li>`).join('')}${flag.map(x=>`<li><b>${x.label}</b> (HESA, ${x.year}): ${x.angle}</li>`).join('')}</ol>`:'<p>No topic suggestions: no matching headlines and no pressure signals against the sector.</p>')+`<p class="cap">Rule-based suggestions: each headline is tagged by keyword theme and mapped to a standard offer, then combined with any HESA pressure signals. They are starting points for a conversation, not conclusions about the university.</p>`;
h+=`<div class="kick">Supporting point 2</div><h2>Evidence: market share</h2>`+btns([['enrol','All students'],['nonuk','Non-UK students'],['income','Income']],k,'kind');
if(!have.length)h+=`<div class="callout"><b>No data for this measure</b>HESA has no figures for this provider on this measure.</div>`;else{
const last=have[have.length-1],first=have[0],ref=data.find(d=>d.y==='2019/20'),y1=k==='income'?FLY:SLY,y0='2019/20';
const sum=(o)=>o&&o[2]!=null&&o[3]!=null?o[2]+o[3]:null;
const gp=k==='income'?chg(p.f[y1]?.[0],p.f[y0]?.[0]):k==='nonuk'?chg(sum(p.s[y1]),sum(p.s[y0])):chg(p.s[y1]?.[0],p.s[y0]?.[0]);
const gs=k==='income'?chg(sec.f[y1][0],sec.f[y0][0]):k==='nonuk'?chg(sum(sec.s[y1]),sum(sec.s[y0])):chg(sec.s[y1][0],sec.s[y0][0]);
const dp=last&&ref&&ref.v!=null&&last.v!=null?last.v-ref.v:null;const sg=n=>n==null?'Not available':(n>=0?'+':'')+n.toFixed(1)+'%';
const T=k==='enrol'?'Share of all UK HE student enrolments':k==='nonuk'?'Share of all UK enrolments from students with a non-UK permanent address':'Share of total UK HE provider income';
h+=`<p class="cap" style="margin-top:16px">${T}</p>`+chart(data,T)+facts([[`Share, ${last.y}`,f2(last.v)+(last.y===y1?rk(rankIn(rkAll(k),'share',id)):'')],['Change in share since 2019/20',(dp==null?'Not available':(dp>=0?'+':'')+dp.toFixed(2)+' percentage points')+rk(rankIn(rkAll(k),'dp',id))],['Growth since 2019/20, this provider',sg(gp)+rk(rankIn(rkAll(k),'gp',id))],['Growth since 2019/20, whole sector',sg(gs)],[`Earliest share, ${first.y}`,f2(first.v)]])+
`<p>${dp==null?'There is no 2019/20 figure to compare with.':dp>.005?'The provider has gained share since 2019/20.':dp<-.005?'The provider has lost share since 2019/20.':"The provider's share is broadly unchanged since 2019/20."}</p>${gp!=null&&gs!=null&&dp!=null&&Math.abs(dp)>.005?`<p class="cap">Annotation, why the share ${dp>0?'rose':'fell'}: since 2019/20 the provider has changed by ${sg(gp)} and the whole sector by ${sg(gs)}, so the provider ${dp>0?'grew faster than the sector':'grew more slowly than the sector, or shrank'}.</p>`:''}<p class="cap">Rank is out of all providers in the HESA data with a figure for that measure and year, with 1 as the highest value. "Joint" means other providers have the same value to two decimal places or better. Providers with no figure are left out of the count, and small providers are included.</p><p class="cap">Source: ${a(k==='income'?SF:SS)}. Share is the provider's figure divided by the sector total in the same table and year.</p>`;}
const s24=p.s[SLY],f24=p.f[FLY];
const rkT=t=>{if(!t)return'';const m=String(t).match(/^(joint )?(\d+)\/(\d+)$/);return m?`Rank ${m[1]?'joint ':''}${m[2]} of ${m[3]} universities`:''};
const tile=(big,lab,t)=>`<div class="kpi"><b>${big}</b><span>${lab}</span>${t?`<em>${rkT(t)}</em>`:''}</div>`;
h+=`<h2>Latest figures</h2><div class="kpis">`+tile(num(s24?.[0]),`Students enrolled, ${SLY}`,rankIn(latAll(),'e',id))+tile(s24&&s24[2]!=null?num(s24[2]+s24[3]):'n/a',`Non-UK students, ${SLY}`,rankIn(latAll(),'n',id))+tile(f24?.[0]==null?'n/a':'\u00a3'+(f24[0]/1000).toFixed(1)+'m',`Total income, ${FLY}`,rankIn(latAll(),'i',id))+`</div><p class="cap">Enrolments: ${a(SS)}. Income: ${a(SF)}.</p>`;
const dbRows=ms.map((x,i)=>({x,i})).filter(o=>!['intl','tui'].includes(o.x.id));
const dumb=o=>{const x=o.x,i=o.i,has=x.val!=null&&x.sector!=null;if(!has)return`<div class="db"><div class="dbh"><b>${x.label}</b></div><p class="cap">${x.caution||'No HESA figure.'}</p></div>`;
const share=['uk'].includes(x.id);let lo,hi;if(share){lo=0;hi=100}else{const m=Math.max(Math.abs(x.val),Math.abs(x.sector),5);lo=-m*1.15;hi=m*1.15}
const pos=v=>Math.max(0,Math.min(100,(v-lo)/(hi-lo)*100)),P=pos(x.val),S=pos(x.sector),Z=pos(0),d=x.val-x.sector;
const rr=rankIn(metAll().map(z=>({id:z.id,v:z.m[i].val})),'v',id);
return`<div class="db"><div class="dbh"><b>${x.label}</b></div><div class="dbt">${share?'':`<u style="left:${Z}%"></u>`}<s style="left:${Math.min(P,S)}%;width:${Math.abs(P-S)}%"></s><i class="sec" style="left:${S}%"></i><i class="pro" style="left:${P}%"></i></div><div class="dbn"><span><i class="pro"></i>${p.n} <b>${f1(x.val)}</b></span><span><i class="sec"></i>Sector <b>${f1(x.sector)}</b></span></div><div class="dbn dbg"><span>${d>=0?'+':''}${d.toFixed(1)} points vs sector</span>${rr?`<span>${rkT(rr)}</span>`:''}</div></div>`};
h+=`<div class="kick">Supporting point 3</div><h2>Benchmark against the sector</h2><p class="cap" style="margin-top:0">Orange dot: ${p.n}. Navy dot: sector average. The bar between them is the gap. International fee share and tuition fee share are in the income mix chart below.</p>`+dbRows.map(dumb).join('')+`<p class="cap">Rank is out of all providers in the HESA data with a figure for that measure, with 1 as the highest value, so a high rank is not always good news. Where the figure is too noisy to use, or missing, there is no rank. Small providers are included. Sources: ${a(S6)}, ${a(SF)}, ${a(SS)}. Calculated from provider and sector totals for the year shown.</p>`;
const NM=window.NEWS_META||{};
h+=marginView(id);
h+=`<div class="kick">Supporting point 5</div><h2>Recent news behind the topics</h2>`+(nw.length?items(nw.map((n,i)=>({n:i+1,name:`<a href="${esc(n.u)}" target="_blank" rel="noopener">${esc(n.t)}</a>`,d:`${esc(n.src)}, ${fmtD(n.d)}`}))):`<p>No matching headlines found for this provider in the last few weeks.</p>`)+`<p class="cap" id="newsstatus">${newsStatus(id)}</p><p class="cap">Headlines come from two automated searches, not a person's choice: a saved Google News search for every provider, refreshed about every three hours${NM.updated?' (last run '+fmtD(NM.updated)+', '+NM.withNews+' of '+NM.checked+' providers had matching headlines)':''}, and a live search of the GDELT news index each time you open a provider. An item is kept only if the provider's name appears in the headline, so some stories are missed and a few are off-topic. Links open the publisher's article.</p>`;
const n0=Object.values(D.prov).filter(p=>p.s[SY[0]]&&p.s[SY[0]][0]>0).length,n1=Object.values(D.prov).filter(p=>p.s[SLY]&&p.s[SLY][0]>0).length;
h+=callout('Read these shares with care',`HESA rounds student numbers to the nearest 5. The student record changed in 2022/23 under the Data Futures programme, so earlier years are not strictly comparable. More providers report each year (${n0} in ${SY[0]}, ${n1} in ${SLY}), which pushes every share down slightly without any real loss. Income is only available from ${FY[0]}. A provider that merged or changed its UKPRN can show a break.`);
return h;}
function rankTxt(i,id,v){if(v==null)return'No rank (no figure).';const o=metAll().filter(z=>z.id!==id&&z.m[i].val!=null);const n=o.length+1,r=o.filter(z=>z.m[i].val>v).length+1;return`<b>Rank ${r} of ${n} universities</b> (1 = highest value).`}
function needTrue(rows){const fl=rows.filter(r=>r.st==='Pressure signal');if(!fl.length)return'';return`<h2>What would need to be true</h2><p class="cap">The move that takes each pressure signal back inside the sector range (the sector value plus or minus the threshold). A starting point for sizing the problem, not a forecast.</p>`+items(fl.map((r,i)=>{const tgt=r.x.hw?r.x.sector+r.x.band:r.x.sector-r.x.band,mv=tgt-r.v;return{n:i+1,name:r.x.label,d:`Needs to ${mv<0?'fall':'rise'} from ${f1(r.v)} to about ${f1(tgt)}, a move of ${Math.abs(mv).toFixed(1)} points.`}}))}
function sectorBackdrop(){const sec=D.sector,a=sec.s[SLY],b=sec.s[SLP],f=sec.f[FLY],fp=sec.f[FY[FY.length-2]];
const k=(big,t,sub)=>`<div class="kpi"><b>${big}</b><span>${t}</span>${sub?`<em>${sub}</em>`:''}</div>`;
const dl=(x,y)=>{const c=chg(x,y);return c==null?'':(c>=0?'+':'')+c.toFixed(1)+'% on '+(SLP)};
return`<div class="kick">Sector backdrop</div><h2>The sector the university is being compared with</h2><div class="kpis">`+k(num(a[0]),'students enrolled, UK, '+SLY,dl(a[0],b[0]))+k(f1(100-pct(a[1],a[0])),'of students have a non-UK permanent address',null)+k(f1(pct(f[4],f[0])),'sector surplus margin, '+FLY,'was '+f1(pct(fp[4],fp[0]))+' in '+FY[FY.length-2])+k(f[7]?Math.round(f[6]/f[7]*100)+'%':'n/a','of providers in deficit, '+FLY,f[6]+' of '+f[7])+`</div><p class="cap">All figures are summed from the HESA tables for every provider. Margin includes pension adjustments.</p>`}
function screenView(){const ms=metrics(bd.sel);
let h=sectorBackdrop()+naoBlock()+`<div class="kick">Prospect screener</div><h2>Prospect screener</h2><p>Figures are filled in from HESA for the selected provider and compared with the UK sector. Move a slider to test a what-if, or reset to the HESA value.</p>`;
ms.forEach(x=>{if(x.val==null){h+=`<div><b>${x.label}</b>: Not available<p class="cap">${x.caution||'HESA has no figure for this provider.'}</p></div>`;return}
const v=Math.round(x.val*10)/10;h+=`<div style="margin:18px 0"><div class="line"><b>${x.label}</b><span id="o-${x.id}">${v.toFixed(1)}%</span></div><input type="range" data-s="${x.id}" min="${Math.min(-50,Math.floor(x.val)-5)}" max="${Math.max(100,Math.ceil(x.val)+5)}" step="0.1" value="${v}" aria-label="${esc(x.label)}"><p class="cap">HESA value ${f1(x.val)}, sector ${f1(x.sector)} (${x.year}). Source: ${a(x.src)}.</p></div>`});
h+=`<div class="row"><button class="sm" id="reset">Reset to HESA values</button></div><h2>Result</h2><div id="res"></div>`;
h+=`<h2>Context from other public sources (added by hand, Dec 2026, does not update itself)</h2>`+facts([['UK providers reporting a surplus','60% in 2024/25, up from 58% (HESA)'],['English providers in deficit','35.8% in 2024-25, forecast 42.7% for 2025-26 (OfS)'],['UCAS applicants, 30 June deadline','+4.6% in 2026 (695,740 vs 665,070)']])+`<p class="cap"><a href="https://www.hesa.ac.uk/news/14-05-2026/he-provider-data-finance-release-2-202425" target="_blank" rel="noopener">HESA finance release</a>, <a href="https://www.officeforstudents.org.uk/news-blog-and-events/press-and-media/ofs-warns-against-persistent-over-optimism-as-analysis-finds-institutions-under-continued-financial-pressure/" target="_blank" rel="noopener">OfS report</a>, <a href="https://www.ucas.com/corporate/news-and-key-documents/news/record-number-of-uk-school-leavers-head-into-the-results-period-with-an-offer-of-a-university-or" target="_blank" rel="noopener">UCAS June deadline data</a>. Sector-wide figures, not provider-level.</p>`;
h+=callout('What is data and what is judgement','Provider and sector figures are calculated from the HESA tables linked above. The thresholds that decide "pressure signal" (5 points on shares, 3 points on changes) and the suggested offers are judgement calls by the author, not published benchmarks. Entrant changes use HESA numbers rounded to 5, so small providers are left out.');
return h;}
function screenRes(){const ms=metrics(bd.sel);const rows=ms.map(x=>{const v=bd.edits[x.id]??x.val;return{x,v,st:status(x,v)}});const fl=rows.filter(r=>r.st==='Pressure signal'),known=rows.filter(r=>r.v!=null).length;
$('#res').innerHTML=`<div class="score"><span class="big">${fl.length}</span><span>pressure signals out of ${known} with data</span></div>`+items(rows.map((r,i)=>({n:i+1,name:r.x.label,d:`${r.st}. Sector ${f1(r.x.sector)}. ${rankTxt(i,bd.sel,r.v)}`,v:f1(r.v)})))+`<h2>What to lead with</h2>`+(fl.length?`<ol class="l">${fl.map(r=>`<li><b>${r.x.label}</b>: ${r.x.angle}</li>`).join('')}</ol>`:'<p>No pressure signals against the sector on the figures available. This is a weaker opening for a turnaround pitch. Consider growth or positioning work instead.</p>')+needTrue(rows);}
function bdRender(){$('#app').innerHTML=bdView();if(bd.mode==='share')liveNews(bd.sel);if(bd.mode==='screen')screenRes();
document.querySelectorAll('[data-mode]').forEach(b=>b.onclick=()=>{bd.mode=b.dataset.mode;bdRender()});
document.querySelectorAll('[data-kind]').forEach(b=>b.onclick=()=>{bd.kind=b.dataset.kind;bdRender()});
document.querySelectorAll('[data-pick]').forEach(b=>b.onclick=()=>{bd.sel=b.dataset.pick;bd.edits={};bd.q='';bdRender();window.scrollTo(0,0)});
const q=$('#q');if(q)q.oninput=()=>{bd.q=q.value;bdRender();const n=$('#q');n.focus();n.setSelectionRange(n.value.length,n.value.length)};
document.querySelectorAll('[data-s]').forEach(r=>r.oninput=()=>{bd.edits[r.dataset.s]=+r.value;$('#o-'+r.dataset.s).textContent=(+r.value).toFixed(1)+'%';screenRes()});
const rs=$('#reset');if(rs)rs.onclick=()=>{bd.edits={};bdRender()};}
bdRender();
$('#foot').innerHTML=`Data: <a href="https://www.hesa.ac.uk" target="_blank" rel="noopener">HESA</a> open data, CC BY 4.0, calculated from the tables linked in each view. Student data to ${SLY}, finance data to ${FLY}${D.built?', refreshed '+fmtD(D.built):''}. Nothing you enter here is saved or sent.`;
})();
