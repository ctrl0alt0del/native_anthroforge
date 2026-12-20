const $=id=>document.getElementById(id)
let active, target, zoom=1
const panels=[], defaults={13398:[1,2],13377:[3,4],34682:[2,5],34684:[2,5]}
const marks={measured:'Fit passed',review:'Review fit',rejected:'No fit','no footprint':'No outline'}
function decode(s,faces=false){
 const bytes=Uint8Array.from(atob(s),c=>c.charCodeAt(0))
 return faces?new Uint32Array(bytes.buffer):new Float32Array(bytes.buffer)
}
function positioned(points){
 const v=decode(points),axis=Number($('axis').value)
 if(axis===2)return v
 for(let i=0;i<v.length;i+=3){
  const value=v[i+axis]
  if(axis===0)v[i]=v[i+1]
  v[i+1]=v[i+2]
  v[i+2]=value
 }
 return v
}
function surface(m){
 return {v:positioned(m.v),f:decode(m.f,true)}
}
function preparePanel(panel){
 const row=active.rows[Number(panel.select.value)]
 panel.row=row
 panel.guide=surface(study.guides[row.guide])
 panel.patch=row.a?surface(row.a):null
 panel.b=row.b?positioned(row.b):null
 panel.c=row.c?positioned(row.c):null
 panel.badge.textContent=marks[row.state]
 panel.badge.dataset.mark=row.state
 panel.caption.innerHTML=description(row)
}
function topology(row){
 if(!row.regions)return row.error
 const regions=row.regions+(+row.regions===1?' region':' regions')
 const holes=+row.holes?' · '+row.holes+(+row.holes===1?' hole':' holes'):''
 return regions+holes+' · '+row.vertices+' vertices'
}
function description(row){
 const fit=row.fresh_shell_p95?'Shell p95 '+(+row.fresh_shell_p95).toFixed(2)+' mm':''
 const reason=row.reason==='No suitable projection'?row.reason:''
 const flags=+row.invalid?' · '+row.invalid+' invalid preview excluded':''
 const outside=' · '+row.beyond_mm30+'% over 30 mm outside'
 const first='<b>'+topology(row)+'</b>'
 const stats=row.inside_mm1+'% inside by over 1 mm'+outside
 return first+'<div class="details">'+stats+'</div><div class="details">'+(fit||reason)+flags+'</div>'
}
function addPanel(index){
 const node=$('panel').content.firstElementChild.cloneNode(true)
 $('panels').appendChild(node)
 const select=node.querySelector('select')
 select.setAttribute('aria-label','Checkpoint '+(index+1))
 const panel={select,canvas:node.querySelector('canvas'),caption:node.querySelector('figcaption'),
              badge:node.querySelector('strong')}
 select.onchange=()=>{preparePanel(panel);draw()}
 panels.push(panel)
}
function options(panel,chosen){
 panel.select.replaceChildren()
 active.rows.forEach((r,i)=>{
  const label=r.guide.toUpperCase()+' · '+r.stage+(r.case.startsWith('saved')?' · saved':'')
  panel.select.add(new Option(label,i))
 })
 panel.select.selectedIndex=chosen
}
function choosePair(){
 const code=$('case').value
 const rows=active.rows
 const stages=defaults[code]||[Number(rows[0].guide[1]),Number(rows[1].guide[1])]
 panels.forEach((panel,i)=>options(panel,rows.findIndex(r=>r.guide==='g'+stages[i])))
 $('pair').disabled=!rows.some(r=>r.case.startsWith('saved'))
 $('pair').hidden=$('pair').disabled
}
function savedPair(){
 const rows=active.rows
 const right=rows.findIndex(row=>row.case.startsWith('saved'))
 panels[1].select.selectedIndex=right
 panels[0].select.selectedIndex=rows.findIndex(row=>row.guide===rows[right].guide)
 panels.forEach(preparePanel)
 draw()
}
function change(){
 const code=$('case').value
 active=study.cases[code]
 choosePair()
 const row=active.rows[0]
 const posed=['34680','34682','34684','32547','13358','79979','37697','38501','38479'].includes(code)
 const pose=posed?'Approximate T-pose from project bone transforms. ':'Original reference pose. '
 $('source').textContent=pose+'FMA'+code+' · Selected component contains '+row.kept_pct+
 '% of source faces · '+row.target_crossings+' detected target triangle intersections.'
 $('axis').value=['34680','34682','34684','37697','38501','38479'].includes(code)?'0':'2'
 position()
}
function planeRange(){
 const plane=$('plane')
 let lo=Infinity,hi=-Infinity
 for(let i=2;i<target.v.length;i+=3){
  lo=Math.min(lo,target.v[i])
  hi=Math.max(hi,target.v[i])
 }
 plane.min=Math.ceil(lo*10)/10
 plane.max=Math.floor(hi*10)/10
 const probe=$('case').value==='13398'&&$('axis').value==='2'
 plane.value=probe?1282.1:(lo+hi)/2
}
function position(){
 zoom=1
 target=surface(study.targets[$('case').value])
 planeRange()
 panels.forEach(preparePanel)
 draw()
}
function frame(curve,w,h){
 let x0=Infinity,x1=-Infinity,y0=Infinity,y1=-Infinity
 for(let i=0;i<curve.length;i+=2){
  x0=Math.min(x0,curve[i])
  x1=Math.max(x1,curve[i])
  y0=Math.min(y0,curve[i+1])
  y1=Math.max(y1,curve[i+1])
 }
 const scale=zoom*Math.min(w/(x1-x0+64),h/(y1-y0+64))
 return {x:w/2-scale*(x0+x1)/2,y:h/2+scale*(y0+y1)/2,scale}
}
function background(ctx,guide,z,view){
 const {x,y,scale}=view
 const path=contours(guide.v,guide.f,z)
 ctx.fillStyle='#d5dfe2'
 ctx.beginPath()
 for(let i=0;i<path.length;i+=4){
  ctx.moveTo(x+path[i]*scale,y-path[i+1]*scale)
  ctx.lineTo(x+path[i+2]*scale,y-path[i+3]*scale)
  ctx.lineTo(0,0)
  ctx.closePath()
 }
 ctx.fill('evenodd')
 stroke(ctx,path,view,'#677b83',1.8)
}
function overlays(ctx,panel,z,view){
 if(!panel.patch)return
 const {v,f}=panel.patch
 stroke(ctx,contours(v,f,z),view,'#078575',3.1)
 if(!$('fit').checked||!panel.b)return
 stroke(ctx,contours(panel.b,f,z),view,'#784caa',1.9)
 stroke(ctx,contours(panel.c,f,z),view,'#205ec2',1.9)
}
function paint(panel,z,line,view){
 const c=panel.canvas,ratio=Math.min(devicePixelRatio,2)
 c.width=c.clientWidth*ratio
 c.height=c.clientHeight*ratio
 const ctx=c.getContext('2d')
 ctx.scale(ratio,ratio)
 ctx.lineCap='round'
 background(ctx,panel.guide,z,view)
 stroke(ctx,line,view,'#c65434',$('fit').checked?5:2.5)
 overlays(ctx,panel,z,view)
 scaleBar(ctx,c.clientHeight,view.scale)
 if(!line.length)ctx.fillText('No reference at this slice',12,22)
}
function draw(){
 const c=panels[0].canvas,z=+$('plane').value
 const line=contours(target.v,target.f,z)
 const view=frame(line.length?line:[0,0],c.clientWidth,c.clientHeight)
 for(const panel of panels)paint(panel,z,line,view)
 $('mm').textContent=z.toFixed(1)+' mm'
}
function connect(){
 for(const [key,c] of Object.entries(study.cases))$('case').add(new Option(c.name,key))
 $('case').value='13398'
 $('case').onchange=change
 $('axis').onchange=position
 $('plane').oninput=draw
 $('fit').onchange=draw
 $('pair').onclick=savedPair
 $('reset').onclick=change
 $('minus').onclick=()=>{zoom=Math.max(.2,zoom/1.4);draw()}
 $('plus').onclick=()=>{zoom=Math.min(4,zoom*1.4);draw()}
 window.onresize=draw
}
addPanel(0)
addPanel(1)
connect()
change()
