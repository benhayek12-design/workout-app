const canvas=document.getElementById('model');
const send=(key,body)=>fetch('/'+key,{method:'POST',body});
const report={};
const bodyName = bodyId === 'muscle' ? 'Hercules' : 'Modern David';
const save=(c,k)=>new Promise(resolve=>c.toBlob(async b=>{await send(k,b);resolve()},'image/jpeg',.951));
const panel=(cols,rows,w,h)=>{let c=document.createElement('canvas');c.width=cols*w;c.height=rows*h;let ctx=c.getContext('2d');ctx.fillStyle='#DDE1E4';ctx.fillRect(0,0,c.width,c.height);return {c,ctx,paint(i,source,name){let x=i%cols*w,y=Math.floor(i/cols)*h;ctx.drawImage(source,x,y,w,h-48);ctx.font='600 '+(w>300?23:16)+'px Arial';ctx.textAlign='center';ctx.fillStyle='#27313a';ctx.fillText(name,x+w/2,y+h-21)}}};
try {
const base=decodeBodyGeometry(current);const {E,V}=base;const gl=canvas.getContext('webgl',{antialias:false,alpha:true});
let got=null;let view=createBodyViewer(canvas,previous,{onPick:m=>got=m});
const snap=(yaw,name=null)=>{
 view.setReview({yaw,zoom:1,x:0,y:.9});view.setReview(null);
 view.setLevels(name?{[name]:1}:{});return view.snapshot();
};
const pair=panel(4,1,425,800);
pair.paint(0,snap(0),'Previous \u00b7 Front');pair.paint(3,snap(Math.PI),'Previous \u00b7 Back');view.destroy();
view=createBodyViewer(canvas,current,{onPick:m=>got=m});
pair.paint(1,snap(0),bodyName+' \u00b7 Front');pair.paint(2,snap(Math.PI),bodyName+' \u00b7 Back');
await save(pair.c,'pair');
const diag=panel(7,4,244,474);const red=panel(4,1,425,800);
let tests=[];
function tap(x,y){got=null;for(let type of ['pointerdown','pointerup'])canvas.dispatchEvent(new PointerEvent(type,{pointerId:1,pointerType:'touch',clientX:x,clientY:y,bubbles:true}));return got;}
for (let [index,m] of muscles.entries()){
 const yaw=m.faceAngle[bodyId];const s=snap(yaw,m.id);diag.paint(index,s,m.name);
 const j=['chest','brachialis','lats','ankles_feet'].indexOf(m.id);if(j>=0)red.paint(j,s,m.name);
 const ctx=s.getContext('2d'),pixels=ctx.getImageData(0,0,s.width,s.height).data;let redCount=0,best=0,bx=0,by=0;
 function hit(x,y){let i=4*(x+y*s.width);return pixels[i]>pixels[i+1]*2&&pixels[i]>pixels[i+1]+18&&pixels[i+3]>200}
 let hist=new Uint16Array(s.width);
 for(let y=0;y<s.height;y++){let last=0;for(let x=0;x<s.width;x++){
 let v=hist[x];if(!hit(x,y)){hist[x]=0;last=v;continue;}redCount++;let size=1+Math.min(v,last,x?hist[x-1]:0);last=v;hist[x]=size;if(size>best){best=size;bx=x-(size-1)/2;by=y-(size-1)/2;}
 }}
 let m2=tap((bx+.5)/s.width*390,(by+.5)/s.height*690);
 tests.push([m.id,redCount,best,m2===m.id?'ok':m2]);
}
report.tests=tests;report.correct=tests.filter(a=>a[3]==='ok').length;
await save(diag.c,'all');await save(red.c,'red');
const orbit=panel(6,2,270,526);
for(let j=0;j<12;j++)orbit.paint(j,snap(j*Math.PI/6),j*30+'\u00b0');
await save(orbit.c,'orbit');
snap(0);
const targets=bodyId==='muscle'?{plinth:[0,.045],leftHand:[-.308,.84],rightHand:[.305,.84],shorts:[0,.92],leftKnee:[-.13,.585],rightKnee:[.13,.585],leftFoot:[-.185,.129],rightFoot:[.185,.129],baseTop:[0,.094],outerBase:[.33,.087]}:{plinth:[0,.045],leftHand:[-.315,.81],rightHand:[.216,.848],shorts:[-.079,.924],leftKnee:[-.153,.55],rightKnee:[.107,.551],leftFoot:[-.11,.125],rightFoot:[.256,.127]};
report.taps=Object.fromEntries(Object.entries(targets).map(([k,[x,y]])=>[k,tap(195+x*690/1.9,345-(y-.9)*690/1.9)]));
// Measure the drawing buffer during a real drag and again at rest.
for (const [type, x] of [['pointerdown', 90], ['pointermove', 180], ['pointerup', 180]]) {
  canvas.dispatchEvent(new PointerEvent(type, {pointerId: 1, pointerType: 'touch', clientX: x, clientY: 340, bubbles: true}));
  if (type === 'pointerdown') continue;
  view.snapshot();
  report[type === 'pointermove' ? 'moving' : 'rest'] = [gl.drawingBufferWidth, gl.drawingBufferHeight];
}
report.glError=gl.getError();view.destroy();
}catch(e){report.error=String(e);report.stack=e.stack}
await send('log',JSON.stringify(report));

