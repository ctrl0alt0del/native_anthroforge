import {$,option,esc,num} from './panels.js'
import {openings,sightLine} from './scene.js'

let draft,sources,pickLine
const group=()=>({sources:[]})
const link=()=>({enabled:true,sections:[]})
const empty=()=>({groups:[group(),group()],links:[link()],openings:[]})
const action=(name,text,id='')=>`<button data-edit="${name}" data-id="${id}">${text}</button>`
const field=(path,value,title,step=1)=>`<label>${title}<input type="number" data-field="${path}" value="${Number(value)}" step="${step}"></label>`

export function fillDraft(){
 return draft
}
function members(row,i){
 const name=id=>sources.find(s=>s.id===id)?.name??'Unavailable SCP'
 const selected=row.sources.map((key,j)=>action('drop',esc(name(key))+' ×',j))
 const choices=sources.filter(s=>!row.sources.includes(s.id)).map(s=>option(s.id,s.name))
 return `<div class="members">${selected.join('')}</div>
  <select aria-label="Add SCP to group ${i+1}" data-add="${i}">
  ${option('','Add an SCP…')+choices.join('')}</select>`
}
function cutPlane(row,i){
 if(!row.cut)return action('cut','Clip group')
 const path='groups.'+i+'.cut.',c=row.cut
 const axes=['X','Y','Z'].map(a=>option(a,a,a===c.axis)).join('')
 return `<div class="row"><label>Axis<select data-field="${path}axis">${axes}</select></label>
  <label>Keep<select data-field="${path}above">${option('1','≥',c.above)+option('0','≤',!c.above)}</select></label>
  ${field(path+'at',c.at,'Cut · mm')}</div>${action('cut','Remove cut')}`
}
function contributor(row,i){
 const up=i?action('up','Move up'):''
 const remove=draft.groups.length>2?action('remove','Remove'):''
 return `<div class="fillGroup" data-index="${i}"><div class="fillHead">
 <b>Group ${i+1}</b>${up}${remove}</div>${members(row,i)+cutPlane(row,i)}</div>`
}
function section(row,i,j){
 const path='links.'+i+'.sections.'+j+'.'
 const offset=row.offset.map((x,k)=>field(path+'offset.'+k,x,'XYZ'[k]+' · mm'))
 return `<div class="fillSection"><div class="fillHead"><b>Section ${j+1}</b>
  ${action('deleteSection','Remove',j)}</div><div class="row">
  ${field(path+'position',row.position,'At · 0–1',.05)}
  ${field(path+'width',row.width,'Width ×',.05)}
  ${field(path+'depth',row.depth,'Depth ×',.05)}</div>
  <div class="row">${offset.join('')}</div></div>`
}
function gap(row,i){
 const checked=row.enabled?'checked':''
 const rows=row.sections.map((s,j)=>section(s,i,j)).join('')
 const extra=row.sections.length<4?action('section','Add section'):''
 return `<div class="fillGap" data-index="${i}">
  <label class="check"><input type="checkbox" data-field="links.${i}.enabled" ${checked}>
  Fill between ${i+1} and ${i+2}</label>${row.enabled?rows+extra:''}</div>`
}
function controls(){
 if(!draft)return '<p>Extend the guide before fitting the footprint.</p>'+action('start','Add fill')
 const rows=draft.groups.map((row,i)=>contributor(row,i)+(draft.links[i]?gap(draft.links[i],i):''))
 const extra=draft.groups.length<10?action('group','Add group'):''
 const count=draft.openings.length
 return `<p>Choose SCPs in each group. Clip them in world coordinates to limit the span.</p>
  ${rows.join('')}<div class="row">${extra}<button id="protect">Protect opening</button></div>
  ${count?action('undoGuard','Remove last sight line · '+count):''}
  <div class="sub">Tap an empty gap in the view to keep that sight line clear.</div>
  <div class="row">${action('clear','Clear fill')}${action('preview','Preview fill')}</div>`
}
function addSection(link){
 const last=link.sections.at(-1)?.position||0
 const position=Math.min(.95,Math.round((last+1)*50)/100)
 link.sections.push({position,width:1,depth:1,offset:[0,0,0]})
}
function modify(name,i,j){
 const rows=draft?.groups,links=draft?.links
 if(name==='start')draft=empty()
 if(name==='group'){
  rows.push(group())
  links.push(link())
 }
 if(name==='remove')removeGroup(rows,links,i)
 if(name==='up')[rows[i-1],rows[i]]=[rows[i],rows[i-1]]
 if(name==='drop')rows[i].sources.splice(j,1)
 if(name==='cut')rows[i].cut=rows[i].cut?null:{axis:'X',above:true,at:0}
 if(name==='section')addSection(links[i])
 if(name==='deleteSection')links[i].sections.splice(j,1)
}
function removeGroup(rows,links,i){
 rows.splice(i,1)
 links.splice(Math.max(0,i-1),1)
}
function editField(input){
 const keys=input.dataset.field.split('.'),key=keys.pop()
 const row=keys.reduce((parent,k)=>parent[k],draft)
 if(input.type==='checkbox')row[key]=input.checked
 else if(key==='above')row[key]=input.value==='1'
 else if(key==='axis')row[key]=input.value
 else row[key]=input.valueAsNumber
}
function change({target}){
 if(target.dataset.add&&target.value)draft.groups[Number(target.dataset.add)].sources.push(target.value)
 if(target.dataset.field)editField(target)
 if(target.type!=='number')redraw()
 else $('form').onchange()
}
function clicked(target,preview){
 if(target.id==='protect')return pickLine()
 const name=target.dataset.edit
 if(!name)return
 if(name==='preview')return preview()
 if($('protect')?.classList.contains('active'))pickLine()
 if(name==='undoGuard')draft.openings.pop()
 if(name==='clear')draft=undefined
 modify(name,Number(target.closest('[data-index]')?.dataset.index),Number(target.dataset.id))
 redraw()
 if(name==='clear')preview()
}
export function protect(event){
 if(!draft)return pickLine()
 draft.openings.push(sightLine(event))
 pickLine()
 redraw()
}
function redraw(){
 $('fillBox').innerHTML=controls()
 openings(draft?.openings||[])
 $('form').onchange?.()
}
export function fillControls(current,menu,preview,pick){
 draft=current.fill?structuredClone(current.fill):undefined
 const box=$('fillBox')
 if(!box)return
 pickLine=pick
 sources=menu.fillSources[current.layer].slice().sort((a,b)=>a.name.localeCompare(b.name))
 box.onclick=e=>clicked(e.target,preview)
 box.onchange=change
 box.oninput=e=>{if(e.target.type==='number')change(e)}
 redraw()
 $('layer').addEventListener('change',()=>box.inert=num('layer')!==current.layer)
}
