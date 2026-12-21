import {$,value,num,stages,catalogue,handleForm,regionalForm,regionName} from './panels.js'
import {faceVertex,showRegion,startSpot,neutralView} from './scene.js'
import {viewAxis} from './scene.js'
import {show,unpack,region,hit,mark,dragMode,scale,piece,tentative,inspectRim} from './scene.js'

let menu,current,job,mode,handle=0,unlock=false,edits=[],start,delay,accepted,live
let regions=[],active=0,fill,paint
const history=[],future=[]
const vec=id=>[0,1,2].map(i=>num(id+i))
const opText={source:'Reading anatomy',place:'Preparing the MCS graph',pose:'Placing controls',outline:'Clipping the footprint',
 base:'Fitting the base to the mesh',edit:'Updating elevation',score:'Checking reduction and ranking presets',
 profile:'Measuring the profile',customize:'Building neutral shape',tune:'Updating proportions',
 restore:'Replaying the recipe',paint:'Updating guide faces',paintStart:'Preparing guide faces'}
const on=(id,fn)=>$(id).onclick=fn
function busy(active,text){
 $('message').textContent=text
 $('busy').hidden=!active
 for(const el of document.querySelectorAll('header,nav,aside'))el.inert=active
}
function error(message){
 $('error').hidden=!message
 $('error').textContent=message
 if(message)$('error').scrollIntoView({block:'nearest'})
}
function download(data,name,type){
 const a=document.createElement('a')
 a.href=URL.createObjectURL(new Blob([data],{type}))
 a.download=name
 a.click()
 setTimeout(()=>URL.revokeObjectURL(a.href),30000)
}
function obj(data,name){
 const v=unpack(data.v),f=unpack(data.f,Uint32Array)
 const lines=['# AnthroForge study in mm']
 for(let i=0;i<v.length;i+=3)lines.push('v '+v[i]+' '+v[i+1]+' '+v[i+2])
 for(let i=0;i<f.length;i+=3)lines.push('f '+(f[i]+1)+' '+(f[i+1]+1)+' '+(f[i+2]+1))
 download(lines.join('\n'),name+'.obj','text/plain')
}
async function send(op,params,blob,signal){
 const command=JSON.stringify({op,params,token:current?.token})
 const headers={'Content-Type':blob?'application/octet-stream':'application/json'}
 if(blob)headers['X-Study']=btoa(String.fromCharCode(...new TextEncoder().encode(command)))
 const response=await fetch('/step',{method:'POST',headers,body:blob||command,signal})
 const data=await response.json()
 if(!response.ok)throw Error(data.error||'Could not complete this step.')
 return data
}
async function run(op,params={},file){
 if(job)return
 stopLive()
 const task=job=new AbortController()
 busy(true,op==='audit'?'Resolving clearance and auditing G'+current.layer:opText[op])
 error('')
 try{
  const result=await send(op,params,file,task.signal)
  if(job===task)accept(result,op)
 }catch(e){
  if(!task.signal.aborted)failure(op,e.message)
 }finally{
  if(job===task)cancel()
 }
}
function failure(op,message){
 if(op==='source'&&$('library'))$('library').value=current.info.id
 const marked=op==='base'&&/projection|projected|chart/i.test(message)&&paint?.diagnose()
 const routes={outline:'Adjust placement or choose a different checkpoint.',
  base:'Review the footprint and placement.',score:'Revise the base or try full resolution.',
  audit:'Review placement, the fill and the inflation settings.'}
 error([message,marked,routes[op]].filter(Boolean).join('\n'))
}
function cancel(){
 job?.abort()
 if($('repairRim'))$('repairRim').checked=current.elevation.repairRim
 job=null
 busy(false,'')
}
function rememberFootprint(next,op){
 if(op==='outline'&&next.outline.axis){
  next.lesson=current.lesson
  next.seedHandles=current.seedHandles
  delete current.lesson
  delete current.seedHandles
 }
 if(op==='paint'){
  next.tool=current.tool==='close'?null:current.tool
  next.radius=current.radius
  next.soften=current.soften
  next.reuse=current.reuse
  next.seedHandles=current.seedHandles
 }
}
function rememberPanel(next,op){
 rememberFootprint(next,op)
 if(op==='place')next.projection=current.projection
 if(op==='pose'&&$('directional')?.checked)next.projection={axis:vec('axis'),reach:num('reach')}
 if(op==='edit')next.inspection=current.inspection
 if(op==='tune')next.active=active
}
function accept(next,op){
 const reset=op==='source'||op==='restore'
 rememberPanel(next,op)
 if(reset){
  history.length=0
  unlock=false
  handle=0
 }else history.push(current)
 if(next.recipe)accepted=next.recipe
 if(history.length>22)history.shift()
 future.length=0
 display(next,reset||next.stage!==current?.stage||(op==='pose'&&!next.fill))
}
function rebuild(data,focus){
 const keep=current?.stage===data.stage&&!focus
 const y=keep?$('scroll').scrollTop:0
 const open=keep?[...$('form').querySelectorAll('details')].map(d=>d.open):[]
 current=data
 show(data,focus)
 panel()
 $('hint').textContent='Drag to rotate · Scroll to zoom · Right drag to pan'
 bind[data.stage]()
 $('form').querySelectorAll('details').forEach((d,i)=>d.open=open[i]??(data.stage===2&&i===0&&!!data.fill))
 $('scroll').scrollTop=y
 $('last').hidden=!accepted||data.stage===7
}
function display(data,focus){
 stopLive()
 paint?.reset()
 mode=null
 dragMode(false)
 rebuild(data,focus)
 error('')
 stepper()
 $('undo').disabled=!history.length
 $('redo').disabled=!future.length
 $('back').disabled=!history.some(h=>h.stage<data.stage)
 $('next').disabled=data.stage===3&&data.editable&&!data.rim.length
}
function panel(){
 const [name,title,intro,next,form]=stages[current.stage-1]
 $('step').textContent='Step '+current.stage+' of '+stages.length+' · '+name
 $('title').textContent=title
 $('intro').textContent=current.stage===3&&current.editable?'Edit the blue patch directly on the guide. Undo reverses one stroke.':intro
 $('next').textContent=next+'  →'
 $('checkpoint').textContent=current.stage===1?'Anatomical mesh':'G'+current.layer+' · '+menu.layers[current.layer]
 $('name').textContent=current.info.name+(current.part!=null?' · Piece '+(current.part+1):'')
 $('form').onchange=null
 $('form').innerHTML=form(current,menu)
}
function stepper(){
 const buttons=stages.map(([title],i)=>{
  const done=history.some(h=>h.stage===i+1)
  const here=i+1===current.stage
  const state=here?'aria-current="step"':done?'':'disabled'
  return `<button ${state} data-stage="${i+1}"><span>${here||!done?i+1:'✓'}</span>${title}</button>`
 })
 $('steps').innerHTML=buttons.join('<i></i>')
 $('steps').querySelector('[aria-current]').scrollIntoView({inline:'center',block:'nearest'})
}
function undo(){
 if(!history.length)return
 future.push(current)
 revisit(history.pop())
}
function redo(){
 if(!future.length)return
 history.push(current)
 revisit(future.pop())
}
function revisit(data){
 display(data,!(data.stage===3&&current.stage===3))
}
function back(step){
 if(step>=current.stage||!history.some(h=>h.stage===step))return
 do{
  future.push(current)
  current=history.pop()
 }while(current.stage!==step)
 display(current,true)
}
function fileInput(id,op,params){
 $(id).onchange=()=>{
  const input=$(id),file=input.files[0]
  if(file)run(op,params(file),file)
  input.value=''
 }
}
function source(){
 if(current.choice)restoreChoice(current.choice)
 piece(num('part'))
 $('part').onchange=()=>piece(num('part'))
 const original=$('library').innerHTML
 $('find').oninput=()=>{$('library').innerHTML=value('find')?catalogue(menu,'',value('find')):original}
 $('find').onkeydown=e=>{if(e.key==='Enter'&&value('find'))loadMatch()}
 $('library').onchange=()=>{if(value('library'))run('source',{id:value('library')})}
 fileInput('file','source',f=>({name:f.name,units:value('units'),yUp:$('yup').checked}))
 on('next',()=>{
  if(value('find')&&value('library')!==current.info.id)return loadMatch()
  current.choice={part:num('part'),repair:$('repair').checked,layer:num('layer'),mode:value('mode')}
  run('place',current.choice)
 })
}
function restoreChoice(p){
 for(const name of ['part','layer','mode'])$(name).value=p[name]
 $('repair').checked=p.repair
}
function loadMatch(){
 const id=value('library')||$('library').options[1]?.value
 if(id)return run('source',{id})
 error('No match. Try another atlas name or import a mesh.')
}
function pose(){
 const same=current.layer===num('layer')
 const changed=JSON.stringify(current.fill)!==JSON.stringify(fill?.fillDraft())
 const nodes=same&&!changed?current.pose.nodes||{}:{}
 return {...current.pose,fill:same?fill?.fillDraft():undefined,mode:value('mode'),layer:num('layer'),
  angles:vec('angle'),offset:vec('move'),scale:num('scale'),nodes}
}
function pick(id){
 if(mode==='addSpot')$('addSpot').textContent='Pick spot on VCP'
 if(mode==='moveSpot')$('moveSpot').textContent='Move spot'
 if(mode)$(mode)?.classList.remove('active')
 mode=mode===id?null:id
 $(mode)?.classList.add('active')
 const target={pickHandle:'base',addSpot:'VCP',moveSpot:'VCP'}
 $('hint').textContent=mode?'Tap a point on the '+(target[id]||'guide'):'Drag to rotate · Scroll to zoom'
 if(mode==='protect')$('hint').textContent='Tap an empty gap to protect this sight line'
}
function placementChanged(before){
 $('form').onchange=()=>{
  const dirty=JSON.stringify(pose())!==before
  const next=$('directional')?.checked?'Project footprint':'Find footprint'
  $('next').textContent=dirty?'Update placement  →':next+'  →'
  if($('saved'))$('saved').disabled=dirty
  if($('project'))$('project').disabled=dirty
 }
}
function centerOnGuide(){
 pick('pinMesh')
 if(mode)$('whole').click()
}
function project(){
 current.projection={axis:vec('axis'),reach:num('reach')}
 return run('outline',current.projection)
}
function fillTools(){
 if(!fill)return
 fill.fillControls(current,menu,()=>run('pose',pose()),()=>pick('protect'))
 on('cameraAxis',()=>viewAxis().forEach((v,i)=>$('axis'+i).value=v.toFixed(3)))
 on('project',project)
 if(current.projection)$('next').textContent='Project footprint  →'
}
function findFootprint(before){
 if(JSON.stringify(pose())!==before)return run('pose',pose())
 if($('directional')?.checked)return project()
 current.projection=undefined
 return run('outline',{level:'Balanced',marks:[]})
}
function place(){
 fillTools()
 const before=JSON.stringify(pose())
 placementChanged(before)
 if($('saved'))on('saved',()=>run('outline',{saved:true}))
 if($('manual'))on('manual',()=>startManual(before))
 on('apply',()=>run('pose',pose()))
 on('resetNodes',()=>run('pose',{...pose(),nodes:{}}))
 on('pickNode',()=>pick('pickNode'))
 on('pinMesh',centerOnGuide)
 on('next',()=>findFootprint(before))
}
async function startManual(before){
 if(JSON.stringify(pose())!==before){
  const initial=current
  await run('pose',pose())
  if(initial===current)return
 }
 return run('paintStart',{blank:true})
}
function outline(marks=current.outline.marks){return run('outline',{level:value('level'),marks})}
function projectedBase(){
 current.soften=$('soften').checked
 const seedHandles=$('reuseHandles')?.checked?current.seedHandles:undefined
 return run('base',{region:0,smooth:1,handles:[],seedHandles,reduce:false,soften:current.soften})
}
function footprint(){
 if(current.editable)paint.mount(current,run,error)
 if(current.editable||current.outline.axis)return on('next',projectedBase)
 if($('snap'))on('snap',()=>run('paintStart',{region:$('region')?num('region'):0}))
 if(current.outline.saved)return on('next',()=>run('base',{region:0,smooth:1,handles:[]}))
 automaticTools()
}
function automaticTools(){
 $('region').value=current.reviews.findIndex(r=>!r.error)
 $('region').onchange=()=>region(num('region'))
 for(const id of ['add','remove','tip'])on(id,()=>pick(id))
 on('resetMarks',()=>outline([]))
 on('apply',()=>outline())
 on('next',()=>{
  if(value('level')!==current.outline.level)return outline()
  run('base',{region:num('region'),smooth:1,handles:[]})
 })
}
function readHandles(){
 if(edits.length)edits[handle]={...edits[handle],delta:vec('lift'),radius:num('radius')}
 const repairRim=$('repairRim')?.checked??current.elevation.repairRim
 return {smooth:num('smooth'),handles:edits,reduce:$('reduce').checked,repairRim}
}
function selectEditor(){
 clearInspection()
 readHandles()
 handle=num('handle')
 unlock=$('unlock').checked
 handles()
}
function removeHandle(){
 clearInspection()
 edits.splice(handle,1)
 handles()
 run('edit',readHandles())
}
function handles(){
 handle=Math.min(handle,Math.max(0,edits.length-1))
 $('handles').innerHTML=handleForm(edits,handle,unlock)
 mark(edits[handle]?.index)
 if(!edits.length)return
 for(const i of [0,1])$('lift'+i).disabled=!unlock
 $('handle').onchange=selectEditor
 $('unlock').onchange=selectEditor
 on('drop',removeHandle)
}
function clearInspection(){
 if(current.inspection==null)return
 delete current.inspection
 $('rimInfo').textContent=$('rimInfo').dataset.help
 for(const b of document.querySelectorAll('[data-rim]'))b.setAttribute('aria-pressed','false')
 mark(edits[handle]?.index)
}
function locateTurn(index,focus){
 if(focus&&index===current.inspection)return clearInspection()
 if(mode)pick(mode)
 current.inspection=index
 const row=current.rimReview.changes[index]
 const label=current.elevation.repairRim?'Applied':'Proposed'
 const dist=q=>q.p95.toFixed(3)
 $('rimInfo').textContent=label+' shift at vertex '+row.ids[1]+' · '+row.shift.toFixed(2)+
  ' mm. Local p95 before handles '+dist(row.before)+' → '+dist(row.after)+' mm.'
 for(const b of document.querySelectorAll('[data-rim]')){
  b.setAttribute('aria-pressed',String(Number(b.dataset.rim)===index))
 }
 inspectRim(row,focus)
}
function reviewTurns(){
 if(!$('repairRim'))return
 $('rimInfo').dataset.help=$('rimInfo').textContent
 $('repairRim').onchange=()=>run('edit',readHandles())
 for(const b of document.querySelectorAll('[data-rim]')){
  b.onclick=()=>locateTurn(Number(b.dataset.rim),true)
 }
 if(current.inspection!=null)locateTurn(current.inspection,false)
}
function elevation(){
 edits=structuredClone(current.elevation.handles)
 handles()
 reviewTurns()
 on('pickHandle',()=>pick('pickHandle'))
 on('apply',()=>run('edit',readHandles()))
 on('next',()=>run('score',readHandles()))
}
function profile(){
 return {preset:value('preset'),rim:num('rim'),fair:num('fair'),detail:num('detail')}
}
function inflation(){
 on('apply',()=>run('profile',profile()))
 on('next',()=>run('customize',profile()))
 $('preset').onchange=()=>run('profile',profile())
}
function readRegion(){
 const row=regions[active]
 if(!row)return
 const keys=row.index==null?['center','width','strength']:['radius','strength']
 for(const key of keys)row[key]=num(key)
 $('activeRegion').options[active].textContent=regionName(row,active)
}
function tune(){
 const p={gain:num('gain'),full:num('full'),peak:num('peak'),length:num('length')}
 if(!$('regional'))return {...p,center:num('center'),region:num('region')}
 readRegion()
 return {...p,definition:num('definition'),regions}
}
function regionEditor(){
 if(mode)pick(mode)
 $('regionCount').textContent='Regional hypertrophy · '+regions.length
 $('regional').innerHTML=regionalForm(regions,active,menu.maxRegions)
 for(const id of ['addSpot','moveSpot'])if($(id))on(id,()=>pickSpot(id))
 if($('addBand'))on('addBand',()=>addRegion({center:.5,width:.08,strength:.2}))
 showRegion($('regional').parentElement.open?regions[active]:null)
 if(!regions.length)return
 $('activeRegion').onchange=switchRegion
 on('dropRegion',dropRegion)
}
function switchRegion(){
 readRegion()
 active=num('activeRegion')
 regionEditor()
}
function addRegion(row){
 readRegion()
 active=regions.push(row)-1
 regionEditor()
 scheduleLive()
}
function dropRegion(){
 regions.splice(active,1)
 active=Math.max(0,Math.min(active,regions.length-1))
 regionEditor()
 scheduleLive()
}
function pickSpot(id){
 pick(id)
 if(!mode)return
 startSpot()
 $(id).textContent='Cancel pick'
}
function selectSpot(e){
 const index=faceVertex(e,'surface')
 if(index==null)return error('Tap the outer VCP surface. Rotate the view if needed.')
 if(mode==='addSpot')return addRegion({index,radius:35,strength:.2})
 readRegion()
 regions[active].index=index
 regionEditor()
 scheduleLive()
}
function regionalControls(){
 regions=structuredClone(current.morphology.regions||[])
 active=Math.min(current.active||0,Math.max(0,regions.length-1))
 regionEditor()
 const section=$('regional').parentElement
 section.ontoggle=()=>{
  if(!section.isConnected)return
  if(mode)pick(mode)
  showRegion(section.open?regions[active]:null)
 }
}
function stopLive(){
 clearTimeout(delay)
 live?.abort()
 live=null
}
async function updateLive(){
 const controller=live=new AbortController()
 try{
  const reply=await send('live',tune(),null,controller.signal)
  if(live===controller)tentative(unpack(reply.vertices))
 }catch(e){
  if(!controller.signal.aborted)error(e.message)
 }
}
function scheduleLive(){
 stopLive()
 if($('neutralView').getAttribute('aria-pressed')==='true')neutralView(false)
 error('')
 $('measured').hidden=true
 $('pending').hidden=false
 delay=setTimeout(updateLive,55)
}
function customize(){
 if($('regional'))regionalControls()
 on('apply',()=>run('tune',tune()))
 on('resetTune',()=>run('tune',{}))
 on('next',()=>run('audit',tune()))
}
function result(){
 on('save',()=>download(JSON.stringify(current.recipe),'membrane.vcp.json','application/json'))
 on('guide',()=>obj(current.meshes.final,'guide-G'+current.layer))
 on('shell',()=>obj(current.meshes.surface,'VCP'))
 on('next',()=>run('source',{id:current.info.id||'FMA34682'}))
}
const bind=[null,source,place,footprint,elevation,inflation,customize,result]
function selectHandle(e){
 const index=faceVertex(e,'base')
 if(index==null)return error('Show the base and tap a point on it.')
 clearInspection()
 readHandles()
 edits.push({index,radius:25,delta:[0,0,0]})
 handle=edits.length-1
 handles()
 pick('pickHandle')
}
function tap(e){
 if(mode==='protect')return fill.protect(e)
 if(mode==='addSpot'||mode==='moveSpot')return selectSpot(e)
 if(mode==='pickHandle')return selectHandle(e)
 const goal=hit(e,'guide')
 if(!goal)return error('Show the incoming guide and tap its surface.')
 const point=goal.point.toArray()
 if(mode==='pinMesh')return run('pose',{...pose(),target:point})
 if(mode==='pickNode'){
  const p=pose()
  return run('pose',{...p,nodes:{...p.nodes,[num('node')]:point}})
 }
 const mark={kind:mode,point,radius:num('brush')}
 outline([...current.outline.marks,mark])
}
function pointerDown(e){
 if(!current||job)return
 if(paint?.begin(e))return
 const lateral=current.stage===4&&unlock&&edits.length&&!mode&&hit(e,'base')
 start={x:e.clientX,y:e.clientY,lateral}
 if(lateral){
  start.delta=vec('lift')
  dragMode(true)
  $('canvas').setPointerCapture(e.pointerId)
 }
}
function pointerMove(e){
 if(!job)paint?.move(e)
 if(!start?.lateral)return
 $('lift0').value=(start.delta[0]+(e.clientX-start.x)*scale()).toFixed(2)
 $('lift1').value=(start.delta[1]-(e.clientY-start.y)*scale()).toFixed(2)
}
function pointerUp(e){
 if(!job)paint?.end(e)
 if(!start)return
 const prior=start
 start=null
 dragMode(false)
 if(prior.lateral)return run('edit',readHandles())
 if(mode&&Math.hypot(prior.x-e.clientX,prior.y-e.clientY)<6)tap(e)
}
function wheel(e){
 if(current?.stage!==4||!edits.length||mode||job)return
 e.preventDefault()
 e.stopImmediatePropagation()
 $('lift2').value=(num('lift2')-Math.sign(e.deltaY)*.5).toFixed(2)
 clearTimeout(delay)
 delay=setTimeout(()=>run('edit',readHandles()),240)
}
function releaseDrag(){
 paint?.cancel()
 start=null
 dragMode(false)
}
function inputs(){
 const canvas=$('canvas')
 canvas.addEventListener('pointerdown',pointerDown,true)
 canvas.addEventListener('pointermove',pointerMove)
 canvas.addEventListener('pointerup',pointerUp)
 canvas.addEventListener('pointercancel',releaseDrag)
 canvas.addEventListener('wheel',wheel,{passive:false,capture:true})
 $('form').oninput=e=>{
  const t=e.target
  if(t.type==='range')$(t.id+'Val').textContent=t.value
  if(current.stage===6&&t.type==='range')scheduleLive()
 }
}
function initialMesh(){
 const id=new URLSearchParams(location.search).get('mesh')
 return menu.library.some(r=>r.id===id)?id:'FMA34682'
}
async function openInitial(){
 const example=new URLSearchParams(location.search).get('example')
 if(fill&&example==='latissimus')return (await import('./latissimus.js')).example(run,()=>current)
 if(!example)return run('source',{id:initialMesh()})
 const response=await fetch('/examples/'+encodeURIComponent(example))
 if(response.ok)return run('restore',{},await response.blob())
 await run('source',{id:initialMesh()})
 error('Example unavailable on this host. Select a mesh or open a recipe.')
}
function toolbar(){
 on('cancel',cancel)
 on('undo',undo)
 on('redo',redo)
 on('back',()=>back(current.stage-1))
 on('open',()=>$('recipe').click())
 on('last',()=>download(JSON.stringify(accepted),'membrane.vcp.json','application/json'))
 fileInput('recipe','restore',()=>({}))
 on('steps',e=>back(Number(e.target.closest('button')?.dataset.stage)))
}
async function init(){
 toolbar()
 inputs()
 menu=await fetch('/catalogue').then(r=>r.json())
 if(menu.faceTools)paint=await import('./paint.js')
 if(menu.fillSources)fill=await import('./fill.js')
 $('legacy').hidden=!menu.legacy
 await openInitial()
}
init().catch(e=>error(e.message))
