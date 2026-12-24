// The same TeX input and SVG output run in the browser and the print worker.
import {mathjax} from "mathjax-full/js/mathjax.js";
import {TeX} from "mathjax-full/js/input/tex.js";
import {SVG} from "mathjax-full/js/output/svg.js";
import {liteAdaptor} from "mathjax-full/js/adaptors/liteAdaptor.js";
import {RegisterHTMLHandler} from "mathjax-full/js/handlers/html.js";
import "mathjax-full/js/input/tex/ams/AmsConfiguration.js";

const adaptor = liteAdaptor();
RegisterHTMLHandler(adaptor);
const input = new TeX({
  packages:["base","ams"], maxBuffer:2048, maxMacros:150,
  formatError:(_,error) => { throw error; }
});
const output = new SVG({fontCache:"none"});
const sheet = mathjax.document("", {InputJax:input, OutputJax:output});

export function formula(tex) {
  if (tex.length>240 || /\\(?:def|let|require|newcommand|label|tag|ref|href|style|html|class|cssId|includegraphics|unicode|color|bbox|rule|kern|space|hskip|vskip|raise|lower|smash|phantom|global|csname|expandafter|verb|input|write)|[<>%#]/i.test(tex)) return null;
  try {
    const svg = adaptor.firstChild(sheet.convert(tex,{display:true}));
    const xml = adaptor.outerHTML(svg);
    if (!xml.startsWith("<svg") || /merror|<script|<foreignObject|href=|<text/i.test(xml) || xml.length>160000) return null;
    const width=parseFloat(adaptor.getAttribute(svg,"width"));
    const height=parseFloat(adaptor.getAttribute(svg,"height"));
    if (!(width>0 && width<180 && height>0 && height<45)) return null;
    return {svg:xml,width,height};
  } catch { return null; }
}
