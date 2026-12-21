const $=id=>document.getElementById(id)
const unpack=(s,type=Float32Array)=>new type(Uint8Array.from(atob(s),c=>c.charCodeAt(0)).buffer)
const a=unpack(study.a),b=unpack(study.b),v=unpack(study.v)
const f=unpack(study.f,Uint32Array),t=unpack(study.t,Uint32Array)
const rim=unpack(study.rim,Uint32Array)
const names={
 reference:'Original · 0.1 mm rim',
 raised:'Raised · 2 mm rim',
 'raised-fair':'Raised and smoothed · 2 mm rim'
}
let active
function label(id){
 if(names[id])return names[id]
 const [kind,width,amount]=id.split('-')
 const prefix=kind==='fair'?'Smoothed':'Smoothstep'
 return prefix+' · '+Math.round(+width*100)+'% band'+(amount?' · '+amount+'×':'')
}
function selectTrial(){
 const row=study.trials[$('trial').value]
 active={top:unpack(row.top),first:unpack(row.first),final:unpack(row.final)}
 const s=row.scores,r=row.audit
 $('original').textContent='Rim thickness '+s.rim_mm+' mm · Median B to A rim offset '+study.gap.toFixed(1)+' mm'
 $('changed').textContent=r.outside_support+' vertices moved beyond support · Clearance adjustment up to '+(+r.max_mm).toFixed(2)+' mm'
 $('metrics').textContent=s.sharp+' sharp edges on C · '+s.rim_sharp+' near the rim · Shell p95 '+(+s.p95).toFixed(2)+' mm · Volume change '+(+s.volume_pct).toFixed(1)+'%'
 render()
}
function cut(z){
 const guide=contours(v,t,z),foot=contours(a,f,z)
 const deep=contours(b,f,z),top=contours(active.top,f,z)
 const first=contours(active.first,t,z),final=contours(active.final,t,z)
 return {guide,foot,deep,top,first,final,wall:walls(z)}
}
function walls(z){
 const pts=new Float32Array([...b,...active.top])
 const faces=[],n=b.length/3
 for(let i=0;i<rim.length;i+=2){
  const u=rim[i],w=rim[i+1]
  faces.push(u,w,w+n,u,w+n,u+n)
 }
 return contours(pts,faces,z)
}
function frame(lines,w,h){
 const pts=[...lines.foot,...lines.deep,...lines.top]
 const xs=pts.filter((_,i)=>!(i%2)),ys=pts.filter((_,i)=>i%2)
 const l=Math.min(...xs),r=Math.max(...xs),u=Math.max(...ys),d=Math.min(...ys)
 if(!pts.length)return {scale:1,x:w/2,y:h/2}
 const scale=Math.min(w/(r-l+37),h/(u-d+24))
 return {scale,x:w/2-scale*(l+r)/2,y:h/2+scale*(u+d)/2}
}
function drawGuide(ctx,lines,view){
 if($('first').checked){
  ctx.setLineDash([6,4])
  stroke(ctx,lines.first,view,'#985497',2)
  ctx.setLineDash([])
 }
 stroke(ctx,lines.final,view,'#1252bb',3)
}
function drawMuscle(ctx,lines,view,after){
 stroke(ctx,lines.guide,view,'#84929a',after?1.2:2)
 if(!after&&$('footprint').checked)stroke(ctx,lines.foot,view,'#24405d',4)
 stroke(ctx,lines.deep,view,'#168278',2.5)
 stroke(ctx,lines.wall,view,'#bc4a28',2.5)
 stroke(ctx,lines.top,view,'#bc4a28',after?2.5:3.5)
 if(after)drawGuide(ctx,lines,view)
}
function draw(canvas,lines,after){
 const w=canvas.clientWidth,h=canvas.clientHeight
 const ratio=Math.min(2,devicePixelRatio)
 canvas.width=w*ratio
 canvas.height=h*ratio
 const ctx=canvas.getContext('2d')
 ctx.scale(ratio,ratio)
 ctx.lineCap='round'
 const view=frame(lines,w,h)
 drawMuscle(ctx,lines,view,after)
 scaleBar(ctx,h,view.scale)
}
function render(){
 const z=+$('plane').value,lines=cut(z)
 $('mm').textContent=z.toFixed(1)+' mm'
 draw($('old'),lines,false)
 draw($('new'),lines,true)
}
for(const id of Object.keys(study.trials))$('trial').add(new Option(label(id),id))
$('trial').onchange=selectTrial
for(const id of ['plane','first','footprint'])$(id).oninput=render
window.onresize=render
selectTrial()
