const paths = {
  help: "M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M9 9a3 3 0 1 1 4 3q-1 .4-1 2m0 3h.1",
  settings: "M3 7h4m4 0h10M3 17h11m4 0h3M7 7a2 2 0 1 0 4 0 2 2 0 1 0-4 0m7 10a2 2 0 1 0 4 0 2 2 0 1 0-4 0",
  upload: "M12 16V3m-5 5 5-5 5 5M4 14v5q0 2 2 2h12q2 0 2-2v-5",
  download: "M12 3v13m-5-5 5 5 5-5M4 15v4q0 2 2 2h12q2 0 2-2v-4",
  book: "M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14",
  down: "m6 9 6 6 6-6", right: "m9 5 7 7-7 7", arrow: "M3 12h17m-6-6 6 6-6 6",
  file: "M5 2h9l5 5v15H5zM14 2v6h5M9 12h6m-6 4h5",
  expand: "M3 9V3h6m6 0h6v6m0 6v6h-6m-6 0H3v-6",
  print: "M6 9V3h12v6M6 17H2V9h20v8h-4M6 14h12v7H6z",
  pencil: "M4 16 17 3l4 4L8 20l-5 1zM14 6l4 4",
  undo: "M9 4 3 10l6 6M3 10h11q7 0 7 9",
  notes: "M6 3h14v18H6zM3 7h5m-5 5h5m-5 5h5M11 8h5m-5 4h5",
  quiz: "M9 6h12M9 12h12M9 18h12M2 5l2 2 2-3M2 11l2 2 2-3M2 17l2 2 2-3",
  exam: "M8 4H4v17h16V4h-4M8 2h8v4H8zM8 11h8m-8 5h5",
  worked: "M4 6h7M7.5 2.5v7M14 6h7M5 15l5 5m0-5-5 5m10-6h6m-6 5h6",
  paper: "M19 10V3H4v18h8m-4-13h7m-7 4h3m9 4a4 4 0 1 1-8 0 4 4 0 1 1 8 0m-1 3 3 3",
  lookup: "M18 10a8 8 0 1 1-16 0 8 8 0 1 1 16 0m-2 6 6 6",
  deck: "M3 7V3h14M6 10V6h14M9 9h13v12H9z",
  bulb: "M9 17q0-2-2-4a7 7 0 1 1 10 0q-2 2-2 4zM10 21h4",
};
export function icon(key) {
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  const path = document.createElementNS(ns, "path");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("aria-hidden", "true");
  svg.classList.add("icon");
  path.setAttribute("d", paths[key]);
  svg.append(path);
  return svg;
}
