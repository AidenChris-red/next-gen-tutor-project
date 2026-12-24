// All notes stay in this tab. Coordinates are relative to the page width.
const el = id => document.getElementById(id);
const pad = el("pad"), canvas = el("ink"), memo = el("memo");
const notes = new Map();
let current = {text: "", lines: []};
let pointer = null;

function redraw() {
  const width = pad.clientWidth;
  if (!width) return;
  const scale = Math.min(window.devicePixelRatio || 1, 2);
  canvas.width = width * scale;
  canvas.height = pad.clientHeight * scale;
  const pen = canvas.getContext("2d");
  pen.scale(scale, scale);
  pen.strokeStyle = "#224d81";
  pen.lineWidth = 2;
  pen.lineCap = pen.lineJoin = "round";
  for (const path of current.lines) {
    pen.beginPath();
    for (const [x,y] of path) pen.lineTo(x * width, y);
    pen.stroke();
  }
  el("undo").disabled = !current.lines.length;
}

function writing(draw) {
  pad.classList.toggle("drawing", draw);
  el("draw").setAttribute("aria-pressed", String(draw));
  el("type").setAttribute("aria-pressed", String(!draw));
  memo.readOnly = draw;
  memo.placeholder = draw ? "" : "여기에 자유롭게 풀이를 적어보세요.";
}

export function showNote(key) {
  pointer = null;
  if (!notes.has(key)) notes.set(key, {text:"", lines:[]});
  current = notes.get(key);
  memo.value = current.text;
  writing(false);
  redraw();
}

export function clearNotes() {
  notes.clear();
  showNote("overview");
}

function point(event) {
  const rect = canvas.getBoundingClientRect();
  return [(event.clientX - rect.left) / rect.width, event.clientY - rect.top];
}
canvas.onpointerdown = event => {
  if (pointer !== null || event.button !== 0) return;
  pointer = event.pointerId;
  canvas.setPointerCapture(pointer);
  const [x,y] = point(event);
  current.lines.push([[x,y],[x,y+0.1]]);
  redraw();
};
canvas.onpointermove = event => {
  if (pointer !== event.pointerId) return;
  current.lines.at(-1).push(point(event));
  redraw();
};
canvas.onlostpointercapture = event => {
  if (pointer === event.pointerId) pointer = null;
};
el("undo").onclick = () => { current.lines.pop(); redraw(); };
el("type").onclick = () => { writing(false); memo.focus(); };
el("draw").onclick = () => writing(true);
memo.oninput = () => { current.text = memo.value; };
new ResizeObserver(redraw).observe(pad);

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
  for(let y=31;y<height;y+=32) ctx.fillRect(0,y,width,1);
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
