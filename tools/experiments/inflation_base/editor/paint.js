// One pointer stroke becomes one immutable step. The server owns face selection.
import {$,num} from './panels.js'
import {dragMode,hit,inspectPatch,overlay,planePoint,scale,screenPoint,unpack} from './scene.js'

const buttons={add:'paintAdd',erase:'paintErase',close:'paintClose'}
const tips={
 add:'Drag on the guide to extend the blue patch. Tap Add brush again to rotate.',
 erase:'Brush inward from the edge. Keep one connected patch without holes.',
 close:'Drag between two dots across the notch. Rotate first if the edges overlap.',
 idle:'Choose a drawing tool. Select it again to rotate the view.'
}
const dist=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1])
let state,submit,report,canvas,rim,stroke,hover

function visible(id,on){
 const b=$('show-'+id)
 if(b&&b.getAttribute('aria-pressed')!==String(on))b.click()
}
function project(){
 if(!canvas)return
 for(const v of rim)v.screen=screenPoint(v.xyz)
 render()
}
function size(){
 const box=$('canvas').getBoundingClientRect()
 const ratio=window.devicePixelRatio
 const w=Math.round(box.width*ratio),h=Math.round(box.height*ratio)
 if(canvas.width!==w)canvas.width=w
 if(canvas.height!==h)canvas.height=h
 const ctx=canvas.getContext('2d')
 ctx.setTransform(ratio,0,0,ratio,0,0)
 ctx.clearRect(0,0,box.width,box.height)
 return ctx
}
function dot(ctx,[x,y],r,c){
 ctx.beginPath()
 ctx.arc(x,y,r,0,Math.PI*2)
 ctx.fillStyle=c
 ctx.fill()
 ctx.strokeStyle='white'
 ctx.lineWidth=1.4
 ctx.stroke()
}
function line(ctx,path,color,width){
 if(!path.length)return
 ctx.beginPath()
 ctx.moveTo(...path[0])
 for(const point of path.slice(1))ctx.lineTo(...point)
 ctx.strokeStyle=color
 ctx.lineWidth=width
 ctx.lineCap='round'
 ctx.lineJoin='round'
 ctx.stroke()
}
function outline(ctx){
 const guide=state.lesson?.ends||[]
 const pts=rim.map(v=>v.screen)
 line(ctx,[...pts,pts[0]],'#143648',1.8)
 if(state.tool!=='close')return
 for(const v of rim)dot(ctx,v.screen,3,'#145879')
 for(const v of rim){
  if(guide.includes(v.index))dot(ctx,v.screen,8,'#eb8711')
 }
 if(hover?.snap)dot(ctx,hover.snap.screen,7,'#007966')
 if(stroke)dot(ctx,stroke.first.screen,7,'#007966')
}
function render(){
 const ctx=size()
 if(state.suspects)showSuspects(ctx)
 if(rim.length&&$('show-region')?.getAttribute('aria-pressed')==='true')outline(ctx)
 if(!state.tool)return
 const path=stroke?.path||[]
 if(state.tool==='close')return line(ctx,path,'#ffad31',3)
 const radius=Math.max(2,num('paintRadius')/scale())
 const c=state.tool==='add'?'#0a986d':'#e05832'
 line(ctx,path,c+'66',2*radius)
 if(hover)dot(ctx,hover.xy,radius,c+'44')
}
function showSuspects(ctx){
 ctx.fillStyle='#dd4b26b0'
 for(const triangle of state.suspects){
  ctx.beginPath()
  triangle.forEach(point=>ctx.lineTo(...screenPoint(point)))
  ctx.fill()
 }
}
export function diagnose(){
 if(!state?.outline.axis||!state.meshes.region0)return ''
 const {v,f}=state.meshes.region0
 const vertices=unpack(v),faces=unpack(f,Uint32Array)
 state.suspects=state.glancing.map(i=>
  Array.from(faces.slice(3*i,3*i+3),j=>vertices.slice(3*j,3*j+3)))
 render()
 return state.suspects.length?'Orange faces are steep or reversed in the initial projection. Inspect these areas.':''
}
function nearest(point){
 let found,d=23
 const guide=state.lesson?.ends||[]
 for(const item of rim){
  if(guide.includes(item.index)&&dist(point,item.screen)<13)return item
 }
 for(const item of rim){
  const distance=dist(point,item.screen)
  if(distance<d){d=distance;found=item}
 }
 return found
}
function sample(e){
 const rect=$('canvas').getBoundingClientRect()
 const xy=[e.clientX-rect.left,e.clientY-rect.top]
 return {xy,snap:state.tool==='close'?nearest(xy):null}
}
function select(tool){
 state.tool=tool
 hover=null
 for(const [key,id] of Object.entries(buttons))$(id).setAttribute('aria-pressed',String(key===tool))
 $('paintSize').hidden=tool==='close'
 $('paintHelp').textContent=tips[tool||'idle']
 $('hint').textContent=tool?'Drag to draw · Scroll to zoom · Right drag to pan':'Drag to rotate · Scroll to zoom · Right drag to pan'
 if(tool)visible('region',true)
 if(tool&&tool!=='close')visible('guide',true)
 if(tool==='close'&&state.lesson)$('paintHelp').textContent='Drag from one orange dot to the other across the notch.'
 render()
}
function inspect(){
 const {center,axis,size}=state.lesson
 visible('reference',false)
 inspectPatch(center,axis,size)
 select('close')
}
function lesson(){
 if(!state.lesson)return
 const button=document.createElement('button')
 button.textContent='Inspect notch'
 button.id='inspectNotch'
 button.className='wide'
 button.onclick=inspect
 $('paintExample').append(button)
 if(state.lesson.inspect&&state.tool!=='erase'&&state.tool!=='add')inspect()
}
function boundary(s){
 if(!s.rim.length)return []
 const positions=unpack(s.meshes.region0.v)
 return s.rim.map(index=>({index,xyz:Array.from(positions.slice(3*index,3*index+3))}))
}
function createOverlay(s){
 canvas=document.createElement('canvas')
 canvas.id='paintOverlay'
 $('canvas').after(canvas)
 rim=boundary(s)
 overlay(project)
 project()
}
export function mount(s,run,error){
 state=s
 submit=run
 report=error
 createOverlay(s)
 for(const [key,id] of Object.entries(buttons))$(id).onclick=()=>select(s.tool===key?null:key)
 $('paintClose').disabled=$('paintErase').disabled=!rim.length
 $('paintRadius').oninput=render
 select(rim.length?s.tool:'add')
 lesson()
}
export function reset(){
 if(!canvas)return
 overlay(null)
 canvas.remove()
 canvas=state=stroke=hover=null
 rim=[]
}
export function begin(e){
 if(!state?.tool||e.button!==0)return false
 if(stroke||!e.isPrimary)return true
 report('')
 state.suspects=null
 hover=sample(e)
 if(state.tool==='close'&&!hover.snap)return miss()
 dragMode(true)
 $('canvas').setPointerCapture(e.pointerId)
 stroke={id:e.pointerId,first:hover.snap,path:[hover.xy]}
 render()
 return true
}
function miss(){
 report('Start the stroke on a boundary dot. Zoom in for finer control.')
 return true
}
export function move(e){
 if(!state?.tool||!e.isPrimary)return
 hover=sample(e)
 if(stroke&&dist(stroke.path.at(-1),hover.xy)>1)stroke.path.push(hover.xy)
 render()
}
function guideHits(path){
 const rect=$('canvas').getBoundingClientRect(),points=[]
 const pitch=Math.max(1,Math.min(5,.5*num('paintRadius')/scale()))
 for(const [i,xy] of path.entries()){
  const prev=path[i-1]||xy
  const n=Math.max(1,Math.ceil(dist(xy,prev)/pitch))
  for(let j=1;j<=n;j++){
   const [x,y]=prev.map((a,k)=>a+(xy[k]-a)*j/n)
   const p=hit({clientX:x+rect.left,clientY:y+rect.top},'guide')
   if(!p)throw Error('Keep the brush on the visible guide.')
   points.push(p.point.toArray())
  }
 }
 return points
}
function closure({first,path},last){
 if(!last||last===first)throw Error('Finish on a different boundary dot.')
 const points=path.map(([x,y],i)=>{
  const anchor=first.xyz.map((p,k)=>p+(last.xyz[k]-p)*i/(path.length-1))
  return planePoint(x,y,anchor)
 })
 return {tool:'close',ends:[first.index,last.index],points}
}
export function end(e){
 if(!stroke||stroke.id!==e.pointerId)return
 const prior=stroke
 const last=sample(e)
 prior.path.push(last.xy)
 cancel()
 state.radius=num('paintRadius')
 state.soften=$('soften').checked
 state.reuse=$('reuseHandles')?.checked
 try{
  const args=state.tool==='close'?closure(prior,last.snap):
   {tool:state.tool,radius:state.radius,points:guideHits(prior.path)}
  submit('paint',args)
 }catch(exc){report(exc.message)}
}
export function cancel(){
 if(!canvas)return
 stroke=hover=null
 dragMode(false)
 render()
}
