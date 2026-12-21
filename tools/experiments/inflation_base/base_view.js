const panels=[scene(),scene(),scene()]
const ui={wire:false,sharp:false}
const current=()=>study[$('case').value]
const mm=x=>x.toFixed(2)+' mm'
const integer=n=>n.toLocaleString('en-US')
const sheet=()=>$('surface').value==='b'?'b':'c'
function label(id){
 const [mode,level]=id.split('-')
 if(mode==='pinned')return 'Fixed rim · '+level+'×'
 if(mode==='smooth')return 'Free rim · '+level+'×'
 if(mode==='anchors')return 'Rim + '+level+' anchors'
 if(mode==='plate')return 'Sparse fit · '+level+' controls'
 return mode==='outer'?'Outer target':'Previous base'
}
function listMethods(){
 const ids=Object.keys(current().variants).filter(k=>k!=='span')
 $('method').replaceChildren()
 for(const id of ids){
  const margin=id.match(/-fair(\d+)/)
  const extra=margin?' · smoother pick within '+margin[1]+'%':''
  const volume=id.endsWith('-volume')?' · match volume':''
  $('method').add(new Option(label(id)+extra+volume,id))
 }
 $('method').value='pinned-1'
}
function outline(data){
 const ids=decode(data.edges,Uint32Array)
 const verts=decode(data.v)
 const g=new T.BufferGeometry()
 g.setAttribute('position',new T.BufferAttribute(verts,3))
 g.setIndex(new T.BufferAttribute(ids,1))
 g.applyQuaternion(basis)
 return new T.LineSegments(g,new T.LineBasicMaterial({color:0xff8226}))
}
function showPanel(i,row){
 const closed=$('surface').value==='shell'
 const panel=row[sheet()]
 const v=closed?new Float32Array([...decode(row.b.v),...decode(row.c.v)]):decode(panel.v)
 const model=mesh(v,closed?current().shell:current().f)
 model.add(outline(panel))
 model.material.polygonOffset=true
 model.material.polygonOffsetFactor=1
 model.material.polygonOffsetUnits=1
 replace(i,model)
}
function paint(){
 for(const [i,model] of models.entries()){
  model.children[0].visible=ui.wire
  if(i)model.children[1].visible=ui.sharp
  model.material.color.set(i?0x237e7c:0xc65d48)
 }
}
function display(prefix,row){
 $(prefix+'Edges').textContent=integer(row[sheet()].count)+' sharp edges'
 const volume=(row.volume_pct>0?'+':'')+row.volume_pct.toFixed(1)+'%'
 $(prefix+'Score').textContent='Shell p95 '+mm(row.p95)+' · Volume '+volume
}
function report(old,trial){
 const id=$('method').value
 $('trial').textContent=label(id)+(id.endsWith('-volume')?' · volume matched':'')
 $('before').textContent=old.preset
 $('after').textContent=trial.preset
 $('measure').textContent=sheet()==='b'?'Base B':'Outer sheet'
 $('info').textContent='Shared edges above 45°'
 display('old',old)
 display('new',trial)
 const shift='Base shift p95 '+mm(trial.shift95)+' · Rim shift p95 '+mm(trial.rim95)
 $('note').textContent=shift+' · '+trial.crossings+' shell intersections · '+trial.below_floor+' targets below minimum'
}
function compare(){
 const trials=current().variants
 const trial=trials[$('method').value]
 showPanel(1,trials.span)
 showPanel(2,trial)
 report(trials.span,trial)
 framing()
 paint()
 draw()
}
function choose(){
 const row=current()
 alignView(row)
 replace(0,mesh(decode(row.original.v),row.original.f))
 $('source').textContent=integer(row.faces)+' faces'
 compare()
 reset()
}
for(const [key,r] of Object.entries(study))$('case').add(new Option(r.name,key))
$('case').value='g2-FMA34682'
$('case').onchange=choose
$('method').onchange=compare
$('surface').onchange=compare
listMethods()
connectCamera()
choose()
