import fs from 'node:fs'
import path from 'node:path'
import {pathToFileURL} from 'node:url'
import {Presentation,PresentationFile} from '@oai/artifact-tool'
const D=process.cwd(), notes=JSON.parse(fs.readFileSync('notes.json')),data=JSON.parse(fs.readFileSync('data.json','utf8').replaceAll('NaN','null'))
const pres=Presentation.create({slideSize:{width:1280,height:720}})
const F='Segoe UI',N='#0F1D36',S='#475A70',O='#EA6A12',R='#BC4809',T='#0D9488',G='#0F766E',M='#A4B6C4',B='#FAF8F4',W='#FFFFFF',L='#DDD4C6',none={style:'solid',fill:'none',width:0}
let slide,idx=0
const pos=(left,top,width,height)=>({left,top,width,height})
function tx(text,x,y,w,h,size=26,bold=false,color=N,alignment='left',fill='none'){
 const shape=slide.shapes.add({name:text.slice(0,55),geometry:'textbox',position:pos(x,y,w,h),fill,line:none})
 shape.text=text
 shape.text.style={typeface:F,fontSize:size,bold,color,alignment,verticalAlignment:'middle',autoFit:'none',wrap:'square',insets:0}
 return shape
}
function pic(name,x,y,w,h,alt){
 return slide.images.add({blob:fs.readFileSync(name+'.png'),contentType:'image/png',fit:'contain',position:pos(x,y,w,h),alt})
}
function start(title,sub){
 slide=pres.slides.add();slide.background.fill=B
 let [topic,t,script,source]=notes[idx++]
 slide.speakerNotes.text='Presenter '+Math.ceil(idx/4)+'   /   Slide '+idx+'   /   '+t+' seconds\n\n'+script+'\n\nSources\n'+source
 if(title){tx(title,62,33,1180,79,47,true);if(sub)tx(sub,65,113,1155,53,26,false,S)}
}
const style=(size=21,bold=false,fill=N)=>({typeface:F,fontSize:size,bold,fill})
const blank={visible:false,tickLabelPosition:'none',line:none,majorGridlines:null,minorGridlines:null}
const opts={hasLegend:false,chartFill:'none',chartLine:none,plotAreaFill:'none',plotAreaLine:none}
function bar(labels,values,colors,metric,rect,fmt,max,gap=65){
 const categories=[...labels].reverse(),v=[...values].reverse()
 slide.charts.add('bar',{...opts,position:rect,categories,barOptions:{direction:'bar',grouping:'clustered',gapWidth:gap},
 series:[{name:metric,values:v,categories,valuesFormatCode:fmt,fill:O,points:[...colors].reverse().map((fill,idx)=>({idx,fill}))}],
 xAxis:{textStyle:style(21),line:none,majorGridlines:null,tickLabelPosition:'low'},
 yAxis:{...blank,min:0,max},dataLabels:{visible:true,showValue:true,position:'outEnd',numberFormatCode:fmt,numberFormatSourceLinked:false,textStyle:style(22,true)}})
}
function trace(rect){
 const categories=data.trace.map((_,i)=>String(i*12))
 slide.charts.add('line',{...opts,position:rect,categories,displayBlanksAs:'gap',series:[{name:'Mean shear angle (degrees)',categories,values:data.trace,smooth:false,line:{fill:T,width:3.8,style:'solid'},marker:{symbol:'none'}}],
 xAxis:blank,yAxis:{min:23,max:26,majorUnit:1,line:none,textStyle:style(18),numberFormatCode:'0"°"',majorGridlines:{fill:L,width:1,style:'solid'}}})
}
start()
pic('sun2',596,17,677,676,'Mission Control solar illustration with the original orbital lines')
pic('logo',62,64,445,157,'HELIOS Solar Intelligence System')
tx('Forecasting major\nsolar flares',64,238,570,175,64,true)
tx('Can the Sun’s magnetic field give us\nadvance warning?',67,418,535,83,30,false,G)
tx('Data Mining   /   End Semester Project',67,521,536,46,23,true,N)
tx('[Member 1 name]     [Registration number]\n[Member 2 name]     [Registration number]\n[Member 3 name]     [Registration number]',67,581,545,94,21,false,S)
start('Why can a flare interrupt radio contact?','A solar flare is a sudden burst of radiation from the Sun.')
pic('earth',0,172,1280,457,'Conceptual illustration of radiation reaching the sunlit side of Earth')
tx('Solar X-rays',476,308,300,55,27,true,R,'center')
tx('A strong flare can make Earth’s upper atmosphere absorb high-frequency radio signals.',55,618,1170,66,26,true,N,'center')
start('Can 12 hours of observations warn us of a flare?','HELIOS studies one active region at a time.')
tx('Mean magnetic shear',68,205,360,43,25,true,G)
trace(pos(55,257,385,196))
tx('Will this region produce an M-class\nor X-class flare?',468,206,747,246,37,true,N,'center','#F9EBD9')
tx('12 hours of observations',65,467,382,79,25,true,W,'center',G)
tx('Next 24 hours',447,467,764,79,27,true,W,'center',R)
tx('−12 h',65,548,120,46,23,true,G)
tx('Forecast issued',305,548,285,46,23,true,N,'center')
tx('+24 h',1080,548,130,46,23,true,R,'right')
tx('One measurement every 12 minutes gives us 60 time slots before each forecast.',65,622,1152,50,26,false,S)
start('Major flares followed about 1 in 53 windows','SWAN-SF tracks 3,205 solar active regions from 2010 to 2018.')
const labels=['Major flare','Other windows']
slide.charts.add('doughnut',{...opts,position:pos(60,179,525,490),categories:labels,doughnutOptions:{holeSize:72,firstSliceAngle:0},series:[{name:'Observation windows',categories:labels,values:[6234,324951],points:[{idx:0,fill:O},{idx:1,fill:'#B9DCD8'}]}]})
tx('1.88%',182,367,278,100,66,true,R,'center')
tx('6,234 of 331,185',611,230,605,92,61,true,N)
tx('windows preceded a major flare.',615,320,594,64,33,false,N)
tx('Several windows can cover the same flare.\nThe archive links these windows to\n431 distinct major events.',615,412,610,145,27,false,S)
tx('How can we spot such rare events?',616,586,600,56,28,true,G)
start('How we mined the magnetic record','Knowledge discovery in databases (KDD) guided the experiment.')
pic('kdd',32,169,1216,405,'A telescope, filter, magnifier and record book illustrate the four research steps')
for(let [i,a,b] of [[0,'Observation','Track one region'],[1,'Preprocessing','Mask unreliable data'],[2,'Pattern mining','Group similar windows'],[3,'Evaluation','Test on later data']]){
 tx(a,31+i*304,537,304,46,27,true,N,'center')
 tx(b,26+i*304,585,314,46,23,false,S,'center')
}
tx('We removed 3,181 overlapping windows to keep later observations out of training.',45,648,1190,48,24,true,G,'center')
start('Which magnetic signals mattered?','Sequential forward selection (SFS) kept 12 features from a starting set of 292.')
tx('Average precision on partition 3',65,202,698,46,26,true)
bar(['SFS','Particle swarm','Genetic algorithm','Spearman filter','All 292 inputs'],[.42626791489,.42517667524,.4161550919,.39076804547,.28546688287],[O,T,M,M,M],'Inner validation AP',pos(52,267,708,327),'0.000',.56,85)
tx('12 features',796,228,420,85,53,true,R)
tx('One measured magnetic flux near boundaries between opposite polarities.',798,330,414,130,26,false,N)
tx('Another tracked sudden changes in electric current density.',798,463,420,116,26,false,N)
tx('SFS narrowly led particle swarm search. These scores compare features before the final test.',65,622,1160,66,24,false,S)
start('One magnetic group stood out','K-Means found four groups without using flare labels.')
let pts=data.groups.map((g,i)=>({name:i?'Group 1':'Other groups',xValues:g.map(p=>p[0]),values:g.map(p=>p[1]),marker:{symbol:i?'diamond':'circle',size:i?5:3,fill:i?O:M},fill:i?O:M,line:none}))
slide.charts.add('scatter',{...opts,position:pos(55,191,612,395),scatterOptions:{style:'marker'},series:pts,xAxis:{textStyle:style(17),line:{fill:L,width:1,style:'solid'},tickLabelPosition:'low',majorGridlines:null},yAxis:{textStyle:style(17),tickLabelPosition:'low',line:{fill:L,width:1,style:'solid'},majorGridlines:null}})
tx('PCA map of 3,500 windows. Orange diamonds mark Group 1.',62,587,622,70,22,false,S)
tx('Major-flare rate',706,202,500,48,30,true)
bar(['Group 1','All groups'],[93/641,164/6527],[O,T],'M/X rate',pos(694,253,535,174),'0.0%',.20,90)
tx('Major flares followed 93 of the 641 windows in Group 1.',707,440,498,100,29,true)
tx('The rates use all 6,527 discovery windows. The map shows two of the 20 dimensions used for clustering.',708,546,498,124,23,false,S)
start('What if extreme conditions persist?','Association rules find conditions that occur together. Sequence mining also checks their order.')
tx('Two consecutive 3-hour blocks',65,196,600,54,28,true)
tx('Any 3-hour block',66,278,268,63,24,true,W,'center',G)
tx('Next 3 hours',338,278,268,63,24,true,W,'center',G)
for(let i=0;i<2;i++)tx('Extreme helicity\nand shear',66+i*272,345,268,117,26,true,N,'center','#F6E6CE')
tx('This two-block pattern (N-gram) matched 1,218 validation windows.',66,490,543,109,27,false,S)
tx('33.7%',679,177,507,104,77,true,R)
tx('of matching windows preceded a major flare.',683,284,505,99,30,true)
bar(['Matched','All validation'],[410/1218,1076/50732],[O,T],'M/X rate',pos(668,399,552,176),'0.0%',.45,86)
tx('The pattern marked higher risk. It does not establish what caused the flares.',65,616,1150,60,26,false,G)
start('How HELIOS made one forecast','Unweighted logistic regression led validation with an average precision of 0.537.')
tx('8 September 2017, 05:00 UTC',65,196,635,52,29,true)
tx('Largest influences on this score',65,262,688,42,25,true,S)
let cats=['Peak vertical field gradient','Largest flux proxy step','Minimum flux proxy']
slide.charts.add('bar',{...opts,position:pos(53,317,682,224),categories:cats,series:[{name:'Contribution to log-odds',categories:cats,values:[-1.701,-1.193621,9.446622],points:[{idx:0,fill:T},{idx:1,fill:T},{idx:2,fill:O}]}],barOptions:{direction:'bar',gapWidth:90},xAxis:{textStyle:style(20),tickLabelPosition:'low',line:{fill:S,width:1,style:'solid'}},yAxis:{min:-4,max:10,majorUnit:2,textStyle:style(18),majorGridlines:null,tickLabelPosition:'low'}})
tx('Contribution to the model’s log-odds',229,546,498,45,21,false,S,'center')
tx('Alert',792,201,390,93,65,true,R)
tx('The score of 0.446 cleared the threshold of 0.0452.',792,315,436,142,30,true)
tx('The archive recorded\nan M8.1 flare.',792,474,409,102,29,false,G)
tx('The model combines 12 features into a ranking score. A separate step estimates probability.',65,623,1153,61,25,false,S)
start('How many alerts were right?','We tested the same logistic model at two thresholds on 75,365 held-out windows.')
tx('Recall (major windows caught)',62,213,568,56,27,true)
tx('Precision (correct alerts)',664,213,586,56,27,true)
bar(['Lower (TSS)','Higher (HSS)'],[870/990,444/990],[O,T],'Recall',pos(50,284,572,196),'0.0%',1.15,75)
bar(['Lower (TSS)','Higher (HSS)'],[870/4885,444/812],[O,T],'Precision',pos(653,284,572,196),'0.0%',1.15,75)
tx('Lower threshold',64,519,268,55,25,true,R)
tx('870 caught, 120 missed and 4,015 false alerts',353,519,852,55,27,false,N)
tx('Higher threshold',64,580,268,55,25,true,G)
tx('444 caught, 546 missed and 368 false alerts',353,580,852,55,27,false,N)
tx('We chose both thresholds on validation data before testing.',64,648,1146,45,22,false,S)
start('Would you raise an alert?','Historical prediction in HELIOS')
pic('demo',518,176,693,517,'Historical prediction page showing HARP 5308 before the call and outcome are revealed')
tx('Region 5308',62,235,432,69,45,true)
tx('7 March 2015 at 22:00 UTC',64,316,425,52,26,false,S)
tx('What does this change in magnetic flux suggest?',64,408,440,108,30,true,G)
tx('Compare your vote with the model and the archive.',65,556,427,98,26,false,N)
start()
pic('disc',701,94,563,563,'Solar illustration from HELIOS')
tx('Magnetic patterns helped\nflag higher risk',60,56,701,151,49,true)
tx('Major flares followed 14.5% of Group 1 windows and 33.7% of windows with persistent extreme conditions.',64,240,629,149,28,false,N)
tx('With extra inputs, XGBoost precision fell from 54% to 35% at the HSS thresholds. The small ranking gain remains uncertain.',64,393,639,160,27,false,S)
tx('We need a later solar cycle to test whether these findings hold.',64,571,650,112,28,true,G)
console.log('exporting')
await (await PresentationFile.exportPptx(pres)).save('draft.pptx')
console.log('draft ready')
