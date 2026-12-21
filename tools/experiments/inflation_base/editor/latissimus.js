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
 const choice={layer:2,part,mode:'atlas',repair:true}
 await run('source',{id:'FMA13358'})
 if(current()?.stage!==1)return
 current().choice=choice
 current().projection=projection
 await run('place',{...choice,fill})
 if(current().stage!==2)return
 if(limit<3)return
 await reconstruct(run,current,limit,part)
}
async function reconstruct(run,current,limit,part){
 const base={...fit,soften:part===1,handles:part===1?handles:[]}
 for(const [stage,op,p] of [[3,'outline',projection],[4,'base',base],[5,'score',base]]){
  await run(op,p)
  if(stage===3&&current().stage===3)current().soften=base.soften
  if(current().stage!==stage||limit===stage)return
 }
 const {preset,rim,fair,detail}=current().intrinsic
 await run('customize',{preset,rim,fair,detail})
 if(current().stage===6)document.getElementById('compare').click()
}
