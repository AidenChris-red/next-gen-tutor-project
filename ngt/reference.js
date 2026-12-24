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
    const pdf = doc.name.toLowerCase().endsWith(".pdf");
    el("ref-image").hidden = !pdf;
    reader.showModal();
    show(pdf);
  };
  pages.onchange = () => show(imageMode);
  el("ref-image").onclick = () => show(true);
  el("ref-text").onclick = () => show(false);
  reader.onclose = release;
  const output = el("calculation");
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
        hint:event.submitter?.value || "no"
      });
      if (current === calcVersion) output.textContent = data.steps;
    } catch (error) {
      if (current === calcVersion) output.textContent = error.message;
    }
  };
}
