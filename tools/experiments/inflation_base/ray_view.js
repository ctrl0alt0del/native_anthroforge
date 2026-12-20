const T=exports,$=id=>document.getElementById(id),canvas=$('view')
const renderer=new T.WebGLRenderer({canvas,antialias:true,preserveDrawingBuffer:true})
renderer.setPixelRatio(Math.min(devicePixelRatio,2))
renderer.setClearColor(0xe7eeea)
const camera=new T.OrthographicCamera(-1,1,1,-1,.1,10000)
camera.position.z=3500
const panels=[scene(),scene()]
const choices={span:'First to last',occupied:'Occupied intervals',longest:'Longest interval',single:'Single interval only',original:'Original control'}
const labels={primary:'Primary comparison',measured:'Other checkpoints',review:'Flagged placements',additional:'Additional pieces'}
const ui={match:false,error:false,wire:false}
const current=()=>study.cases[$('case').value]
const selected=()=>current().options[$('rule').value]
const mm=x=>Number(x).toFixed(2)+' mm'
let yaw=0,pitch=0,zoom=1,center=new T.Vector3(),basis,models=[],drag
function light(color,power,x,y,z){
 const source=new T.DirectionalLight(color,power)
 source.position.set(x,y,z)
 return source
}
function scene(){
 const s=new T.Scene()
 s.add(new T.HemisphereLight(0xf8fff9,0xb9c6d3,1.28))
 s.add(light(0xfff4e1,2.15,-.78,.96,.88),light(0xe2f1ff,.55,.95,-.16,.5))
 s.add(light(0xfff6df,2.2,.42,.55,-1))
 return s
}
function decode(data,Type=Float32Array){
 const bytes=atob(data),copy=new Uint8Array(bytes.length)
 for(let i=0;i<copy.length;i++)copy[i]=bytes.charCodeAt(i)
 return new Type(copy.buffer)
}
function colorize(geometry,error){
 const values=decode(error),colors=new Float32Array(values.length*3)
 const low=new T.Color(0x117a73),mid=new T.Color(0xf5d766),high=new T.Color(0xbf3d36)
 const color=new T.Color()
 for(let i=0;i<values.length;i++){
  const x=Math.min(2,values[i]/4)
  color.lerpColors(x<1?low:mid,x<1?mid:high,x<1?x:x-1).toArray(colors,3*i)
 }
 geometry.setAttribute('color',new T.BufferAttribute(colors,3))
}
function mesh(points,indices,error){
 const g=new T.BufferGeometry()
 g.setAttribute('position',new T.BufferAttribute(points,3))
 g.setIndex(new T.BufferAttribute(decode(indices,Uint32Array),1))
 g.computeVertexNormals()
 g.applyQuaternion(basis)
 g.computeBoundingBox()
 if(error)colorize(g,error)
 const model=new T.Mesh(g,new T.MeshStandardMaterial({roughness:.65,side:T.DoubleSide}))
 const lines=new T.MeshBasicMaterial({wireframe:true,color:0x001e28,transparent:true,opacity:.26})
 model.add(new T.Mesh(g,lines))
 return model
}
function replace(index,model){
 const previous=models[index]
 if(previous){
  panels[index].remove(previous)
  previous.geometry.dispose()
  previous.traverse(m=>m.material.dispose())
 }
 models[index]=model
 panels[index].add(model)
}
function prepareReference(){
 const r=current(),source=study.meshes[r.source]
 const z=new T.Vector3(...r.normal),y=new T.Vector3(...r.up)
 const x=new T.Vector3().crossVectors(y,z).normalize()
 basis=new T.Quaternion().setFromRotationMatrix(new T.Matrix4().makeBasis(x,y,z)).invert()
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
function framing(){
 const box=new T.Box3()
 for(const model of models)box.union(model.geometry.boundingBox)
 center=box.getCenter(new T.Vector3())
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
function adjust(w,h){
 const rotation=new T.Quaternion().setFromEuler(new T.Euler(pitch,yaw,0,'YXZ'))
 const box=new T.Box3()
 for(const m of models){
  m.position.copy(center).negate().applyQuaternion(rotation)
  m.quaternion.copy(rotation)
  m.updateMatrixWorld()
  box.union(m.geometry.boundingBox.clone().applyMatrix4(m.matrixWorld))
 }
 const extent=box.getSize(new T.Vector3())
 const units=Math.max(extent.x/w,extent.y/h)*1.13/zoom
 Object.assign(camera,{left:-units*w/2,right:units*w/2,top:units*h/2,bottom:-units*h/2})
 camera.updateProjectionMatrix()
 scaleBar(w,units)
}
function scaleBar(w,units){
 const dist=[200,100,50,20,10,5,2,1,.5,.2,.1].find(v=>v/units<w*.27)||.1
 $('bar').style.width=dist/units+'px'
 $('bar').textContent=dist+' mm'
}
function draw(){
 const w=canvas.clientWidth/2,h=canvas.clientHeight
 adjust(w,h)
 renderer.setScissorTest(true)
 panels.forEach((s,i)=>{
  renderer.setScissor(i*w,0,w,h)
  renderer.setViewport(i*w,0,w,h)
  renderer.render(s,camera)
 })
}
function resize(){
 renderer.setSize(canvas.clientWidth,canvas.clientHeight,false)
 draw()
}
function reset(){
 yaw=.19
 pitch=-.05
 zoom=1
 paint()
 resize()
}
function orbit(e){
 if(!drag||e.pointerId!==drag.id)return
 yaw+=(e.clientX-drag.x)*.011
 pitch=Math.min(1.55,Math.max(-1.55,pitch+(e.clientY-drag.y)*.011))
 drag={id:e.pointerId,x:e.clientX,y:e.clientY}
 draw()
}
function magnify(factor){
 zoom=Math.max(.45,Math.min(5,zoom*factor))
 draw()
}
function toggle(id){
 ui[id]=!ui[id]
 $(id).setAttribute('aria-pressed',ui[id])
 paint()
 draw()
}
function connect(){
 canvas.onpointerdown=e=>{canvas.setPointerCapture(e.pointerId);drag={id:e.pointerId,x:e.clientX,y:e.clientY}}
 canvas.onpointermove=orbit
 canvas.onlostpointercapture=()=>drag=null
 canvas.onwheel=e=>{e.preventDefault();magnify(Math.exp(-e.deltaY*.001))}
 $('case').onchange=choose
 $('rule').onchange=()=>{prepareVcp();paint();draw()}
 $('reset').onclick=reset
 $('in').onclick=()=>magnify(1.25)
 $('out').onclick=()=>magnify(.8)
 for(const id of Object.keys(ui))$(id).onclick=()=>toggle(id)
 for(const [i,id] of ['front','side','back'].entries())$(id).onclick=()=>{yaw=i*Math.PI/2;pitch=0;draw()}
 window.onresize=resize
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
connect()
choose()
