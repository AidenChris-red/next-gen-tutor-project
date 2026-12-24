// Ink lives in tab memory. Keep one coordinate system per note across rotations.
const el = id => document.getElementById(id);
const pad = el("pad"), canvas = el("ink"), memo = el("memo");
const ctx = canvas.getContext("2d");
const notes = new Map();
const blank = () => ({text:"", strokes:[], undo:[], redo:[], width:0, height:0});
let current = blank(), active = null, zoom = 1;
let drawing = matchMedia("(any-pointer: coarse) and (min-width: 600px)").matches;
let color = "#224d81", size = 2.4, stylusOnly = false, erasing = false;

function buttons() {
  el("undo").disabled = !current.undo.length || !!active;
  el("redo").disabled = !current.redo.length || !!active;
}

// Draw only the newly sampled interval. Midpoint curves round jittery joins.
// The same renderer replays the stored samples after resizing or undo.
function paint(stroke, i, finish = false) {
  const p = stroke.points[i], b = stroke.points[i-1], a = stroke.points[i-2];
  ctx.fillStyle = ctx.strokeStyle = stroke.color;
  ctx.beginPath();
  if (!b) {
    ctx.arc(p.x,p.y,p.w/2,0,2*Math.PI);
    ctx.fill();
    return;
  }
  ctx.lineWidth = (b.w+p.w)/2;
  if (finish) {
    ctx.moveTo((b.x+p.x)/2,(b.y+p.y)/2);
    ctx.lineTo(p.x,p.y);
  } else {
    ctx.moveTo(a ? (a.x+b.x)/2 : b.x, a ? (a.y+b.y)/2 : b.y);
    ctx.quadraticCurveTo(b.x,b.y,(b.x+p.x)/2,(b.y+p.y)/2);
  }
  ctx.stroke();
}

function redraw() {
  ctx.clearRect(0,0,canvas.width/zoom,canvas.height/zoom);
  for (const stroke of current.strokes) {
    stroke.points.forEach((_,i) => paint(stroke,i));
    if (stroke.points.length > 1) paint(stroke,stroke.points.length-1,true);
  }
  buttons();
}

function layout() {
  const width = pad.clientWidth;
  const magnification = pad.classList.contains("enlarged") ? 2 : 1;
  if (!width) return;
  zoom = current.width ? Math.min(magnification,width/current.width) : magnification;
  pad.style.backgroundSize = "100% "+(32*zoom)+"px";
  pad.style.backgroundImage = "linear-gradient(transparent calc(100% - 1px), #ccd6d9 calc(100% - 1px))";
  const height = Math.max(drawing ? 288*magnification : 128, Math.ceil(current.height*zoom));
  pad.style.height = height+"px";
  const ratio = Math.min(devicePixelRatio || 1, 3, 8000/width, 8000/height, Math.sqrt(14000000/(width*height)));
  canvas.width = Math.round(width*ratio);
  canvas.height = Math.round(height*ratio);
  ctx.setTransform(canvas.width/width*zoom,0,0,canvas.height/height*zoom,0,0);
  ctx.lineCap = ctx.lineJoin = "round";
  redraw();
}

function magnify(value) {
  stop();
  pad.classList.toggle("enlarged",value);
  el("magnify").setAttribute("aria-pressed",String(value));
  el("magnify").textContent=value?"1×":"2×";
  el("magnify").setAttribute("aria-label",value?"필기 원래 크기":"필기 두 배 확대");
  layout();
}
el("magnify").onclick=()=>magnify(!pad.classList.contains("enlarged"));

function writing(draw) {
  if(!draw && pad.classList.contains("enlarged")) magnify(false);
  drawing = draw;
  pad.classList.toggle("drawing", draw);
  el("penbar").hidden = el("redo").hidden = !draw;
  el("draw").setAttribute("aria-pressed",String(draw));
  el("type").setAttribute("aria-pressed",String(!draw));
  memo.readOnly = draw;
  memo.placeholder = draw ? "" : "여기에 자유롭게 풀이를 적어보세요.";
  layout();
}

export function showNote(key) {
  stop();
  if (!notes.has(key)) notes.set(key,blank());
  current = notes.get(key);
  magnify(false);
  el("pad-view").scrollTo(0,0);
  memo.value = current.text;
  memo.scrollTop = 0;
  writing(drawing);
}

export function clearNotes() {
  notes.clear();
  showNote("overview");
}

// A history entry stores just the edited stroke and its original stacking order.
function change(edit, forward) {
  const {index,stroke,add} = edit;
  if (add === forward) current.strokes.splice(index,0,stroke);
  else current.strokes.splice(index,1);
}

function commit(edit) {
  change(edit,true);
  current.undo.push(edit);
  current.redo.length = 0;
  buttons();
}

function replay(from,to,forward) {
  if (active || !from.length) return;
  const edit = from.pop();
  change(edit,forward);
  to.push(edit);
  redraw();
}

function erase(x,y) {
  for (let index=current.strokes.length-1; index>=0; index--) {
    const stroke = current.strokes[index];
    const hit = stroke.points.some((p,i,points) => {
      const a = points[i-1] || p;
      const dx = p.x-a.x, dy = p.y-a.y;
      const t = Math.max(0,Math.min(1,((x-a.x)*dx+(y-a.y)*dy)/(dx*dx+dy*dy || 1)));
      return Math.hypot(x-a.x-t*dx,y-a.y-t*dy) <= 8/zoom+p.w/2;
    });
    if (hit) {
      commit({index,stroke,add:false});
      redraw();
      return;
    }
  }
}

