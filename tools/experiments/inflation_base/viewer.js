const T=exports, $=id=>document.getElementById(id), canvas=$('screen')
const renderer=new T.WebGLRenderer({canvas,antialias:true,alpha:false})
renderer.setPixelRatio(Math.min(devicePixelRatio,2))
renderer.setClearColor(0xe9efec)
const eye=new T.OrthographicCamera(-1,1,1,-1,0.05,8000)
let current, models, box, axis, size, drag
let yaw=0,pitch=0,zoom=1,mode='shape'
const colors=[0xb76049,0x8a929c,0x24887f,0x4072a8]
function arrayOf(s,indices=false){
 const bytes=Uint8Array.from(atob(s),ch=>ch.charCodeAt(0))
 return indices?new Uint32Array(bytes.buffer):new Float32Array(bytes.buffer)
}
function mesh(vertices,faces,color){
 const geometry=new T.BufferGeometry()
 geometry.setAttribute('position',new T.BufferAttribute(vertices,3))
 geometry.setIndex(new T.BufferAttribute(faces,1))
 geometry.computeVertexNormals()
 const material=new T.MeshStandardMaterial({color,roughness:.83,side:T.DoubleSide})
 const object=new T.Mesh(geometry,material)
 const wire=new T.MeshBasicMaterial({wireframe:true,color:0x09282e,transparent:true,opacity:.24})
 object.add(new T.Mesh(geometry,wire))
 return object
}
function inflate(){
 const amount=Number($('scale').value)/100
 $('value').textContent=Math.round(100*amount)+'%'
 const pos=models[3].geometry.attributes.position
 const n=current.b.length
 for(let i=0;i<n;i++)pos.array[n+i]=current.b[i]+amount*current.delta[i]
 pos.needsUpdate=true
 models[3].geometry.computeVertexNormals()
 models[3].geometry.computeBoundingSphere()
 render()
}
function correspondences(a,b){
 const lines=[]
 for(let i=0;i<a.length;i+=3*Math.max(1,Math.floor(a.length/300))){
  lines.push(...a.slice(i,i+3),...b.slice(i,i+3))
 }
 const geo=new T.BufferGeometry().setAttribute('position',new T.Float32BufferAttribute(lines,3))
 return new T.LineSegments(geo,new T.LineBasicMaterial({color:0x8b5c28,transparent:true,opacity:.68}))
}
function makeModels(r){
 const a=arrayOf(r.a), b=arrayOf(r.b), delta=arrayOf(r.delta)
 const f=arrayOf(r.f,true)
 current={a,b,delta}
 const doubled=new Float32Array(2*b.length)
 doubled.set(b)
 return [mesh(arrayOf(r.p),arrayOf(r.g,true),colors[0]),mesh(a,f,colors[1]),
   mesh(b,f,colors[2]),mesh(doubled,arrayOf(r.shell,true),colors[3]),correspondences(a,b)]
}
function switchCase(){
 if(models)for(const o of models)o.traverse(m=>{m.geometry.dispose();m.material.dispose()})
 const r=cases[$('case').value]
 models=makeModels(r)
 box=new T.Box3().setFromObject(models[0]).union(new T.Box3().setFromObject(models[1]))
 axis=new T.Vector3(...r.axis).normalize()
 size=box.getSize(new T.Vector3()).length()
 eye.up.set(0,0,1)
 describe(r)
 reset()
}
function describe(r){
 const values=[['Corresponding vertices',r.vertices],['Shared triangles',r.faces],['Measured rays',r.hit+'%'],
   ['Base error · p95',r.base+' mm'],['Shell error · p95',r.error+' mm'],['Self-intersections',r.crossings]]
 $('stats').innerHTML=values.map(([k,v])=>'<div>'+k+'<strong>'+v+'</strong></div>').join('')
 const status=r.review?'Review required. Multiple layers are joined across this back muscle. ':''
 $('desc').textContent=status+'At full inflation the same outer surface paired with the guide footprint instead of the fitted base gives '+r.fixed+' mm shell error at p95. '+r.multiple+' rays span a gap over 1 mm.'
}
const views={shape:[0,3],match:[1,2],depth:[2,3]}
const names=['Reference mesh','A · Guide footprint','B · Inflation base','C · Inflated shell']
function reset(){
 yaw=.25
 pitch=.05
 zoom=1
 resetPlane()
 $('scale').value='100'
 inflate()
}
function camera(w,h){
 const center=box.getCenter(new T.Vector3())
 const right=new T.Vector3().crossVectors(axis,eye.up).normalize()
 const d=axis.clone().applyAxisAngle(right,pitch).applyAxisAngle(eye.up,yaw)
 const half=size*.54/zoom
 eye.top=half*Math.max(1,h/w)
 eye.right=eye.top*w/h
 eye.bottom=-eye.top
 eye.left=-eye.right
 eye.position.copy(center).addScaledVector(d,size*2)
 eye.lookAt(center)
 eye.updateProjectionMatrix()
}
function panel(id,side,w,h){
 const show=id===3&&+$('scale').value===0?2:id
 const scene=new T.Scene()
 const sun=new T.DirectionalLight(0xfff9e9,2.1)
 sun.position.set(-.6,.65,1).applyQuaternion(eye.quaternion)
 scene.add(sun,new T.HemisphereLight(0xffffff,0xc4d6e7,1.8),models[show])
 models[show].children[0].visible=$('mesh').checked
 if($('links').checked)scene.add(models[4])
 renderer.setViewport(side*w,0,w,h)
 renderer.setScissor(side*w,0,w,h)
 renderer.render(scene,eye)
 $(side?'right':'left').textContent=id!==show?'B · Zero inflation':names[id]
}
function render(){
 document.body.classList.toggle('slice',mode==='slice')
 $('sliceTools').hidden=mode!=='slice'
 for(const id of [...Object.keys(views),'slice'])$(id).setAttribute('aria-pressed',id===mode)
 if(mode==='slice')return drawSlice()
 const w=canvas.clientWidth/2,h=canvas.clientHeight
 renderer.setSize(2*w,h,false)
 renderer.setScissorTest(true)
 camera(w,h)
 views[mode].forEach((obj,i)=>panel(obj,i,w,h))
}
function orbit(e){
 if(!drag)return
 yaw-=(e.clientX-drag.x)*.012
 pitch=Math.max(-1.4,Math.min(1.4,pitch+(e.clientY-drag.y)*.012))
 drag={x:e.clientX,y:e.clientY}
 render()
}
function resize(factor){
 zoom=Math.min(4,Math.max(.4,zoom*factor))
 render()
}
function connect(){
 canvas.onpointerdown=e=>{drag={x:e.clientX,y:e.clientY};canvas.setPointerCapture(e.pointerId)}
 canvas.onpointermove=orbit
 canvas.onlostpointercapture=()=>drag=null
 canvas.onwheel=e=>{e.preventDefault();resize(Math.exp(-e.deltaY*.001))}
 window.onresize=render
 $('case').onchange=switchCase
 $('scale').oninput=inflate
 $('reset').onclick=reset
 $('in').onclick=()=>resize(1.2)
 $('out').onclick=()=>resize(1/1.2)
 $('mesh').onchange=$('links').onchange=render
}
for(const key in cases)$('case').add(new Option(cases[key].name,key))
for(const id of [...Object.keys(views),'slice'])$(id).onclick=()=>{mode=id;render()}
$('plane').oninput=drawSlice
for(const [i,id] of ['front','side','back'].entries())$(id).onclick=()=>{yaw=i*Math.PI/2;pitch=0;render()}
if(cases['original-FMA34684'])$('case').value='original-FMA34684'
connect()
switchCase()
