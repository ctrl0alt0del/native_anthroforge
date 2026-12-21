export const $=id=>document.getElementById(id)
export const value=id=>$(id).value
export const num=id=>Number(value(id))
export const esc=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
export const option=(id,label,selected=false)=>`<option value="${esc(id)}" ${selected?'selected':''}>${esc(label)}</option>`
const button=(id,label)=>`<button class="wide" id="${id}">${label}</button>`
const sub=text=>`<div class="sub">${text}</div>`
const note=(text,warn=false)=>`<div class="note ${warn?'warn':''}">${text}</div>`
const disclosure=(name,content)=>`<details><summary>${name}</summary>${content}</details>`
const select=(name,id,options)=>`<label>${name}<select id="${id}">${options}</select></label>`
const check=(id,name,checked)=>`<label class="check"><input type="checkbox" id="${id}" ${checked?'checked':''}>${name}</label>`
const fmt=n=>Number(n).toLocaleString('en-US')
const mm=n=>Number(n).toFixed(2)+' mm'
const label=name=>name.replaceAll('_',' ').toLowerCase().replace(/\b\w/g,c=>c.toUpperCase())
function stats(rows){
 return '<div class="metrics">'+rows.map(([title,text])=>`<div>${title}<b>${esc(text)}</b></div>`).join('')+'</div>'
}
function range(name,id,min,max,step,x){
 x=Number(x)
 return `<label>${name}<output id="${id}Val">${x}</output><input id="${id}" type="range" min="${min}" max="${max}" step="${step}" value="${x}"></label>`
}
function xyz(id,vec=[0,0,0],keys='XYZ'){
 const fields=Array.from(keys,(k,i)=>`<label>${k}<input id="${id+i}" type="number" step="0.5" value="${Number(vec[i]).toFixed(2)}"></label>`)
 return '<div class="row">'+fields.join('')+'</div>'
}
export function catalogue(menu,id,filter=''){
 const keys=['FMA34682','FMA32547','FMA13398','FMA13377','FMA13336','FMA79979','FMA13375','FMA22354']
 const items=menu.library.filter(r=>(r.name+' '+r.id+' '+r.region).toLowerCase().includes(filter.toLowerCase()))
 const weight=r=>keys.includes(r.id)?keys.indexOf(r.id):99
 items.sort((a,b)=>weight(a)-weight(b)||a.name.localeCompare(b.name))
 const hint=items.length?'Choose a matching mesh':'No matching meshes'
 const prompt=filter?option('',hint,true):''
 return prompt+items.map(r=>option(r.id,r.name+' · '+r.id,!filter&&id===r.id)).join('')
}
function layers(menu,selected){
 return select('Guide checkpoint','layer',menu.layers.map((s,i)=>option(i,'G'+i+' · '+s,i===selected)).join(''))
}
function poseMode(s){
 const current=s.pose?.mode??(s.info.pose?'atlas':'file')
 const preset=s.info.pose?option('atlas','Study pose · mapped from atlas',current==='atlas')+
  option('atlasDock','Study pose + MCS docking',current==='atlasDock'):''
 return select('Placement','mode',preset+option('file','Keep file coordinates',current==='file')+
  option('dock','File coordinates + MCS docking',current==='dock'))
}
function upload(){
 const unit=select('Units','units',option('mm','Millimetres')+option('cm','Centimetres')+option('m','Metres'))
 return disclosure('Import your own mesh',unit+check('yup','Y axis points up',false)+
  '<input aria-label="Local mesh" id="file" type="file" accept=".obj,.stl,.ply">'+
  sub('OBJ, STL or PLY · 64 MiB maximum. Files are processed on this PC using a temporary copy.'))
}
function selectMesh(s,menu){
 const library='<input id="find" type="search" placeholder="Search '+menu.library.length+' anatomical meshes" aria-label="Search atlas">'
 const file=s.info.id?'':option('','Uploaded · '+s.info.name,true)
 const items=select('BodyParts3D · '+menu.library.length+' sources','library',file+catalogue(menu,s.info.id))
 const match=s.info.matched?note('Exact atlas match · '+esc(s.info.id)):''
 const parts=s.parts.map((n,i)=>option(i,'Piece '+(i+1)+' · '+fmt(n)+' faces')).join('')
 return library+items+match+upload()+select('Component to reconstruct','part',parts)+
  sub(fmt(s.parts.length)+' pieces found · '+s.removed+' faces removed. The view shows the selected piece.')+
  check('repair','Allow repair of open surfaces',false)+layers(menu,s.info.layer)+poseMode(s)+
  sub(s.info.pose?'Study pose is specific to this atlas and project.':'No study pose. Adjust placement in the next step.')
}
function fillPanel(s,menu){
 if(!menu.fillSources)return ''
 const result=s.fill?note('Filled guide · +'+s.addedMl+' mL · skeletal check passed'):''
 const projection='<div class="row">'+button('cameraAxis','Use view')+button('project','Project footprint')+'</div>'
 const choice=check('directional','Use projection for Find footprint',!!s.projection)
 return result+disclosure('Fill Region','<div id="fillBox"></div>')+
  disclosure('Directional footprint',sub('For a sheet spanning a gap, aim at its outer surface. The largest projected patch must be a disk.')+
   choice+xyz('axis',s.projection?.axis??[0,1,0])+range('Reach · mm','reach',1,150,1,s.projection?.reach??60)+projection)
}
function placement(s,menu){
 const p=s.pose
 const saved=!s.fill&&s.part===0&&s.info.saved===s.layer?button('saved','Use saved project footprint'):''
 const nodes=s.nodes.map((_,i)=>option(i,'MCS control '+(i+1))).join('')
 const pin=select('Control point','node',nodes)+button('pickNode','Pick its position on the guide')+button('resetNodes','Reset adjustments')
 return stats([['MCS controls',s.nodes.length],['Holes filled',s.filled]])+
  (s.drift?sub('Docking displacement p95 · '+mm(s.drift)+'. Toggle Before docking to compare.'):'')+
  layers(menu,s.layer)+poseMode(s)+fillPanel(s,menu)+saved+
  (menu.faceTools?button('manual','Paint a footprint from scratch'):'')+
  button('pinMesh','Move mesh center to a guide point')+'<h3>Position offset · mm</h3>'+xyz('move',p.offset)+
  disclosure('Rotation and scale','<h3>Rotation · degrees</h3>'+xyz('angle',p.angles)+range('Scale','scale',.1,3,.01,p.scale??1))+
  disclosure('Adjust an MCS control',pin)+button('apply','Update placement')
}
function projected(s){
 return note('Projected footprint · '+s.reviews[0].area+' cm²')+
  sub(esc(s.reviews[0].warnings.join(' '))+' Return to Placement to adjust the projection.')+
  check('soften','Smooth projected base samples',s.soften??true)
}
function facePanel(s){
 const count=s.meshes.region0?.faces||0
 const tool=(id,name)=>'<button id="'+id+'" aria-pressed="false">'+name+'</button>'
 const status=esc(s.paintInfo||s.reviews[0].warnings.join(' '))
 return '<div class="paintHeader"><b>'+fmt(count)+' faces</b><span>'+s.reviews[0].area+' cm²</span></div>'+
  '<div class="row" id="paintTools">'+tool('paintAdd','Add brush')+tool('paintErase','Erase brush')+
  tool('paintClose','Close notch')+'</div><div id="paintHelp" class="sub"></div>'+
  '<div id="paintSize">'+range('Brush radius · mm','paintRadius',.5,35,.5,s.radius??6)+'</div>'+
  (status?note(status):'')+check('soften','Smooth projected base samples',s.soften??true)+
  (s.seedHandles?check('reuseHandles','Keep example handles on retained vertices',s.reuse??true):'')+
  '<div id="paintExample"></div>'
}
function regions(s,menu){
 if(s.editable)return facePanel(s)
 const snap=menu.faceTools?button('snap','Edit guide faces')+
  sub('Snaps this outline to whole guide faces. Undo restores the precise boundary.'):''
 return automatic(s)+snap
}
function automatic(s){
 if(s.outline.axis)return projected(s)
 if(s.outline.saved)return note('Saved project footprint on G'+s.layer+' · '+s.reviews[0].area+' cm²')+
  sub('This is the existing membrane. Return to Placement and choose Find footprint to edit an automatic outline.')
 const rows=s.reviews.map((r,i)=>option(i,'Region '+(i+1)+' · '+r.area+' cm²'+(r.error?' · unavailable':'')))
 const warnings=s.reviews.flatMap(r=>[r.error,...r.warnings]).filter(Boolean)
 const tools='<div class="row"><button id="add">Include</button><button id="remove">Exclude</button><button id="tip">Keep tip</button></div>'
 return select('Region to fit','region',rows.join(''))+
  (warnings.length?note(esc(warnings.join(' ')),true):'')+
  select('Outline smoothing','level',['Light','Balanced','Strong'].map(v=>option(v,v,v===s.outline.level)).join(''))+
  '<h3>Correct on the guide</h3>'+tools+range('Brush radius · mm','brush',2,50,1,12)+
  sub('Select an action and tap the guide. The outline is recalculated after each mark.')+
  button('apply','Refresh outline')+button('resetMarks','Clear marks')
}
function rays(s){
 const r=s.rays
 return stats([['Measured rays',r.seen+' / '+r.total],['Multiple intervals',r.multiple]])+
  (r.gaps?note(r.gaps+' rays cross gaps above 1 mm. Inspect the fitted shape.',true):'')
}
function rimChange(row,i){
 const name=row.kind==='miss'?'Missed ray':'Layer jump'
 const angle=q=>q.turn.toFixed(1)+'°'
 const turns=angle(row.before)+' → '+angle(row.after)
 return `<button class="rimChange" data-rim="${i}" aria-pressed="false">
  <span>${name}</span><b>${turns}</b><span aria-hidden="true">⌖</span></button>`
}
function rimReview(s){
 if(!s.rimReview)return sub('This session predates rim correction. Use the launcher to open the current editor.')
 const {changes,counts}=s.rimReview
 const n=changes.length
 const checked=(counts.miss||0)+(counts.jump||0)
 if(!n)return sub(checked?'Rim unchanged. No candidate passed all checks.':'No isolated rim defects detected.')
 const toggle=check('repairRim','Correct sharp rim turns',s.elevation.repairRim)
 const help='Select a turn to zoom in. Toggle correction to compare at the same angle.'
 return '<div class="rimReview">'+toggle+changes.map(rimChange).join('')+
  '<div class="sub" id="rimInfo">'+help+'</div></div>'
}
function base(s){
 const level=s.elevation.smooth
 const smooth=select('Interior smoothing','smooth',[0,.5,1,2].map(v=>option(v,v?v+'× edge length':'Off',level===v)).join(''))
 return rays(s)+rimReview(s)+sub('Max rim shift from raw fit · '+mm(s.rimShift))+smooth+button('pickHandle','Place an elevation handle')+
  '<div id="handles"></div>'+button('apply','Update base')+
  check('reduce','Use checked reduction to score presets',s.elevation.reduce!==false)+
  sub('Clear this option to fit at full resolution. Shape error is always measured against the original.')
}
export function handleForm(handles,index,unlock){
 if(!handles.length)return ''
 const opts=handles.map((h,i)=>option(i,'Handle '+(i+1)+' · vertex '+h.index,i===index))
 const h=handles[index]
 return select('Edit elevation','handle',opts)+range('Radius · mm','radius',2,100,1,h.radius)+
  check('unlock','Unlock tangent movement',unlock)+xyz('lift',h.delta,'UVN')+
  sub('Wheel over the viewport to adjust normal N. Unlock to drag along U and V. Numeric values are in mm.')+
  button('drop','Remove handle')
}
function results(s){
 const m=s.metrics
 const values=[['Peak height',mm(m.peak)],['Sharp edges',m.sharp]]
 if('p95' in m)values.push(['Shell p95',mm(m.p95)],['Volume vs mesh',m.volume+'%'])
 if('rigid' in m)values.push(['Before docking p95',mm(m.rigid)])
 if(s.stage===6&&m.shellMl!=null)values.splice(1,1,['Shell volume',m.shellMl+' mL'])
 return stats(values)
}
function profiles(s){
 const sorted=Object.entries(s.bank.options).sort((a,b)=>a[1].p95-b[1].p95)
 return sorted.map(([k,r])=>{
  const name=label(r.model)+' '+(r.index?'#'+r.index:'default')
  return option(k,name+' · '+mm(r.p95)+(r.crossings?' · crossing':''),k===s.intrinsic.preset)
 }).join('')
}
function inflate(s){
 const t=s.intrinsic,b=s.bank
 const reduced=b.reduced?fmt(b.reduced.faces)+' scoring faces':'Full-resolution fitting'
 const reports=b.warnings.map(w=>sub(esc(w))).join('')
 return results(s)+select('Construction preset · raw shell p95','preset',profiles(s))+
  sub(b.count+' eligible presets · '+reduced+'. Shortlist ranked by two-way surface error before filtering.')+
  range('Rim height · mm','rim',.1,5,.1,t.rim)+range('Boundary smoothing','fair',0,2,.25,t.fair)+
  range('Measured detail','detail',0,1,.05,t.detail)+button('apply','Preview profile')+
  disclosure('Fit diagnostics',rays(s)+sub(b.changed+' rays changed hit count after reduction. Detail uses single intervals on both meshes.')+reports)
}
function regionControls(row){
 const scope=row.index==null?
  range('Position','center',0,1,.01,row.center)+range('Width','width',.01,.5,.01,row.width):
  range('Radius · mm','radius',1,300,1,row.radius)
 return range('Strength','strength',-.7,.7,.01,row.strength)+scope
}
export function regionName(row,i){
 const name=row.index==null?'Band':'Spot'
 return name+' '+(i+1)+' · '+(row.strength>0?'+':'')+row.strength
}
export function regionalForm(rows,active,limit){
 const options=rows.map((r,i)=>option(i,regionName(r,i),i===active)).join('')
 const row=rows[active]
 const edit=row?select('Edit region','activeRegion',options)+regionControls(row):''
 const move=row?.index!=null?button('moveSpot','Move spot'):''
 const remove=row?'<div class="row">'+move+button('dropRegion','Remove region')+'</div>':''
 const add='<div class="row">'+button('addSpot','Pick spot on VCP')+button('addBand','Add band')+'</div>'
 return edit+remove+(rows.length<limit?add:sub('Region limit reached.'))+
  sub('Spots grow around a point. Bands span the width. Negative strength reduces thickness.')
}
function shapeControls(p,menu){
 if(!menu.maxRegions)return sub('Use the launcher for Definition and multiple regions.')+
  disclosure('Regional hypertrophy',range('Position','center',0,1,.01,p.center??.5)+range('Strength','region',-.5,.5,.01,p.region??0))
 return range('Definition','definition',0,1,.01,p.definition??0)+
  sub('Deepen existing grooves and raise ridges at the same shell volume.')+
  disclosure('<span id="regionCount">Regional hypertrophy</span>','<div id="regional"></div>')
}
function customize(s,menu){
 const p=s.morphology
 return '<div id="measured">'+results(s)+'</div><div id="pending" class="note warn" hidden>Live preview · update to check the shell and measure errors.</div>'+
  range('Muscle size','gain',.3,1.8,.01,p.gain??1)+shapeControls(p,menu)+
  range('Belly fullness','full',-.5,.5,.01,p.full??0)+
  range('Belly length','length',.5,1.5,.01,p.length??1)+range('Peak bias','peak',-.5,.5,.01,p.peak??0)+
  '<div class="row"><button id="apply">Update preview</button><button id="resetTune">Restore neutral</button></div>'+
  sub('These edits reuse the neutral field. Guide clearance is checked at the next step.')
}
function contacts(rows){
 if(!rows)return ''
 if(!rows.length)return sub('No triangle intersections detected between the VCP shell and SCP surfaces.')
 const names=rows.map(row=>esc(row.name)+' ('+Number(row.pairs)+')')
 return note('VCP shell intersects SCP surfaces. Review these triangle pair counts before using this fit. '+names.join(', '),true)
}
function finish(s){
 const r=s.audit
 return note('Guide audit passed · one VCP on G'+s.layer+(s.fill?' + Fill Region':''))+
  contacts(r.contacts)+(s.fill?sub('Local expansion on the filled guide. Check the transition outside the footprint.'):'')+
  stats([['Vertices moved',r.moved],['Beyond support',r.outside_support],['Max correction',mm(r.max_mm)],['Min clearance',r.minimum_mm+' mm']])+
  results(s)+sub('Clearance checks guide safety. Judge anatomical accuracy separately using Compare and the shell errors.')+
  button('save','Save VCP recipe')+
  '<div class="row"><button id="shell">VCP · OBJ</button><button id="guide">Guide · OBJ</button></div>'+
  sub('Open the recipe here to customize and validate again. The source project is untouched.')+
  disclosure(s.fill?'Before fold repair':'Before clearance',sub(esc(r.before)))
}
export const stages=[
 ['Mesh','Choose a mesh','Start with an atlas entry or import your own. Pick a piece and its supporting guide.','Prepare MCS',selectMesh],
 ['Placement','Check the placement','Compare the graph and reference with the guide. Use Whole to see the entire checkpoint.','Find footprint',placement],
 ['Footprint','Review the footprint','Check the blue patch. Choose a region or adjust its boundary on the guide.','Fit base B',regions],
 ['Elevation','Shape the base','Compare the purple base with the reference. Adjust local displacement before inflation.','Find presets',base],
 ['Inflation','Choose a profile','Use Compare to inspect the reference and VCP side by side. Tune the neutral shape.','Customize',inflate],
 ['Customize','Adjust proportions','Edit the individual without changing the underlying construction preset.','Validate guide',customize],
 ['Result','Inspect the result','Compare the guide before and after clearance. Download the recipe or the resulting geometry.','Start another VCP',finish]
]
