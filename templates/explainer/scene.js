const canvas=document.getElementById('scene'),ctx=canvas.getContext('2d');
const title=document.getElementById('title'),line=document.getElementById('line'),caption=document.getElementById('caption');
const clamp=x=>Math.min(1,Math.max(0,x));
function draw(time){
  const w=canvas.width,h=canvas.height;
  ctx.fillStyle='#F3EDE2';ctx.fillRect(0,0,w,h);
  const cue=TL.cues.find(c=>time>=c.start&&time<c.end);
  title.textContent=time<2?TL.title:'';line.textContent=cue?cue.text:'';caption.textContent=cue?cue.text:'';
  caption.style.opacity=cue?'1':'0';
  if(cue){
    const progress=clamp((time-cue.start)/.5);
    line.style.opacity=String(progress);line.style.transform=`translateY(${(1-progress)*20}px)`;
    ctx.fillStyle='#C8402F';ctx.beginPath();ctx.arc(w*.5,h*.70,8+5*Math.sin(time*2),0,Math.PI*2);ctx.fill();
  }
}
window.__hyperframes.registerFrameSource({element:canvas,ready:document.fonts.ready,render:draw});
document.fonts.ready.then(()=>draw(0));
