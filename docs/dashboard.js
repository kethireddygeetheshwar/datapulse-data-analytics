const el = id => document.getElementById(id);
const fmt = n => n.toLocaleString('en-US',{maximumFractionDigits:0});
const pct = n => n == null ? 'N/A' : n.toFixed(2)+'%';
const month = m => new Date(m+'-01T00:00:00').toLocaleDateString('en-US',{month:'short',year:'numeric'});
const fields = ['orders','sales','priced','timed','late','canceled','good','ngood','bad','nbad'];
let data, series, metric='sales';
function total(list){
  const t = Object.fromEntries(fields.map(k=>[k,list.reduce((s,r)=>s+r[k],0)]));
  t.rate=t.timed?100*t.late/t.timed:null;
  if(!t.priced)t.sales=null;
  return t;
}
function draw(){
  const values=series.map(r=>r[metric]);
  const max=Math.max(...values,1)*1.07;
  const label=n=>metric==='rate'?n.toFixed(1)+'%':(metric==='sales'?'R$ ':'')+Intl.NumberFormat('en',{notation:'compact',maximumFractionDigits:1}).format(n);
  let svg='',line='',dots='';
  for(let i=0;i<=4;i++){
    const y=195-i*42;
    svg+='<path d="M78 '+y+'H610" stroke="#e2eaee"/><text x="69" y="'+(y+4)+'" text-anchor="end">'+label(max*i/4)+'</text>';
  }
  let move=true;
  values.forEach((v,i)=>{
    const x=values.length===1?340:78+532*i/(values.length-1);
    const title=month(series[i].month);
    if(i%Math.ceil(values.length/5)===0)svg+='<text x="'+x+'" y="221" text-anchor="middle">'+title+'</text>';
    if(v==null){move=true;return}
    const y=195-168*v/max;
    line+=(move?'M':'L')+x+' '+y;move=false;
    dots+='<circle cx="'+x+'" cy="'+y+'" r="4" fill="#00857e" stroke="white" stroke-width="1.5"><title>'+title+' · '+(metric==='rate'?pct(v):metric==='sales'?'R$ '+v.toFixed(2):fmt(v))+'</title></circle>';
  });
  el('plot').innerHTML='<g fill="#536c7c" font-size="12">'+svg+'</g><path d="'+line+'" stroke="#00857e" stroke-width="3.5" fill="none"/>'+dots;
  const peak=values.indexOf(Math.max(...values.filter(v=>v!=null)));
  el('sums').textContent=peak<0?'No data for this measure.':'Highest '+({sales:'delivered sales',orders:'order count',rate:'late rate'})[metric]+' · '+month(series[peak].month)+' · '+label(values[peak]);
  document.querySelectorAll('[data-key]').forEach(b=>{b.classList.toggle('on',b.dataset.key===metric);b.setAttribute('aria-pressed',b.dataset.key===metric)});
}
function update(){
  const list=data.filter(r=>(!el('region').value||r.region===el('region').value)&&r.month.startsWith(el('year').value));
  el('results').hidden=!list.length;el('message').hidden=!!list.length;el('csv').disabled=!list.length;
  if(!list.length){el('message').textContent='No orders for this selection. Try a different year.';return}
  const t=total(list);
  series=[...new Set(list.map(r=>r.month))].sort().map(m=>({month:m,...total(list.filter(r=>r.month===m))}));
  el('cards').innerHTML=[['Orders',fmt(t.orders),'All order types'],['Delivered sales',t.sales==null?'N/A':'R$ '+fmt(t.sales),fmt(t.priced)+' priced deliveries'],['Late deliveries',pct(t.rate),fmt(t.late)+' of '+fmt(t.timed)+' with dates'],['Canceled orders',fmt(t.canceled),pct(100*t.canceled/t.orders)+' of all orders']].map(([name,v,n])=>'<article><p>'+name+'</p><strong>'+v+'</strong><small>'+n+'</small></article>').join('');
  const on=t.good/t.ngood, late=t.bad/t.nbad;
  el('ratings').innerHTML=[['On time',on,t.ngood,'#00857e'],['Late',late,t.nbad,'#df784a']].map(([name,v,n,c])=>'<div class="rating"><span>'+name+' · '+fmt(n)+' rated</span><b>'+(n?v.toFixed(2):'N/A')+'</b></div><div class="meter"><i style="background:'+c+';width:'+(n?v*20:0)+'%"></i></div>').join('')+'<div class="note">'+(t.ngood&&t.nbad?'Customers gave '+(on>=late?'on-time':'late')+' deliveries '+Math.abs(on-late).toFixed(2)+' more points on average.':'Both groups need ratings for a comparison.')+'</div>';
  el('rows').innerHTML=series.slice().reverse().map(r=>'<tr>'+[month(r.month),fmt(r.orders),r.sales==null?'N/A':r.sales.toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2}),fmt(r.canceled),fmt(r.timed),fmt(r.late),pct(r.rate)].map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('');
  draw();
}
el('csv').onclick=()=>{
  const rows=series.map(r=>[r.month,r.orders,r.sales?.toFixed(2),r.canceled,r.timed,r.late,r.rate?.toFixed(2)].join(','));
  const a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([['month,orders,sales_brl,canceled,timed,late,late_percent',...rows].join('\r\n')],{type:'text/csv'}));
  a.download='DataPulse-'+(el('region').value||'Brazil')+'-'+(el('year').value||'all')+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1500);
};
fetch('orders.json').then(r=>r.json()).then(rows=>{
  data=rows;
  for(const r of [...new Set(data.map(x=>x.region))].sort())el('region').add(new Option(r.toUpperCase(),r));
  el('region').onchange=el('year').onchange=update;
  document.querySelectorAll('[data-key]').forEach(b=>b.onclick=()=>{metric=b.dataset.key;draw()});
  update();
}).catch(()=>el('message').textContent='Could not load orders. Please refresh the page.');