function sample(event) {
  const {stroke,rect,kind} = active;
  const x = (event.clientX-rect.left)/zoom, y = (event.clientY-rect.top)/zoom;
  const prev = stroke.points.at(-1);
  const distance = prev ? Math.hypot(x-prev.x,y-prev.y) : 0;
  if (prev && distance*zoom < 0.35) return;
  const speed = prev ? distance*zoom/Math.max(1,event.timeStamp-prev.time) : 0;
  const force = kind === "pen" && event.pressure > 0
    ? 0.38 + 1.14*Math.sqrt(event.pressure)
    : 1.08 - 0.36*Math.min(1,speed/1.5);
  const target = stroke.size*force;
  const w = prev ? prev.w*0.56+target*0.44 : target;
  stroke.points.push({x,y,w,time:event.timeStamp});
  paint(stroke,stroke.points.length-1);
}

function stop() {
  if (!active) return;
  const {stroke,id} = active;
  active = null;
  if (canvas.hasPointerCapture(id)) canvas.releasePointerCapture(id);
  if (stroke.points.length > 1) paint(stroke,stroke.points.length-1,true);
  commit({index:current.strokes.length,stroke,add:true});
}

canvas.onpointerdown = event => {
  const pen = event.pointerType === "pen";
  if (!drawing || (stylusOnly && !pen) || (event.button !== 0 && !(pen && event.button === 5))) return;
  if (event.pointerType === "touch" && (!event.isPrimary || Math.max(event.width,event.height)>48)) return;
  if (active) {
    if (!pen || active.kind !== "touch") return;
    // A pen touching down takes priority over a resting finger.
    if (canvas.hasPointerCapture(active.id)) canvas.releasePointerCapture(active.id);
    active = null;
    redraw();
  }
  event.preventDefault();
  const rect = canvas.getBoundingClientRect();
  if (erasing || event.button === 5) {
    erase((event.clientX-rect.left)/zoom,(event.clientY-rect.top)/zoom);
    return;
  }
  current.width = Math.max(current.width,pad.clientWidth/zoom);
  current.height = Math.max(current.height,pad.clientHeight/zoom);
  canvas.setPointerCapture(event.pointerId);
  active = {id:event.pointerId, kind:event.pointerType, rect, stroke:{points:[],color,size:size/zoom}};
  sample(event);
  buttons();
};
canvas.onpointermove = event => {
  if (active?.id !== event.pointerId) return;
  for (const point of event.getCoalescedEvents?.() || []) sample(point);
  sample(event);
};
canvas.onpointerup = event => {
  if (active?.id !== event.pointerId) return;
  sample(event);
  stop();
};
canvas.onpointercancel = canvas.onlostpointercapture = event => {
  if (active?.id === event.pointerId) stop();
};
// Keep a quick stroke from starting a browser fling that swallows the next tap.
canvas.addEventListener("touchstart", event => event.preventDefault(), {passive:false});
canvas.oncontextmenu = event => event.preventDefault();
function toggleErase(value) {
  erasing = value;
  el("eraser").setAttribute("aria-pressed",String(value));
  canvas.classList.toggle("erasing",value);
}
for (const button of document.querySelectorAll(".swatches button,.weights button")) {
  button.onclick = () => {
    if (button.dataset.color) color = button.dataset.color;
    else size = Number(button.dataset.size);
    for (const item of button.parentElement.children) item.setAttribute("aria-pressed",String(item===button));
    toggleErase(false);
  };
}
el("stylus").onclick = () => {
  stylusOnly = !stylusOnly;
  el("stylus").setAttribute("aria-pressed",String(stylusOnly));
};
el("eraser").onclick = () => toggleErase(!erasing);
el("undo").onclick = () => replay(current.undo,current.redo,false);
el("redo").onclick = () => replay(current.redo,current.undo,true);
el("type").onclick = () => { stop(); writing(false); memo.focus(); };
el("draw").onclick = () => { toggleErase(false); writing(true); };
memo.oninput = () => { current.text = memo.value; };
new ResizeObserver(() => { stop(); layout(); }).observe(pad);

el("save-note").onclick = () => {
  const page = document.createElement("canvas");
  const ctx = page.getContext("2d");
  const width = pad.clientWidth;
  const lines = [];
  const font = getComputedStyle(memo).fontFamily;
  ctx.font = "16px " + font;
  for (const paragraph of memo.value.split("\n")) {
    let run = "";
    for (const c of paragraph) {
      if (ctx.measureText(run+c).width > width-6) {
        lines.push(run);
        run = "";
      }
      run += c;
    }
    lines.push(run);
  }
  const height = Math.max(pad.clientHeight, lines.length*32);
  // Keep even newline-heavy notes inside mobile canvas limits.
  const scale = Math.min(2, 8192/(height+96), Math.sqrt(15000000/((width+48)*(height+96))));
  page.width = Math.ceil(scale*(width+48));
  page.height = Math.ceil(scale*(height+96));
  ctx.scale(scale,scale);
  ctx.fillStyle = "#fffef9";
  ctx.fillRect(0,0,page.width,page.height);
  ctx.font = "bold 16px " + font;
  ctx.fillStyle = "#184e42";
  ctx.fillText(el("heading").textContent+" · "+el("number").textContent,24,36,width);
  ctx.translate(24,64);
  ctx.fillStyle = "#ccd6d9";
  for(let y=32*zoom-1;y<height;y+=32*zoom) ctx.fillRect(0,y,width,1);
  ctx.fillStyle = "#204d72";
  ctx.font = "16px " + font;
  lines.forEach((line,i) => ctx.fillText(line,3,i*32+22));
  ctx.drawImage(canvas,0,0,width,pad.clientHeight);
  page.toBlob(blob => {
    if (!blob) { el("status").textContent = "노트를 이미지로 저장하지 못했습니다."; return; }
    const link = document.createElement("a");
    link.download = "study-note.png";
    link.href = URL.createObjectURL(blob);
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href),30000);
  });
};
