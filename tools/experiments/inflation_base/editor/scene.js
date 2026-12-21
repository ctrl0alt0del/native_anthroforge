import * as T from 'three'
import {OrbitControls} from '/OrbitControls.js'

const el=id=>document.getElementById(id)
const view=el('canvas'), renderer=new T.WebGLRenderer({canvas:view,antialias:true,alpha:true})
renderer.setPixelRatio(Math.min(devicePixelRatio,2))
const scene=new T.Scene(), camera=new T.OrthographicCamera(-1,1,1,-1,.05,50000)
camera.up.set(0,0,1)
const orbit=new OrbitControls(camera,view)
const colors={reference:'#ce6b52',rigid:'#986734',guide:'#8299a1',foot:'#1570ac',base:'#9770ba',
 surface:'#129b87',first:'#ab669a',final:'#3b77c6',graph:'#f2b238',region:'#168ab0'}
const labels={reference:'Reference',rigid:'Before docking',guide:'Guide',foot:'Footprint',base:'Base B',surface:'VCP',
 first:'Before clearance',final:'Next guide',graph:'MCS',region:'Region'}
Object.assign(colors,{originalGuide:'#728392',bridge:'#c38525'})
Object.assign(labels,{originalGuide:'Original guide',bridge:'Fill'})
const objects=new Map()
const pointer=new T.Vector2(),ray=new T.Raycaster()
let stage,span=175,stored,marker,split=false
let editedTop,spot,regionTarget,guards
const vec=()=>new T.Vector3()
function half(id,x,w,h){
 const mesh=objects.get(id),material=mesh.material
 const {transparent,opacity,depthWrite}=material
 Object.assign(material,{transparent:false,opacity:1,depthWrite:true})
 for(const obj of objects.values())obj.visible=obj===mesh
 renderer.setViewport(x,0,w,h)
 renderer.setScissor(x,0,w,h)
 renderer.render(scene,camera)
 Object.assign(material,{transparent,opacity,depthWrite})
}
function draw(){
 if(!split){
  renderer.render(scene,camera)
  if(stage===3)drawOverlay?.()
  return
 }
 splitView()
}
function splitView(){
 const w=view.clientWidth,h=view.clientHeight
 const prior=new Map([...objects].map(([id,obj])=>[id,obj.visible]))
 renderer.setScissorTest(true)
 half('reference',0,w/2,h)
 half('surface',w/2,w/2,h)
 renderer.setScissorTest(false)
 renderer.setViewport(0,0,w,h)
 for(const [id,obj] of objects)obj.visible=prior.get(id)
}
function compare(enabled){
 split=enabled
 el('layers').hidden=split
 el('captions').hidden=!split
 el('compare').textContent=split?'Overlay':'Compare'
 el('compare').setAttribute('aria-pressed',String(split))
 resize()
}
export const unpack=(value,type=Float32Array)=>new type(Uint8Array.from(atob(value),c=>c.charCodeAt(0)).buffer)
function resize(){
 const w=view.clientWidth,h=view.clientHeight,ratio=w/h/(split?2:1)
 const height=span/Math.min(ratio,1)
 Object.assign(camera,{left:-height*ratio/2,right:height*ratio/2,top:height/2,bottom:-height/2})
 camera.updateProjectionMatrix()
 renderer.setSize(w,h,false)
 draw()
}
function light(color,intensity,position){
 const sun=new T.DirectionalLight(color,intensity)
 sun.position.set(...position)
 camera.add(sun)
}
function geometry(data){
 const g=new T.BufferGeometry()
 g.setAttribute('position',new T.BufferAttribute(unpack(data.v),3))
 g.setIndex(new T.BufferAttribute(unpack(data.f,Uint32Array),1))
 g.computeVertexNormals()
 g.computeBoundingBox()
 return g
}
function opacity(id){
 if(id==='originalGuide')return .28
 if(id==='bridge')return .78
 if(id==='rigid')return .35
 if(id==='guide')return stage===2?.48:.22
 if(id==='reference'&&stage>2)return .28
 if(id==='base'&&stage>4)return .55
 if(id==='final')return .65
 return 1
}
function make(id,data){
 const alpha=opacity(id)
 const material=new T.MeshStandardMaterial({color:colors[id],roughness:.64,
  side:T.DoubleSide,transparent:alpha<1,opacity:alpha,depthWrite:alpha===1})
 const mesh=new T.Mesh(geometry(data),material)
 mesh.renderOrder=id==='guide'?1:2
 if(id==='foot'||id==='region')material.polygonOffset=true
 return mesh
}
function graph(data){
 const g=new T.Group(),pts=[]
 const nodes=data.nodes.map(p=>vec().fromArray(p))
 for(const path of data.lines){
  for(let i=1;i<path.length;i++)pts.push(nodes[path[i-1]],nodes[path[i]])
 }
 const lines=new T.LineSegments(new T.BufferGeometry().setFromPoints(pts),
  new T.LineBasicMaterial({color:'#4d3725',transparent:true,depthTest:false}))
 lines.renderOrder=8
 g.add(lines)
 nodes.forEach((p,i)=>g.add(dot(p,i,1.9,colors.graph)))
 return g
}
function dot(p,index,r,color){
 const mat=new T.MeshBasicMaterial({color,depthTest:false,transparent:true})
 const obj=new T.Mesh(new T.SphereGeometry(r,16,10),mat)
 obj.position.copy(p)
 obj.userData.index=index
 obj.renderOrder=9
 return obj
}
function toggle(id,on){
 const obj=objects.get(id)
 if(!obj)return
 obj.visible=on
 el('show-'+id)?.setAttribute('aria-pressed',String(on))
 draw()
}
function add(id,obj,visible){
 scene.add(obj)
 objects.set(id,obj)
 const button=document.createElement('button')
 const icon=document.createElement('i')
 icon.style.background=colors[id]
 button.id='show-'+id
 button.append(icon,labels[id])
 button.onclick=()=>toggle(id,!obj.visible)
 el('layers').append(button)
 obj.visible=visible
 button.setAttribute('aria-pressed',String(visible))
}
function dispose(obj){
 if(!obj)return
 scene.remove(obj)
 obj.traverse(node=>{
  node.geometry?.dispose()
  node.material?.dispose()
 })
}
function clear(){
 dispose(guards)
 guards=null
 spot=regionTarget=null
 for(const obj of objects.values())dispose(obj)
 objects.clear()
 dispose(marker)
 marker=null
 el('layers').replaceChildren()
}
export function region(index){
 const data=stored.meshes['region'+index]
 dispose(objects.get('region'))
 objects.delete('region')
 el('show-region')?.remove()
 if(data)add('region',make('region',data),true)
 draw()
}
function normalOf(mesh){
 const attr=mesh.geometry.attributes.normal
 const dir=vec()
 for(let i=0;i<attr.count;i++)dir.add(vec().fromBufferAttribute(attr,i))
 return dir.normalize()
}
function direction(whole){
 const axis=stored.outline?.axis||stored.projection?.axis
 if(axis&&!whole)return vec().fromArray(axis).normalize()
 const ref=objects.get('foot')||objects.get('region')
 if(ref&&!whole)return normalOf(ref).add(vec().set(.1,-.22,.04)).normalize()
 if(whole)return vec().set(.04,-1,.03).normalize()
 const box=(objects.get('reference')||objects.get('surface')).geometry.boundingBox
 const size=box.getSize(vec())
 if(size.x<size.y)return vec().set(box.getCenter(vec()).x<0?-1:1,-.35,.15).normalize()
 return vec().set(.18,-1,.18).normalize()
}
function aim(mode){
 const whole=mode==='whole'
 const ids=whole?['guide','reference']:['reference','foot','base','surface']
 const box=new T.Box3()
 for(const id of ids)if(objects.has(id))box.union(objects.get(id).geometry.boundingBox)
 if(box.isEmpty())return
 const dir=mode==='side'?vec().set(-1,0,.05).normalize():direction(whole)
 orbit.target.copy(box.getCenter(vec()))
 camera.position.copy(orbit.target).addScaledVector(dir,8000)
 camera.zoom=1
 span=box.getSize(vec()).length()*(innerWidth<760?1.6:1.32)
 orbit.update()
 resize()
}
function visible(id){
 if(id==='bridge')return stage===2
 if(id==='guide')return stage<5
 if(id==='reference')return stage<=4
 if(id==='base')return stage===4
 return id==='surface'||id==='final'
}
function comparisonMode(data){
 editedTop=null
 el('neutralView').hidden=!data.neutralTop
 el('neutralView').setAttribute('aria-pressed','false')
 const canCompare=!!(data.meshes.reference&&data.meshes.surface)
 el('compare').hidden=!canCompare
 if(split&&(!canCompare||data.stage===7))compare(false)
}
function meshLayers(data,prior){
 labels.guide=data.fill?'Filled guide':'Guide'
 labels.first=data.fill?'Before repair':'Before clearance'
 for(const [id,item] of Object.entries(data.meshes)){
  if(!id.startsWith('region'))add(id,make(id,item),prior.get(id)??visible(id))
 }
 if(stage===3)region(data.reviews.findIndex(r=>!r.error))
 if(data.nodes)add('graph',graph(data),prior.get('graph')??(stage===2))
}
export function show(data,refocus){
 const prior=refocus?new Map():new Map([...objects].map(([id,obj])=>[id,obj.visible]))
 comparisonMode(data)
 clear()
 stored=data
 stage=data.stage
 meshLayers(data,prior)
 el('whole').disabled=!objects.has('guide')
 if(refocus)aim('fit')
 draw()
}
export function piece(index){
 const mesh=objects.get('reference'),g=mesh.geometry
 const faces=unpack(stored.meshes.reference.f,Uint32Array)
 const labels=unpack(stored.labels,Uint32Array)
 const chosen=faces.filter((_,i)=>labels[Math.floor(i/3)]===index)
 g.setIndex(new T.BufferAttribute(chosen,1))
 g.computeVertexNormals()
 g.boundingBox.makeEmpty()
 for(const id of chosen)g.boundingBox.expandByPoint(vec().fromBufferAttribute(g.attributes.position,id))
 aim('fit')
}
function paintTop(vertices){
 const g=objects.get('surface').geometry
 const pos=g.attributes.position
 pos.array.set(vertices,pos.count*3-vertices.length)
 if(regionTarget)updateMarker()
 pos.needsUpdate=true
 g.computeVertexNormals()
 g.computeBoundingBox()
 g.computeBoundingSphere()
 draw()
}
export function neutralView(enabled){
 const button=el('neutralView')
 button.setAttribute('aria-pressed',String(enabled))
 if(spot)spot.visible=!enabled
 if(enabled)return paintTop(unpack(stored.neutralTop))
 if(!stored.neutralTop)return
 if(!editedTop){
  const shell=unpack(stored.meshes.surface.v)
  editedTop=shell.subarray(shell.length/2)
 }
 paintTop(editedTop)
}
export function tentative(vertices){
 editedTop=vertices
 if(el('neutralView').getAttribute('aria-pressed')!=='true')paintTop(vertices)
}
function centerLine(mesh,center){
 const station=unpack(stored.station)
 const edges=mesh.geometry.index.array
 const pos=mesh.geometry.attributes.position
 const points=[]
 for(let f=0;f<edges.length;f+=3){
  if(edges[f]<station.length||edges[f+1]<station.length||edges[f+2]<station.length)continue
  for(let j=0;j<3;j++)linePoint(points,station,pos,edges[f+j],edges[f+(j+1)%3],center)
 }
 const material=new T.LineBasicMaterial({color:'#ffb538',transparent:true,depthTest:false})
 const line=new T.LineSegments(new T.BufferGeometry().setFromPoints(points),material)
 line.renderOrder=9
 return line
}
function linePoint(points,s,pos,i,j,center){
 const a=s[i-s.length],b=s[j-s.length]
 if((a<center)===(b<center))return
 const start=vec().fromBufferAttribute(pos,i)
 points.push(start.lerp(vec().fromBufferAttribute(pos,j),(center-a)/(b-a)))
}
function updateMarker(){
 const obj=objects.get('surface')
 spot?.removeFromParent()
 dispose(spot)
 spot=null
 if(!regionTarget)return
 const pos=obj.geometry.attributes.position
 const i=regionTarget.index+pos.count/2
 spot=regionTarget.index==null?centerLine(obj,regionTarget.center):
  dot(vec().fromBufferAttribute(pos,i),i,Math.max(1.5,scale()*5),'#ffb538')
 spot.visible=el('neutralView').getAttribute('aria-pressed')!=='true'
 obj.add(spot)
}
export function showRegion(row){
 regionTarget=row
 updateMarker()
 draw()
}
export function startSpot(){
 if(split)compare(false)
 neutralView(false)
 toggle('surface',true)
}
export function faceVertex(e,id){
 const picked=hit(e,id)
 if(!picked)return
 const {a,b,c}=picked.face
 const pos=picked.object.geometry.attributes.position
 const offset=id==='surface'?pos.count/2:0
 if(Math.min(a,b,c)<offset)return
 const dist=i=>picked.point.distanceToSquared(vec().fromBufferAttribute(pos,i))
 return [a,b,c].sort((i,j)=>dist(i)-dist(j))[0]-offset
}
export function viewAxis(){
 return camera.position.clone().sub(orbit.target).normalize().toArray()
}
function aimRay(e){
 const r=view.getBoundingClientRect()
 pointer.set((e.clientX-r.left)/r.width*2-1,1-(e.clientY-r.top)/r.height*2)
 ray.setFromCamera(pointer,camera)
}
export function sightLine(e){
 aimRay(e)
 return [ray.ray.origin.toArray(),ray.ray.at(16000,vec()).toArray()]
}
export function openings(lines){
 dispose(guards)
 guards=new T.Group()
 for(const [a,b] of lines){
  const points=[vec().fromArray(a),vec().fromArray(b)]
  const segment=new T.BufferGeometry().setFromPoints(points)
  const style=new T.LineBasicMaterial({color:'#ae3365',transparent:true,opacity:.7})
  guards.add(new T.Line(segment,style))
  guards.add(dot(points[0].clone().lerp(points[1],.5),0,2.5,'#ae3365'))
 }
 scene.add(guards)
 draw()
}
export function hit(e,id){
 const obj=objects.get(id)
 if(!obj?.visible)return
 aimRay(e)
 return ray.intersectObject(obj,false)[0]
}
export function mark(index){
 dispose(marker)
 marker=null
 if(index!=null){
  const pos=objects.get('base').geometry.attributes.position
  marker=dot(vec().fromBufferAttribute(pos,index),index,2.2,'#ffc03d')
  scene.add(marker)
 }
 draw()
}
function focusRim([a,b,c],size){
 const axis=a.sub(b).cross(c.sub(b)).normalize()
 if(axis.lengthSq()===0)axis.copy(camera.position).sub(orbit.target).normalize()
 if(axis.dot(camera.position.clone().sub(orbit.target))<0)axis.negate()
 orbit.target.copy(b)
 camera.position.copy(b).addScaledVector(axis,8000)
 camera.zoom=1
 span=size*3.8
 orbit.update()
 resize()
}
export function inspectRim(row,focus){
 const pos=objects.get('base').geometry.attributes.position
 const points=row.ids.map(i=>vec().fromBufferAttribute(pos,i))
 const original=row.original.map(v=>vec().fromArray(v))
 const size=Math.max(...original.map(p=>p.distanceTo(original[1])),row.shift)
 const line=new T.LineBasicMaterial({color:'#20383a',depthTest:false,transparent:true})
 dispose(marker)
 marker=new T.Line(new T.BufferGeometry().setFromPoints(points),line)
 marker.add(dot(points[1],row.ids[1],size*.047,row.kind==='miss'?'#ffac34':'#57beff'))
 scene.add(marker)
 toggle('base',true)
 if(focus)focusRim(original,size)
}
let drawOverlay
export function overlay(fn){drawOverlay=fn}
export function screenPoint(point){
 const p=vec().fromArray(point).project(camera)
 return [(1+p.x)*view.clientWidth/2,(1-p.y)*view.clientHeight/2]
}
export function planePoint(x,y,point){
 const depth=vec().fromArray(point).project(camera).z
 return vec().set(x*2/view.clientWidth-1,1-y*2/view.clientHeight,depth).unproject(camera).toArray()
}
export function inspectPatch(center,axis,size){
 orbit.target.fromArray(center)
 camera.position.copy(orbit.target).addScaledVector(vec().fromArray(axis).normalize(),8000)
 camera.zoom=1
 span=size
 orbit.update()
 resize()
}
export function dragMode(on){orbit.enabled=!on}
export function scale(){return (camera.top-camera.bottom)/(camera.zoom*view.clientHeight)}
function init(){
 scene.add(camera,new T.HemisphereLight(0xfffffe,0xc1d9e1,1.4))
 light(0xfff3e7,2.35,[-3,4,4])
 light(0xe2fdff,1.2,[3,1,-2])
 orbit.addEventListener('change',draw)
 el('compare').onclick=()=>compare(!split)
 el('neutralView').onclick=()=>neutralView(el('neutralView').getAttribute('aria-pressed')!=='true')
 for(const id of ['fit','whole','side'])el(id).onclick=()=>aim(id)
 new ResizeObserver(resize).observe(view)
}
init()
