const $=id=>document.getElementById(id)
const methods=[['0','Defaults'],['8','8 presets'],['32','32 presets'],['128','128 presets'],
 ['discrete','32 · discrete depth'],['geometry','32 · mesh ranking'],['refined','Continuous fit'],
 ['residual','32 + correction'],['direct','Direct thickness']]
const panels=[]
let active, target, faces, base, triangles
function decode(data,Type=Float32Array){
 const bytes=Uint8Array.from(atob(data),c=>c.charCodeAt(0))
 return new Type(bytes.buffer)
}
function oriented(encoded){
 const axis=+$('axis').value,points=decode(encoded)
 if(axis===2)return points
 for(let i=0;i<points.length;i+=3){
  const z=points[i+axis]
  if(axis===0)points[i]=points[i+1]
  points[i+1]=points[i+2]
  points[i+2]=z
 }
 return points
}
function loadPanel(p){
 const row=active.variants[p.select.value]
 p.top=oriented(row.top)
 p.metric.textContent='P95 '+row.p95.toFixed(2)+' mm'
 p.caption.textContent=row.label+' · '+$('muscle').value
}
function addPanel(method){
 const article=$('panel').content.firstElementChild.cloneNode(true)
 $('panels').append(article)
 const select=article.querySelector('select')
 const panel={select,canvas:article.querySelector('canvas'),metric:article.querySelector('strong'),
  caption:article.querySelector('address')}
 select.setAttribute('aria-label','Method '+(panels.length+1))
 methods.forEach(([value,name])=>select.add(new Option(name,value)))
 select.value=method
 select.onchange=()=>{loadPanel(panel);draw()}
 panels.push(panel)
}
function choose(){
 active=study[$('muscle').value]
 faces=decode(active.faces,Uint32Array)
 triangles=decode(active.triangles,Uint32Array)
 orient()
}
function orient(){
 target=oriented(active.target)
 base=oriented(active.base)
 panels.forEach(loadPanel)
 let low=Infinity,high=-Infinity
 for(let i=2;i<target.length;i+=3){
  low=Math.min(low,target[i])
  high=Math.max(high,target[i])
 }
 const slider=$('plane')
 slider.min=Math.ceil(low*10)/10
 slider.max=Math.floor(high*10)/10
 slider.value=(low+high)/2
 draw()
}
function viewBox(paths,w,h){
 let l=Infinity,r=-Infinity,b=Infinity,t=-Infinity
 for(const points of paths)for(let i=0;i<points.length;i+=2){
  l=Math.min(l,points[i])
  r=Math.max(r,points[i])
  b=Math.min(b,points[i+1])
  t=Math.max(t,points[i+1])
 }
 if(!isFinite(l))return {x:0,y:0,scale:1}
 const scale=.85*Math.min(w/Math.max(r-l,1),h/Math.max(t-b,1))
 return {x:w/2-scale*(l+r)/2,y:h/2+scale*(t+b)/2,scale}
}
function paint(canvas,lines,view){
 const ratio=Math.min(2,devicePixelRatio)
 canvas.width=canvas.clientWidth*ratio
 canvas.height=canvas.clientHeight*ratio
 const ctx=canvas.getContext('2d')
 ctx.scale(ratio,ratio)
 ctx.lineCap='round'
 stroke(ctx,lines[0],view,'#d66c44',5)
 stroke(ctx,lines[1],view,'#00796e',2)
 stroke(ctx,lines[2],view,'#2159b8',2)
 scaleBar(ctx,canvas.clientHeight,view.scale)
 if(!lines[0].length)ctx.fillText('No reference at this slice',12,24)
}
function draw(){
 const z=+$('plane').value,c=panels[0].canvas
 const paths=[contours(target,faces,z),contours(base,triangles,z)]
 const tops=panels.map(p=>contours(p.top,triangles,z))
 const view=viewBox([...paths,...tops],c.clientWidth,c.clientHeight)
 panels.forEach((p,i)=>paint(p.canvas,[...paths,tops[i]],view))
 $('location').textContent=z.toFixed(1)+' mm'
}
addPanel('32')
addPanel('residual')
for(const [key,record] of Object.entries(study))$('muscle').add(new Option(record.name,key))
$('muscle').value='g2-FMA34682'
$('muscle').onchange=choose
$('axis').onchange=orient
$('plane').oninput=draw
window.onresize=draw
choose()
