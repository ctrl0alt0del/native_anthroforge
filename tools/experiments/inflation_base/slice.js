// Cross each triangle directly. A half-open interval handles cuts at vertex heights.
function resetPlane(){
 const bounds=models[0].geometry
 bounds.computeBoundingBox()
 const {min,max}=bounds.boundingBox
 const slider=$('plane')
 slider.min=Math.ceil(min.z*10)/10
 slider.max=Math.floor(max.z*10)/10
 slider.value=$('case').value==='original-FMA34684'?1282.1:(min.z+max.z)/2
}
function cutEdge(lines,p,a,b,z){
 const s=(z-p[a+2])/(p[b+2]-p[a+2])
 lines.push(p[a]+s*(p[b]-p[a]),p[a+1]+s*(p[b+1]-p[a+1]))
}
function contours(p,f,z){
 const lines=[]
 for(let i=0;i<f.length;i+=3){
  const a=3*f[i],b=3*f[i+1],c=3*f[i+2]
  const u=p[a+2]<z,v=p[b+2]<z,w=p[c+2]<z
  if(u!==v)cutEdge(lines,p,a,b,z)
  if(v!==w)cutEdge(lines,p,b,c,z)
  if(w!==u)cutEdge(lines,p,c,a,z)
 }
 return lines
}
function slices(z){
 const target=models[0].geometry
 const f=models[1].geometry.index.array
 const top=models[3].geometry.attributes.position.array.subarray(current.b.length)
 return [
  contours(target.attributes.position.array,target.index.array,z),
  contours(current.a,f,z),contours(current.b,f,z),
  +$('scale').value?contours(top,f,z):[]
 ]
}
function layout(lines,w,h){
 const bounds=new T.Box2()
 const point=new T.Vector2()
 for(const curve of lines)for(let i=0;i<curve.length;i+=2)
  bounds.expandByPoint(point.set(curve[i],curve[i+1]))
 const extent=bounds.getSize(new T.Vector2())
 const scale=.86*Math.min(w/Math.max(1,extent.x),h/Math.max(1,extent.y))
 const center=bounds.getCenter(point)
 return {x:w/2-center.x*scale,y:h/2+center.y*scale,scale}
}
function stroke(ctx,curve,{x,y,scale},color,width){
 ctx.lineWidth=width
 ctx.strokeStyle=color
 ctx.beginPath()
 for(let i=0;i<curve.length;i+=4){
  ctx.moveTo(x+scale*curve[i],y-scale*curve[i+1])
  ctx.lineTo(x+scale*curve[i+2],y-scale*curve[i+3])
 }
 ctx.stroke()
}
function scaleBar(ctx,h,scale){
 const amount=[100,50,20,10,5,2,1,.5,.1].find(v=>v*scale<95)
 ctx.fillStyle='#2b4946'
 ctx.fillRect(5,h-9,scale*amount,2)
 ctx.font='12px system-ui'
 ctx.fillText(amount+' mm',5,h-15)
}
function drawSlice(){
 const z=+$('plane').value, lines=slices(z)
 const c=$('cut'),ratio=Math.min(devicePixelRatio,2)
 const w=c.clientWidth,h=c.clientHeight
 c.width=w*ratio
 c.height=h*ratio
 const ctx=c.getContext('2d')
 ctx.scale(ratio,ratio)
 ctx.lineCap='round'
 const view=layout(lines,w,h)
 const colors=['#cc7458','#646d79','#007967','#2258a1']
 lines.forEach((curve,i)=>stroke(ctx,curve,view,colors[i],i===0?6:2))
 scaleBar(ctx,h,view.scale)
 $('mm').textContent=z.toFixed(1)+' mm'
}
