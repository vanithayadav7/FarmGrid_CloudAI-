(function(){
const W0=360,W1=1200;
const esc=s=>String(s==null?'':s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const pct=m=>Math.max(0,Math.min(100,(m-W0)/(W1-W0)*100));
const hm=m=>String(Math.floor(m/60)).padStart(2,'0')+':'+String(m%60).padStart(2,'0');
const toM=t=>{const p=(t||'').split(':');return p.length==2?(+p[0])*60+(+p[1]):NaN};
const COL={Urgent:'#ff8177',High:'#ffbd68',Normal:'#6fcf97'};
function timeline(d,s,e){
  let h='<div style="margin:14px 0 4px;font-size:10px;color:#9db4a6">Booked</div><div style="position:relative;height:30px;background:#0a1f15;border:1px solid #244735;border-radius:9px;overflow:hidden">';
  d.blocks.forEach(b=>{h+='<div title="'+esc(b.farmer)+'" style="position:absolute;top:0;bottom:0;left:'+pct(b.start)+'%;width:'+(pct(b.end)-pct(b.start))+'%;background:'+(COL[b.priority]||COL.Normal)+';color:#102918;font-size:9px;font-weight:700;display:flex;align-items:center;justify-content:center;overflow:hidden;white-space:nowrap">'+esc(b.farmer.split(' ')[0])+'</div>'});
  h+='</div><div style="margin:10px 0 4px;font-size:10px;color:#9db4a6">Your request</div><div style="position:relative;height:30px;background:#0a1f15;border:1px solid #244735;border-radius:9px;overflow:hidden">';
  if(!isNaN(s)&&!isNaN(e)&&e>s){const bg=d.ok?'#c8ff62':'repeating-linear-gradient(45deg,#ff8177,#ff8177 6px,#c9564c 6px,#c9564c 12px)';
    h+='<div style="position:absolute;top:0;bottom:0;left:'+pct(s)+'%;width:'+(pct(e)-pct(s))+'%;background:'+bg+';color:#102918;font-size:10px;font-weight:800;display:flex;align-items:center;justify-content:center;white-space:nowrap">'+hm(s)+'–'+hm(e)+'</div>';}
  h+='</div><div style="position:relative;height:16px;margin-top:4px;font-size:9px;color:#789382">';
  for(let t=360;t<=1200;t+=120)h+='<span style="position:absolute;left:'+pct(t)+'%;transform:translateX(-50%)">'+hm(t)+'</span>';
  return h+'</div>';
}
function render(d,cfg,s,e){
  const bad=!d.ok;
  let h='<div class="flash '+(bad?'error':'')+'" style="margin:0 0 6px;font-weight:700">'+(bad?'⛔ Conflict detected':'✅ Slot is free. No conflicts')+(d.equipment?' · '+esc(d.equipment.icon+' '+d.equipment.name):'')+'</div>';
  if(d.hard.length)h+='<ul style="margin:8px 0;padding-left:18px;font-size:12px;line-height:1.7;color:#ffbcb4">'+d.hard.map(x=>'<li>'+esc(x)+'</li>').join('')+'</ul>';
  if(d.warnings.length)h+='<ul style="margin:8px 0;padding-left:18px;font-size:12px;line-height:1.7;color:#ffd18a">'+d.warnings.map(x=>'<li>⚠ '+esc(x)+'</li>').join('')+'</ul>';
  h+=timeline(d,s,e);
  if(d.suggestions.length){h+='<div style="font-size:11px;font-weight:700;margin:12px 0 7px">Free slots with the same length</div><div class="actions" style="margin:0">'+d.suggestions.map(x=>'<button type="button" class="btn light" data-s="'+x.start+'" data-e="'+x.end+'">'+x.start+'–'+x.end+'</button>').join('')+'</div>';}
  if(d.alternatives.length){h+='<div style="font-size:11px;font-weight:700;margin:14px 0 7px">Same machine free elsewhere</div>'+d.alternatives.map(a=>'<div class="tip" style="margin-bottom:8px;display:flex;justify-content:space-between;gap:10px;align-items:center"><span style="flex:1;min-width:0">'+esc(a.icon)+' <b>'+esc(a.name)+'</b> · ₹'+esc(a.price)+'/day<br>'+esc(a.provider)+(a.location?' · '+esc(a.location):'')+'</span><span class="actions" style="margin:0">'+(cfg.bookLink?'<button type="button" class="btn" data-eq="'+a.id+'">Use this</button>':'')+(a.phone?'<a class="btn light" href="tel:'+esc(a.phone)+'">📞</a>':'')+'</span></div>').join('');}
  if(!bad&&cfg.bookLink&&!cfg.compact){h+='<div class="actions"><a class="btn lime" href="/book?equipment_id='+d.equipment.id+'&date='+encodeURIComponent(el(cfg.date).value)+'&start='+encodeURIComponent(el(cfg.start).value)+'&end='+encodeURIComponent(el(cfg.end).value)+'">Book this slot →</a></div>';}
  return h;
}
const el=id=>document.getElementById(id);
window.FGConflict={attach(cfg){
  const out=el(cfg.out);let timer=null,seq=0;
  const run=()=>{
    const my=++seq,s=toM(el(cfg.start).value),e=toM(el(cfg.end).value);
    const q=new URLSearchParams({equipment_id:el(cfg.equipment).value,date:el(cfg.date).value,start:el(cfg.start).value,end:el(cfg.end).value,farmer_id:el(cfg.farmer)?el(cfg.farmer).value:''});
    fetch('/api/conflict-check?'+q).then(r=>r.json()).then(d=>{
      if(my!==seq)return;out.innerHTML=render(d,cfg,s,e);
      if(cfg.stamp&&el(cfg.stamp))el(cfg.stamp).textContent='updated '+new Date().toLocaleTimeString([], {hour:'2-digit',minute:'2-digit',second:'2-digit'});
      out.querySelectorAll('button[data-s]').forEach(b=>b.onclick=()=>{el(cfg.start).value=b.dataset.s;el(cfg.end).value=b.dataset.e;run()});
      out.querySelectorAll('button[data-eq]').forEach(b=>b.onclick=()=>{el(cfg.equipment).value=b.dataset.eq;run()});
    }).catch(()=>{out.innerHTML='<div class="flash error">Could not run the check. Please retry.</div>'});
  };
  const sched=()=>{clearTimeout(timer);timer=setTimeout(run,250)};
  [cfg.equipment,cfg.farmer,cfg.date,cfg.start,cfg.end].forEach(id=>{const n=id&&el(id);if(n){n.addEventListener('change',sched);n.addEventListener('input',sched)}});
  run();
}};
})();
