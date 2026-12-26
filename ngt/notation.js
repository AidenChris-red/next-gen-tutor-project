// The same isolated SVG format as the PDF worker. Never insert SVG markup as HTML.
function span(name,text="") {
  const item=document.createElement("span");
  item.className=name;
  item.textContent=text;
  return item;
}
export function appendNotation(row,pieces) {
  for (const part of pieces) {
    let imageData=part.src ? part : null;
    if (part.tex && window.TutorMath) {
      const rendered=window.TutorMath.formula(part.tex);
      if(rendered) {
        const svg=rendered.svg.replaceAll("currentColor","#192d2b");
        imageData={width:rendered.width,src:"data:image/svg+xml;charset=utf-8,"+encodeURIComponent(svg)};
      }
    }
    if (imageData) {
      const literal=span("math-source",part.raw);
      literal.setAttribute("aria-hidden","true");
      const wrapper=span(pieces.every(p=>p===part || !p.raw.trim())?"equation display-math":"equation");
      const image=new Image();
      image.alt=image.title=part.raw;
      image.style.width=(imageData.width*0.56)+"em";
      image.onerror=()=>wrapper.replaceChildren(span("error",part.raw+" · 수식 확인"));
      image.src=imageData.src;
      wrapper.append(image);
      row.append(literal,wrapper);
    } else row.append(part.raw);
    const error=part.error || (part.tex && !imageData && "수식 확인 / Math error");
    if(error) row.append(span("error"," · "+error+(imageData?" "+part.raw:"")));
  }
}
