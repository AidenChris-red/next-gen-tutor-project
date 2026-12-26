import {installReader, resetReader} from "./reference.js";
import {icon} from "./icons.js";
import {clearNotes, showNote} from "./pad.js";

const el = id => document.getElementById(id);
const hosted = document.documentElement.dataset.hosted;
if (hosted === "vercel") {
  el("format").value = "md";
  for (const option of el("format").options) option.disabled = option.value !== "md";
  el("drop").querySelector("small").textContent = "본인 자료만 · 2 MiB · PDF 인쇄는 브라우저";
  el("ref-image").hidden = true;
}
const result = el("result");
const mobile = matchMedia("(max-width:790px)");
const urls = [];
const modes = {recall:"pencil", notes:"notes", quiz:"quiz", exam:"exam",
  worked:"worked", paper:"paper", lookup:"lookup", deck:"deck",sheet:"book"};
const roles = {student:"학생용 문제지", teacher:"교사용 해설", notes:"핵심 노트",
  cards:"Anki 카드", evidence:"근거 문장", solutions:"기출 풀이"};
let source = null;
let revision = 0;

function node(tag, text = "", className = "") {
  const item = document.createElement(tag);
  item.textContent = text;
  item.className = className;
  return item;
}
function action(label, name, css = "primary") {
  const item = node("button",label,css);
  item.type = "button";
  if (name) item.append(icon(name));
  return item;
}
function configure(open) {
  el("toggle").setAttribute("aria-expanded", String(open));
}
function restorePad() {
  el("paper").insertBefore(el("scratch"),el("paper").querySelector("footer"));
}
function reset() {
  restorePad();
  el("paper").classList.remove("workbook");
  revision++;
  urls.forEach(url => URL.revokeObjectURL(url));
  urls.length = 0;
  result.replaceChildren();
  el("status").className = "";
  el("bar").max = 3;
  el("bar").value = 0;
  el("scratch").hidden = true;
  el("number").textContent = "";
  el("edition").textContent = "";
  el("pagefoot").textContent = "NEXT GEN TUTOR";
}
function title(heading, kicker, number="", subtitle="") {
  el("heading").textContent = heading;
  el("kicker").textContent = kicker;
  el("number").textContent = number;
  el("edition").textContent = subtitle;
}
function report(error) {
  el("status").className = "error";
  el("status").textContent = error.message;
}
async function post(path, args) {
  const res = await fetch(path, {
    method:"POST", headers:{"Content-Type":"application/json"},
    body:JSON.stringify(args)
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || "요청을 처리하지 못했습니다.");
  return data;
}
function options() {
  const mode = el("mode").value;
  const fixed = ["worked","paper","sheet"].includes(mode);
  el("count").disabled = mode==="sheet";
  el("export").hidden = ["recall","deck"].includes(mode);
  el("filter").hidden = fixed;
  el("count").parentElement.hidden = mode==="sheet";
  el("levels").hidden = ["lookup","paper","sheet"].includes(mode);
  el("focus").required = mode === "lookup";
  el("focus").placeholder = mode === "lookup" ? "찾을 개념을 입력하세요" : "선택 사항";
  el("count").max = fixed ? 30 : 50;
  for(const button of el("choices").children) {
    button.setAttribute("aria-pressed",String(button.dataset.mode === mode));
  }
  const verb = {recall:"문제 시작", lookup:"근거 찾기", paper:"기출 풀이 시작",worked:"검산하기"};
  el("go").replaceChildren(verb[mode] || "자료 만들기",icon("arrow"));
}

function parseSelection(spec) {
  const max = source.pages.length;
  const selected = new Set();
  if (spec === "all") return new Set(source.pages.map((_,i)=>i+1));
  for (const part of spec.split(",")) {
    if (!/^[1-9]\d{0,2}(-[1-9]\d{0,2})?$/.test(part)) return null;
    const [a,b=a] = part.split("-").map(Number);
    if (a>b || b>max) return null;
    for(let i=a; i<=b; i++) selected.add(i);
  }
  return selected;
}

function preview() {
  reset();
  title("학습 범위", "SOURCE INDEX",source.pages.length+" 쪽");
  el("bar").value = 2;
  const checks = [];
  const selected = parseSelection(el("pages").value);
  function update() {
    const pages = checks.flatMap((box,i) => box.checked ? [i+1] : []);
    el("pages").value = pages.length === checks.length ? "all" : pages.join(",");
    el("status").textContent = pages.length+"쪽 선택 · "+(source.warnings.length ?
      "⚠ 표시된 쪽은 문자나 수식을 원본과 대조하세요." : "필요한 쪽만 선택하세요.");
    use.disabled = !pages.length;
  }
  const all = action("전체 선택",null,"quiet");
  const none = action("선택 해제",null,"quiet");
  const use = action("선택한 범위로 시작","arrow");
  use.onclick = () => { configure(true); generate(); };
  const row = node("div","","line");
  row.append(all,none,use);
  result.append(row);
  for (const [i,excerpt] of source.pages.entries()) {
    const box = node("input");
    box.type = "checkbox";
    box.checked = selected?.has(i+1) ?? true;
    box.onchange = update;
    checks.push(box);
    const label = node("label","","page");
    label.append(box,node("b",(i+1)+"쪽"),node("span",
      (source.warnings.includes(i+1) ? "⚠ " : "")+excerpt));
    result.append(label);
  }
  for (const button of [all,none]) button.onclick = () => {
    checks.forEach(box => box.checked = button === all);
    update();
  };
  update();
  if (mobile.matches) configure(false);
}

async function inspect(file, auto=false, builtIn=false) {
  if (hosted && file && !builtIn) {
    if (hosted==="vercel" && file.size>2097152) return report(new Error("개인 서버에서는 최대 2 MiB입니다."));
    if (!confirm("교재 전체와 파일명이 개인 서버로 전송됩니다. 본인이 만든 자료만 허용합니다. 문제집·답지·개인 자료는 로컬판에서 사용하세요. 계속할까요?")) return;
  }
  reset();
  clearNotes();
  resetReader();
  el("reference").disabled = true;
  source = null;
  el("controls").disabled = true;
  el("go").disabled = el("preview").disabled = true;
  el("pages").value = "all";
  el("focus").value = "";
  title("교재 불러오기","SOURCE INDEX");
  el("filename").textContent = "학습 자료";
  el("status").textContent = "교재를 읽고 있습니다…";
  el("bar").value = 1;
  try {
    const sample = !file;
    if (sample) {
      el("file").value = "";
      const response = await fetch("/sample");
      if (!response.ok) throw new Error("예제 파일을 찾지 못했습니다.");
      file = new File([await response.blob()], "mechanics.md");
    }
    if (!file.size || file.size > 16777216) throw new Error("16 MiB 이하의 비어 있지 않은 파일을 선택하세요.");
    const data = await new Promise((resolve,reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(reader.result.split(",")[1]);
      reader.onerror = () => reject(new Error("파일을 읽지 못했습니다."));
      reader.readAsDataURL(file);
    });
    const input = {name:file.name,data};
    const info = await post("/study",{...input,mode:"inspect"});
    source = {...input,...info,sample};
    source.selection = parseSelection("all");
    el("reference").disabled = false;
    el("filename").textContent = sample ? "예제 교재　/　일반물리학" : file.name;
    el("go").disabled = el("preview").disabled = false;
    if (auto) el("pages").value = "1-2";
    else preview();
  } catch (error) {
    el("bar").value = 0;
    report(error);
    configure(true);
  } finally {
    el("controls").disabled = false;
  }
  if (auto && source) await generate(true);
}

function snapshotNote() {
  const exercise=el("scratch").closest(".exercise");
  if (!exercise) return;
  const preview=node("div","","note-snapshot");
  if(el("memo").value) preview.append(node("p",el("memo").value));
  if(!el("undo").disabled) {
    const source=el("ink");
    const canvas=node("canvas");
    canvas.width=Math.min(1000,source.width);
    canvas.height=Math.round(source.height*canvas.width/source.width);
    canvas.getContext("2d").drawImage(source,0,0,canvas.width,canvas.height);
    preview.append(canvas);
  }
  if(preview.childElementCount) exercise.append(preview);
}

function paginate(copy,block,english) {
  const groups=[...copy.querySelectorAll(".exercise")];
  if (!groups.length) return;
  const total=Math.ceil(groups.length/3);
  const bar=node("div","","turn-page");
  const before=action(english?"← Previous":"← 이전 쪽",null,"quiet");
  const after=action(english?"Next →":"다음 쪽 →",null,"quiet");
  const counter=node("span");
  let page=0;
  function go(next) {
    if(el("scratch").closest(".exercise")) {
      snapshotNote();
      restorePad();
      el("scratch").hidden=true;
    }
    page=next;
    groups.forEach((group,i)=>group.classList.toggle("other-page",Math.floor(i/3)!==page));
    before.disabled=page===0;
    after.disabled=page===total-1;
    counter.textContent=String(page+1).padStart(2,"0")+"  /  "+String(total).padStart(2,"0");
    el("pagefoot").textContent="WORKBOOK   ·   "+counter.textContent;
  }
  before.onclick=()=>{go(page-1);el("paper").scrollIntoView()};
  after.onclick=()=>{go(page+1);el("paper").scrollIntoView()};
  bar.append(before,counter,after);
  if(total>1) block.append(bar);
  go(0);
}

function showDocuments(docs,format,english) {
  restorePad();
  const workbook=docs.student && el("mode").value==="sheet";
  title(workbook?docs.student.preview.split("\n")[0]:(english ? "Study sheets" : "학습 자료"), workbook?"STUDY   /   WORKBOOK":"STUDY MATERIAL", format.toUpperCase());
  el("paper").classList.toggle("workbook",!!workbook);
  el("status").textContent = english ? "Ready to download" : "파일을 따로 저장할 수 있습니다.";
  el("bar").value = 3;
  for(const [role,item] of Object.entries(docs)) {
    const name = english ? role : roles[role] || role;
    const link = node("a",name+" · "+format.toUpperCase(),"download");
    link.prepend(icon("download"));
    link.download = role+"."+format;
    const bytes = Uint8Array.from(atob(item.bytes),c => c.charCodeAt(0));
    link.href = URL.createObjectURL(new Blob([bytes]));
    urls.push(link.href);
    const block = node("details","",role);
    block.open = role !== "teacher";
    const copy = node("div","","preview");
    let group = copy;
    const rows = item.preview.split("\n");
    for (const [index,line] of rows.entries()) {
      if(workbook && role==="student" && index===0) continue;
      const numbered = /^\d+\. /.test(line);
      if (numbered) {
        group=node("section","","exercise");
        copy.append(group);
      }
      const row=node("p","",numbered ? "item" : "");
      const pieces=item.typeset?.[index] || [{raw:line}];
      for (const part of pieces) {
        if (part.src) {
          const literal=node("span",part.raw,"math-source");
          literal.setAttribute("aria-hidden","true");
          row.append(literal);
          const wrapper=node("span","","equation");
          const image=node("img");
          image.alt=part.raw;
          image.title=part.raw;
          image.style.width=(part.width*0.51)+"em";
          image.src=part.src;
          image.onerror=()=>wrapper.replaceChildren(node("span",part.raw+" · 수식 확인","error"));
          wrapper.append(image);
          row.append(wrapper);
        } else row.append(part.raw);
        if (part.error) row.append(node("small"," · "+part.error+(part.src?" "+part.raw:""),"error"));
      }
      group.append(row);
      if(numbered && role==="student") {
        const target=group;
        const pen=action(english?"Work here":"여기에 풀기","pencil","write-here");
        pen.onclick=()=>{
          const key="doc:"+revision+":"+index;
          snapshotNote();
          target.querySelector(".note-snapshot")?.remove();
          target.append(el("scratch"));
          el("scratch").hidden=false;
          showNote(key);
          target.scrollIntoView({block:"nearest"});
        };
        row.prepend(pen);
      }
    }
    block.append(node("summary",name),copy);
    if (workbook && role==="student") paginate(copy,block,english);
    result.append(block,link);
  }
  if (docs.student && docs.teacher) editor(docs,format,english);
  el("scratch").hidden = !!workbook && !!result.querySelector(".write-here");
  showNote("doc:"+revision);
}

function question(card,index,english) {
  const item = node("div","","question");
  const line = node("span");
  for (const [i,part] of card.prompt.split("_____").entries()) {
    if (i) {
      const blank = node("span","","blank");
      blank.setAttribute("aria-label",english ? "blank" : "빈칸");
      blank.setAttribute("role","img");
      line.append(blank);
    }
    line.append(part);
  }
  item.append(node("strong",String(index+1).padStart(2,"0")+"."),line);
  result.append(item);
  if (source.sample && card.quote.startsWith("가속도는")) {
    const img = node("img","","diagram");
    img.src = "/motion.svg";
    img.alt = "같은 시간 간격마다 오른쪽으로 더 빠르게 움직이는 공";
    result.append(img);
  }
}

function round(cards,lang,level,auto=false) {
  const current = ++revision;
  const english = lang === "en";
  const t = (ko,en) => english ? en : ko;
  const misses = [];
  let index = 0;
  el("bar").max = cards.length;
  const skill = t({beginner:"입문",intermediate:"중급",advanced:"심화"}[level],level);

  function next() {
    result.replaceChildren();
    el("bar").value = index;
    if (index === cards.length) {
      title(t("학습 결과","Round complete"),"REVIEW",Math.round(100*(index-misses.length)/index)+"%");
      el("status").textContent = t("원문 일치","Matched")+"　"+(index-misses.length)+" / "+index;
      result.append(node("h3",misses.length ? t("다시 풀 문제","Review queue") : t("모두 맞혔습니다!","All correct!")));
      for(const card of misses) result.append(node("p","["+card.page+"] "+card.prompt));
      const retry = action(misses.length ? t("오답만 다시 풀기","Retry misses") : t("한 번 더 풀기","Repeat"),"arrow");
      retry.onclick = () => round(misses.length ? misses : cards,lang,level);
      result.append(retry);
      const notes = node("div","","past");
      for(const [i,card] of cards.entries()) {
        const view = action(t("풀이 노트 ","Note ")+(i+1),null,"quiet");
        view.onclick = () => {
          source.active = card.page;
          showNote(current+":"+i);
          el("pagefoot").textContent = "NOTE  /  "+(i+1);
          el("status").textContent = "["+card.page+"] "+card.prompt;
        };
        notes.append(view);
      }
      result.append(notes);
      return;
    }
    const card = cards[index];
    source.active = card.page;
    const chapter = source.sample ? ["운동과 힘","일과 에너지","Circuits"][card.page-1] : "";
    title(chapter || t("빈칸 채우기","Active recall"),"ACTIVE RECALL",
      String(index+1).padStart(2,"0")+" / "+String(cards.length).padStart(2,"0"),
      skill+"　·　"+t("교재 "+card.page+"쪽","Page "+card.page));
    el("status").textContent = t("빈칸에 들어갈 말을 교재의 표현으로 적어보세요.","Complete the gap using the wording in your material.");
    el("pagefoot").textContent = "NOTE  /  "+String(index+1).padStart(2,"0");
    el("scratch").hidden = false;
    showNote(current+":"+index);
    question(card,index,english);
    const form = node("form");
    const answer = node("input");
    answer.id = "answer";
    answer.autocomplete = "off";
    answer.maxLength = 500;
    answer.placeholder = t("답을 입력하세요","Your answer");
    const label = node("label",t("내 답","Answer"));
    label.htmlFor = "answer";
    const row = node("div","","answer-row");
    row.append(label,answer);
    const submit = action(t("정답 확인","Check answer"),"arrow");
    submit.type = "submit";
    submit.id = "check";
    const feedback = node("div");
    feedback.id = "feedback";
    feedback.hidden = true;
    feedback.setAttribute("aria-live","polite");
    const actions = node("div","","actions");
    if (level !== "advanced") {
      const hint = action(t("힌트 보기","Show hint"),null,"hint");
      hint.prepend(icon("bulb"));
      hint.onclick = () => {
        hint.textContent = t("첫 글자　","Starts with　")+card.answer[0]+"…";
        hint.disabled = true;
        answer.focus();
      };
      actions.append(hint);
    }
    actions.append(submit);
    form.append(row,feedback,actions);
    result.append(form);
    if (!auto && !mobile.matches && !matchMedia("(any-pointer: coarse)").matches) answer.focus({preventScroll:true});
    form.onsubmit = async event => {
      event.preventDefault();
      if (submit.disabled) return;
      if (answer.disabled) {
        index++;
        next();
        if (mobile.matches) el("heading").scrollIntoView();
        return;
      }
      answer.disabled = submit.disabled = true;
      try {
        const graded = await post("/check",{...card,page:String(card.page),response:answer.value,lang});
        if (current !== revision) return;
        if (!graded.ok) misses.push(card);
        actions.querySelector(".hint")?.remove();
        feedback.className = graded.ok ? "" : "wrong";
        feedback.append(node("b",graded.feedback+"　·　"+t("정답 ","Answer ")+card.answer),
          node("div","["+card.page+"] "+card.quote));
        feedback.hidden = false;
        el("bar").value = index+1;
        submit.replaceChildren(index+1===cards.length ? t("결과 보기","Results") : t("다음 문제","Next"),icon("arrow"));
      } catch (error) {
        if (current !== revision) return;
        answer.disabled = false;
        report(error);
      } finally {
        submit.disabled = false;
        if (current === revision) submit.focus({preventScroll:true});
      }
    };
  }
  next();
}

async function generate(auto=false) {
  if (!source) return;
  if (el("controls").disabled) return;
  for(const id of ["count","focus"]) {
    if (!el(id).checkValidity()) {
      configure(true);
      el(id).reportValidity();
      return;
    }
  }
  const pages = el("pages").value.replace(/\s+/g,"");
  if (!parseSelection(pages)) {
    report(new Error("쪽 범위를 확인하세요. Check pages 1–"+source.pages.length));
    configure(true);
    el("pages").focus();
    return;
  }
  reset();
  el("controls").disabled = true;
  el("status").textContent = "처리 중…";
  el("bar").value = 2;
  try {
    source.selection = parseSelection(pages);
    source.active = null;
    const args = {name:source.name,data:source.data,pages};
    for (const key of ["mode","level","count","focus","lang","format"]) args[key] = el(key).value;
    if (args.mode==="sheet") args.count="1";
    const data = await post("/study",args);
    if (data.cards) round(data.cards,args.lang,args.level,auto);
    else showDocuments(data.docs,args.mode === "deck" ? "tsv" : args.format,args.lang==="en");
    configure(false);
    if (!auto && mobile.matches) el("desk").scrollIntoView();
  } catch (error) {
    el("bar").value = 0;
    report(error);
    configure(true);
  } finally {
    el("controls").disabled = false;
  }
}

for(const span of document.querySelectorAll("[data-icon]")) span.replaceWith(icon(span.dataset.icon));
for(const option of el("mode").options) {
  const button = action(option.textContent,null,"");
  button.dataset.mode = option.value;
  button.prepend(icon(modes[option.value]));
  button.onclick = () => { el("mode").value = option.value; options(); };
  el("choices").append(button);
}
el("toggle").onclick = () => configure(el("toggle").getAttribute("aria-expanded") !== "true");
el("file").onchange = () => { const file = el("file").files[0]; el("file").value = ""; if(file) inspect(file); };
el("math-sample").onclick = async () => {
  try {
    const response=await fetch("/math-sample");
    if (!response.ok) throw new Error("수학 예제 파일을 확인하세요.");
    el("mode").value="sheet";
    options();
    await inspect(new File([await response.blob()],"미적분과 선형대수.txt"),false,true);
    if (source) {
      const token=revision;
      const key=await fetch("/math-key");
      if(!key.ok) throw new Error("예제 해설을 확인하세요.");
      const fmt=el("format").value;
      const data=await post("/revise",{format:fmt,student:source.texts[0],teacher:await key.text()});
      if(token!==revision) return;
      reset();
      showDocuments(data.docs,fmt,false);
      configure(false);
    }
  } catch(error) { report(error); }
};
el("sample").onclick = () => inspect(null);
el("preview").onclick = preview;
el("go").onclick = () => generate();
el("mode").onchange = options;
el("help").onclick = () => el("guide").showModal();
el("print").onclick = () => window.print();
el("zoom").onclick = () => {
  const active = document.body.classList.toggle("focus");
  el("zoom").setAttribute("aria-pressed",String(active));
  el("zoom").querySelector("span").textContent = active ? "설정 표시" : "집중 모드";
};
document.addEventListener("keydown",event => {
  if (event.key === "Escape" && !el("guide").open && document.body.classList.contains("focus")) el("zoom").click();
});
for(const type of ["dragover","dragleave","drop"]) el("drop").addEventListener(type,event => {
  event.preventDefault();
  el("drop").classList.toggle("active",type==="dragover");
  if(type==="drop" && !el("controls").disabled && event.dataTransfer.files.length) inspect(event.dataTransfer.files[0]);
});
installReader(() => source,post);
options();
inspect(null,true);

function editor(docs,format,english) {
  const panel=node("details","","editor");
  panel.append(node("summary",english?"Instructor editor":"강사 편집"));
  panel.append(node("p",english?"Review question numbers and key after changes. Example  [[\\frac{1}{2}]] · Check flagged formulas before use.":"난이도에 맞게 문항을 고치고 번호와 해설을 함께 확인하세요. 수정 후 자동 검산은 없습니다. 본문 예시  [[\\frac{1}{2}]] · 한 줄에 수식 하나를 권장합니다. 수식 확인 표시가 있으면 원문을 고치세요."));
  const fields={};
  for (const role of ["student","teacher"]) {
    const label=node("label",english?role:roles[role]);
    const field=node("textarea");
    field.rows=8;
    field.maxLength=30000;
    field.value=docs[role].preview;
    fields[role]=field;
    label.append(field);
    panel.append(label);
  }
  const apply=action(english?"Rebuild both files":"두 파일 다시 만들기");
  apply.onclick=async () => {
    const token=revision;
    apply.disabled=true;
    try {
      const data=await post("/revise",{format,student:fields.student.value,teacher:fields.teacher.value});
      if (token!==revision) return;
      urls.forEach(url=>URL.revokeObjectURL(url));
      urls.length=0;
      restorePad();
      revision++;
      result.replaceChildren();
      showDocuments(data.docs,format,english);
      el("status").textContent=english?"Edited · check answers manually":"강사 편집본 · 정답과 번호를 직접 확인하세요.";
    } catch(error) {
      if (token===revision) report(error);
    } finally { apply.disabled=false; }
  };
  panel.append(apply);
  result.append(panel);
}
