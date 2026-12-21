const panels=[scene(),scene()]
const choices={span:'First to last',occupied:'Occupied intervals',longest:'Longest interval',single:'Single interval only',original:'Original control'}
const labels={primary:'Primary comparison',measured:'Other checkpoints',review:'Flagged placements',additional:'Additional pieces'}
const ui={match:false,error:false,wire:false}
const current=()=>study.cases[$('case').value]
const selected=()=>current().options[$('rule').value]
const mm=x=>Number(x).toFixed(2)+' mm'
function prepareReference(){
 const r=current(),source=study.meshes[r.source]
 alignView(r)
 replace(0,mesh(decode(source.v),source.f))
 $('source').textContent=r.source+' · '+(models[0].geometry.index.count/3).toLocaleString('en-US')+' faces'
}
function prepareVcp(){
 const r=current(),settings=selected(),coords=new Float32Array(6*r.count)
 coords.set(decode(r.b))
 coords.set(decode(settings.top),3*r.count)
 replace(1,mesh(coords,r.faces,settings.error))
 $('preset').textContent=settings.preset
 $('params').textContent='Reference depth '+mm(settings.depth)+' · '+settings.detail
 for(const k of ['p95','toward','away'])$(k).textContent=mm(settings[k])
 $('observed').textContent=settings.observed+' / '+r.count
}
function status(r){
 const message=[]
 if(r.group==='additional')message.push('Separate component · provisional footprint')
 if(r.group==='review')message.push('Earlier fit flagged for review')
 if(!r.options.span)message.push('No reduction passed the geometry checks. Original control only.')
 $('review').textContent=message.join(' · ')
 $('review').hidden=!message.length
}
function choose(){
 const r=current(),rule=$('rule').value
 $('rule').replaceChildren()
 for(const [id,name] of Object.entries(choices))if(r.options[id])$('rule').add(new Option(name,id))
 if(r.options[rule])$('rule').value=rule
 $('rule').disabled=$('rule').options.length<2
 status(r)
 prepareReference()
 prepareVcp()
 framing()
 reset()
}
function paint(){
 for(const [i,m] of models.entries()){
  m.children[0].visible=ui.wire
  m.material.vertexColors=ui.error&&i===1
  m.material.color.set(i===0||ui.match?0xc65d48:0x237e7c)
  if(m.material.vertexColors)m.material.color.set(0xffffff)
  m.material.needsUpdate=true
 }
 $('legend').hidden=!ui.error
 $('match').disabled=ui.error
}
for(const [group,name] of Object.entries(labels)){
 const set=document.createElement('optgroup')
 set.label=name
 const rows=Object.entries(study.cases).filter(([,r])=>r.group===group)
 rows.sort((a,b)=>a[1].name.localeCompare(b[1].name))
 for(const [key,row] of rows)set.append(new Option(row.name,key))
 $('case').append(set)
}
$('case').value='g2-FMA34682'
$('case').onchange=choose
$('rule').onchange=()=>{prepareVcp();paint();draw()}
connectCamera()
choose()
