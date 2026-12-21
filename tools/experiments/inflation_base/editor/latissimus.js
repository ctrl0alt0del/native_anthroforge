// Authored G2 study settings. All steps run through the regular Studio operations.
const ribs=['292738f2-a473-4350-9e28-981c277d6f45','5cabab54-84e3-4123-99d6-24543584f6f2',
 '953cff64-391d-41fc-b01e-2ae1a022d6e0']
const humerus=['ed92c926-1113-4f81-95de-aed9d835597f']
const groups=[
 {sources:ribs,cut:{axis:'Y',above:true,at:-55}},
 {sources:humerus,cut:{axis:'X',above:true,at:-260}}
]
const fill={groups,links:[{enabled:true,sections:[]}],openings:[[[-188,-500,1190],[-188,500,1190]]]}
const projection={axis:[-.28,1,-.15],reach:58}
const handles=[
 {index:1711,radius:60,delta:[-4.49,-1.17,.96]},
 {index:1027,radius:45,delta:[.55,-1.5,1.7]},
 {index:2182,radius:25,delta:[.65,.44,.9]},
 {index:743,radius:22,delta:[.2,-.5,1.55]}
]
const fit={region:0,smooth:1,reduce:false}

export async function example(run,current){
 const query=new URLSearchParams(location.search)
 const limit=Number(query.get('step'))||6
 const part=query.get('piece')==='3'?2:1
 await place(run,current,part)
 if(current()?.stage!==2||limit<3)return
 const notch=part===1?query.get('notch'):null
 if(part===1)prepare(current(),notch)
 await run('outline',projection)
 if(current().stage!==3||limit===3||notch==='draw')return
 if(notch==='closed')return closed(run,current,limit)
 await reconstruct(run,current,limit,part)
}
async function place(run,current,part){
 const choice={layer:2,part,mode:'atlas',repair:true}
 await run('source',{id:'FMA13358'})
 if(current()?.stage!==1)return
 current().choice=choice
 current().projection=projection
 await run('place',{...choice,fill})
}
function prepare(placed,notch){
 placed.lesson={ends:[2179,2173],center:[-84,3,1215],axis:[.12,.57,-.81],size:62,inspect:notch==='draw'}
 placed.seedHandles=handles
}
async function closed(run,current,limit){
 const points=[[-73.48,7.95,1225.89],[-72.25,-.37,1224.89]]
 const before=current()
 await run('paint',{tool:'close',ends:before.lesson.ends,points})
 if(current()===before)return
 await reconstruct(run,current,limit,1,true)
}
async function reconstruct(run,current,limit,part,edited=false){
 current().soften=part===1
 const base={...fit,soften:part===1,handles:part===1?handles:[]}
 await run('base',edited?{...base,handles:[],seedHandles:handles}:base)
 if(current().stage!==4||limit===4)return
 await run('score',current().elevation)
 if(current().stage!==5||limit===5)return
 const {rim,fair,detail}=current().intrinsic
 const preset=edited?'EDGE_BAND-3':current().intrinsic.preset
 await run('customize',{preset,rim,fair,detail})
 if(current().stage===6)document.getElementById('compare').click()
}
