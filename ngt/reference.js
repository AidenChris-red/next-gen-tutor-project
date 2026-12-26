import {appendNotation} from "./notation.js";
const el = id => document.getElementById(id);
const reader = el("reader");
const pages = el("ref-pages");
const excerpt = el("excerpt");
let raster, version = 0, calcVersion = 0;

function release() {
  version++;
  if (raster) URL.revokeObjectURL(raster);
  raster = null;
  excerpt.replaceChildren();
}

export function resetReader() {
  release();
  calcVersion++;
  pages.replaceChildren();
  el("calculate").reset();
  el("calculation").textContent = "";
}

export function installReader(getSource, post) {
  let imageMode = false;
  async function show(image) {
    release();
    imageMode = image;
    const current = version;
    const doc = getSource();
    const number = Number(pages.value);
    el("ref-image").setAttribute("aria-pressed",String(image));
    el("ref-text").setAttribute("aria-pressed",String(!image));
    excerpt.scrollTo(0,0);
    if (!image) {
      excerpt.textContent = doc.texts[number-1] || "이 쪽에서 읽힌 글자가 없습니다.";
      return;
    }
    excerpt.textContent = "불러오는 중…";
    try {
      const data = await post("/page",{page:String(number), data:doc.data});
      if (current !== version) return;
      const img = new Image();
      img.alt = "교재 원본 "+number+"쪽";
      raster = URL.createObjectURL(new Blob([Uint8Array.from(atob(data.png),c => c.charCodeAt(0))],{type:"image/png"}));
      img.src = raster;
      img.title = "클릭하여 확대 또는 축소";
      img.onclick = () => img.classList.toggle("large");
      excerpt.replaceChildren(img);
    } catch (error) {
      if (current === version) excerpt.textContent = error.message;
    }
  }

  let reviewed=null;
  el("annotate").onclick=()=>{
    el("reference").click();
    if(reviewed!==el("scratch").parentElement) {
      el("calculate").reset();
      el("calculation").textContent="";
      calcVersion++;
      reviewed=el("scratch").parentElement;
    }
    el("my-work").hidden=false;
    el("written").textContent=el("memo").value;
    const ink=el("ink"), copy=el("my-ink");
    copy.hidden=el("undo").disabled;
    copy.width=ink.width; copy.height=ink.height;
    copy.getContext("2d").drawImage(ink,0,0);
    if(!el("steps").value && el("memo").value.trim()) el("steps").value=el("memo").value;
    el("expression").focus();
  };
  el("reference").onclick = () => {
    el("my-work").hidden=true;
    const doc = getSource();
    if (!doc) return;
    pages.replaceChildren();
    for (const n of doc.selection) {
      pages.add(new Option(n+"쪽"+(doc.warnings.includes(n) ? " ⚠" : ""),String(n)));
    }
    if (doc.selection.has(doc.active)) pages.value = String(doc.active);
    const pdf = document.documentElement.dataset.hosted!=="vercel" && doc.name.toLowerCase().endsWith(".pdf");
    el("ref-image").hidden = !pdf;
    reader.showModal();
    show(pdf);
  };
  pages.onchange = () => show(imageMode);
  el("ref-image").onclick = () => show(true);
  el("ref-text").onclick = () => show(false);
  reader.onclose = release;
  const output = el("calculation");
  if (!document.documentElement.dataset.hosted) {
    el("photo-area").hidden=false;
    const photo=el("photo"), status=el("photo-status"), review=el("photo-review");
    const clearPhoto=()=>{
      review.hidden=true;
      status.textContent="";
      el("draft").value="";
      photo.value="";
    };
    el("calculate").addEventListener("reset",clearPhoto);
    photo.onchange=async ()=>{
      review.hidden=true;
      const file=photo.files[0];
      if (!file) return clearPhoto();
      if(file.size>5*1024*1024) { status.textContent="5 MB 이내로 잘라 주세요."; return; }
      status.textContent="로컬에서 판독 중…";
      try {
        const data=await new Promise((resolve,reject)=>{
          const reader=new FileReader();
          reader.onload=()=>resolve(reader.result.split(",")[1]);
          reader.onerror=()=>reject(new Error("사진을 열 수 없습니다."));
          reader.readAsDataURL(file);
        });
        if(photo.files[0]!==file) return;
        const {lines}=await post("/steps-photo",{data});
        if(photo.files[0]!==file) return;
        const weak=lines.flatMap((r,i)=>r.weak?[i+1]:[]);
        status.textContent=lines.length ? "채점 전 모든 줄을 확인하세요. "+(weak.length?"판독 주의 행 "+weak.join(", "):"") : "판독 불가 · 직접 입력하세요.";
        el("draft").value=lines.map(r=>r.text).join("\n");
        review.hidden=!lines.length;
      } catch(error) { if(photo.files[0]===file) status.textContent=error.message; }
    };
    el("adopt").onclick=()=>{
      const steps=el("steps");
      const combined=[steps.value.trim(),el("draft").value.trim()].filter(Boolean).join("\n");
      if(combined.length>1452 || combined.split("\n").length>12) { status.textContent="풀이를 12줄 이내로 줄이세요.";return; }
      steps.value=combined;
      clearPhoto();
      steps.dispatchEvent(new Event("input",{bubbles:true}));
      steps.focus();
    };
  }
  el("calculate").oninput = () => {
    calcVersion++;
    output.textContent = "";
  };
  el("calculate").onsubmit = async event => {
    event.preventDefault();
    const current = ++calcVersion;
    output.textContent = "계산 중…";
    try {
      const data = await post("/calculate", {
        steps:el("steps").value, retry:el("revision").value, problem: el("expression").value.trim(), answer:el("attempt").value.trim(),
        lang:el("lang").value, level:el("level").value,
        points:el("points").value, partial:el("partial").value, hint:event.submitter?.value || "yes"
      });
      if (current !== calcVersion) return;
      output.replaceChildren();
      if (!data.lines) output.textContent=data.steps;
      for(const parts of data.lines || []) {
        const row=document.createElement("span");
        const label=parts[0]?.raw || "";
        row.className="review-line";
        if (/^(단계 |Step )/.test(label)) row.classList.add("stage");
        if (/^(재풀이|Retry|참고 점수|Provisional score|변화|Change)/.test(label)) row.classList.add("mark");
        if (/^(처음 달라진|First inequivalent)/.test(label)) row.classList.add("mistake");
        appendNotation(row,parts);
        output.append(row);
      }
    } catch (error) {
      if (current === calcVersion) output.textContent = error.message;
    }
  };
}
