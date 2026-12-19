const $ = id => document.getElementById(id);
function make(tag, text, cls=''){
  const el=document.createElement(tag);
  el.textContent=text;
  el.className=cls;
  return el;
}
let data, live=false, generation=0, timer, selected=null, source='Demo';
const labels={Files:'Monitored files',Processes:'Processes',TCP:'TCP endpoints',Startup:'Startup entries'};
const advice={
  Files:'Compare the SHA-256 with a trusted copy and check the change owner.',
  Processes:'Check the publisher and process origin. PIDs can be reused.',
  TCP:'Match the PID to the process inventory. Check whether the destination is expected.',
  Startup:'Confirm the change against an approved installation. Only the value fingerprint is retained.'
};
function evidence(e){
  const panel=$('evidence');panel.replaceChildren();
  if(!e){panel.textContent='Choose a change to inspect the evidence.';return;}
  panel.append(make('h3',e.item),make('small',e.time+' · '+e.group+' · '+e.action),
    make('p',advice[e.group]));
  for(const [label,value] of [['Before',e.previous],['After',e.value]])
    panel.append(make('small',label),make('code',value??'Absent'));
}
function timeline(){
  const box=$('events');box.replaceChildren();
  const list=data.events.filter(e=>(!$('level').value||e.severity===$('level').value)&&
    (!$('category').value||e.group===$('category').value));
  if(!list.length)box.append(make('p','No changes match. The first live scan sets a baseline.'));
  const current=list.find(e=>e.id===selected)||list[0];
  evidence(current);
  for(const e of list){
    const b=make('button','','event'+(current===e?' active':''));
    b.append(make('small',e.time.slice(11,19)+' UTC'),make('b',e.severity,e.severity),
      make('span',e.group+' · '+e.action+' · '+e.item));
    b.onclick=()=>{selected=e.id;timeline();};
    box.append(b);
  }
}
function inventory(){
  const group=$('group').value, q=$('query').value.toLowerCase();
  const records=data.inventory[group];
  const items=Object.entries(records||{}).filter(row=>row.join(' ').toLowerCase().includes(q));
  const table=make('table',''), header=table.insertRow();
  const columns={Processes:['PID','Image'],TCP:['PID | Local → Remote','State'],
    Files:['Name','SHA-256'],Startup:['Entry','Value SHA-256']};
  for(const label of columns[group])header.append(make('th',label));
  for(const pair of items){
    const row=table.insertRow();
    for(const value of pair)row.append(make('td',value));
  }
  $('rows').replaceChildren(items.length?table:make('p',records?'No matching entries.':'Source unavailable.'));
}
function render(){
  $('cards').replaceChildren();
  for(const [group,label] of Object.entries(labels)){
    const rows=data.inventory[group],card=make('button',label,'card');
    card.append(make('b',rows?Object.keys(rows).length:'—'));
    card.onclick=()=>{$('group').value=group;$('query').value='';inventory();};
    $('cards').append(card);
  }
  $('warnings').textContent=data.warnings.join(' ');
  $('status').textContent=source+' / '+data.observed+' · '+data.events.length+' changes · '+
    data.events.filter(e=>e.severity==='High').length+' high priority'+(data.folder?' · Folder: '+data.folder:'');
  timeline();inventory();
}
function stop(){
  ++generation;clearTimeout(timer);live=false;$('live').textContent='Start live';
}
async function start(local){
  stop();live=local;
  const id=generation;
  $('live').textContent=live?'Pause':'Start live';
  $('mode').textContent=live?'Scanning locally':'Training case';
  $('category').value=$('level').value=$('query').value='';$('group').value='Files';selected=null;
  async function scan(){
    try{
      const res=await fetch(local?'/scan':'/demo',local?{method:'POST',headers:{'X-EndpointWatch':'local'}}:{});
      if(!res.ok)throw Error();
      const result=await res.json();
      if(id!==generation)return;
      data=result;source=local?'Live snapshot':'Synthetic demo';
      $('mode').textContent=local?'● Live · local only':'Training case';
      render();
      if(local)timer=setTimeout(scan,5000);
    }catch(error){
      if(id===generation){stop();$('mode').textContent='Disconnected';$('warnings').textContent='Scan failed. Previous results retained. Check the local server.';}
    }
  }
  await scan();
}
$('demo').onclick=()=>start(false);
$('live').onclick=()=>{
  if(live){stop();$('mode').textContent='Paused';return;}
  start(true);
};
$('category').onchange=$('level').onchange=()=>{selected=null;if(data)timeline();};
$('query').oninput=()=>{if(data)inventory();};
$('group').onchange=()=>{$('query').value='';if(data)inventory();};
$('export').onclick=()=>{
  if(!data)return;
  const a=make('a','');
  a.href=URL.createObjectURL(new Blob([JSON.stringify({source,...data},null,2)],{type:'application/json'}));
  a.download='EndpointWatch-'+(source==='Synthetic demo'?'demo':'private')+'.json';
  a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000);
};
$('print').onclick=()=>window.print();
start(false);

