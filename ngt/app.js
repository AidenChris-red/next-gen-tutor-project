"use strict";

const el = id => document.getElementById(id);
const result = el("result");
const urls = [];
let source = null;
let revision = 0;

function node(tag, content, className = "") {
  const item = document.createElement(tag);
  item.textContent = content;
  item.className = className;
  return item;
}

function reset() {
  revision++;
  urls.forEach(url => URL.revokeObjectURL(url));
  urls.length = 0;
  result.replaceChildren();
  el("status").className = "";
  el("bar").max = 3;
  el("bar").value = 0;
}

function report(error) {
  el("status").className = "error";
  el("status").textContent = error.message;
}

async function post(path, args) {
  const res = await fetch(path, {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify(args)
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || "Request failed");
  return data;
}

function options() {
  const mode = el("mode").value;
  const live = mode === "recall";
  el("export").hidden = live || mode === "deck";
  el("filter").hidden = ["worked", "paper"].includes(mode);
  el("level").disabled = ["lookup", "paper"].includes(mode);
  el("count").max = ["worked", "paper"].includes(mode) ? 30 : 50;
  el("go").textContent = live ? "문제 시작 · Start →" : "자료 만들기 · Generate →";
}

async function inspect(sample) {
  reset();
  source = null;
  el("controls").disabled = true;
  el("go").disabled = true;
  el("pages").value = "all";
  el("focus").value = "";
  el("heading").textContent = "교재 미리보기 · Preview";
  el("status").textContent = "교재를 읽고 있습니다…";
  el("bar").value = 1;
  try {
    let file = el("file").files[0];
    if (sample) {
      el("file").value = "";
      const response = await fetch("/sample");
      if (!response.ok) throw new Error("Sample unavailable");
      file = new File([await response.blob()], "mechanics.md");
    }
    if (!file || !file.size || file.size > 16777216) {
      throw new Error("파일 선택 / Choose a nonempty file ≤ 16 MiB");
    }
    const data = await new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(reader.result.split(",")[1]);
      reader.onerror = () => reject(new Error("Read failed"));
      reader.readAsDataURL(file);
    });
    const input = {name: file.name, data};
    const {pages} = await post("/study", {...input, mode: "inspect"});
    source = input;
    el("go").disabled = false;
    el("status").textContent = file.name + "　·　" + pages.length + " 쪽 / pages";
    el("bar").value = 2;
    result.append(node("pre", pages.map((p, i) => (i + 1) + "　" + p).join("\n\n")));
  } catch (error) {
    el("bar").value = 0;
    report(error);
  } finally {
    el("controls").disabled = false;
  }
}

function showDocuments(docs, format) {
  el("heading").textContent = "결과물 · Downloads";
  el("status").textContent = "완료 / Ready";
  el("bar").value = 3;
  for (const [role, item] of Object.entries(docs)) {
    const link = node("a", "↓ " + role + "." + format);
    link.download = role + "." + format;
    const bytes = Uint8Array.from(atob(item.bytes), c => c.charCodeAt(0));
    link.href = URL.createObjectURL(new Blob([bytes]));
    urls.push(link.href);
    const block = node("details", "");
    block.open = role !== "teacher";
    block.append(node("summary", role), node("pre", item.preview));
    result.append(block, link);
  }
}

function round(cards, lang, level) {
  const current = revision;
  const t = (ko, en) => lang === "ko" ? ko : en;
  const misses = [];
  let index = 0;
  el("heading").textContent = t("기억에서 꺼내기", "Active recall");
  el("bar").max = cards.length;

  function next() {
    result.replaceChildren();
    el("bar").value = index;
    if (index === cards.length) {
      el("heading").textContent = t("학습 결과", "Round complete");
      el("status").textContent = t("원문 일치", "Matched") + "　" +
        (index - misses.length) + " / " + index;
      result.append(node("h3", misses.length ?
        t("다시 풀 문제", "Review queue") : t("모두 맞혔습니다!", "All correct!")));
      for (const card of misses) {
        result.append(node("p", "[" + card.page + "] " + card.prompt));
      }
      const retry = node("button", misses.length ?
        t("오답만 다시 풀기", "Retry misses") : t("한 번 더 풀기", "Repeat"));
      retry.onclick = () => round(misses.length ? misses : cards, lang, level);
      result.append(retry);
      return;
    }
    const card = cards[index];
    el("status").textContent = source.name + "　·　" + (index + 1) + " / " + cards.length;
    const form = node("form", "");
    const answer = node("input", "");
    answer.id = "answer";
    answer.autocomplete = "off";
    answer.maxLength = 500;
    answer.placeholder = t("빈칸에 들어갈 말", "Missing phrase");
    const label = node("label", t("내 답", "Your answer"));
    label.append(answer);
    const submit = node("button", t("답 확인", "Check answer"));
    submit.id = "check";
    const feedback = node("div", "");
    feedback.id = "feedback";
    feedback.hidden = true;
    feedback.setAttribute("aria-live", "polite");
    form.append(label);
    if (level !== "advanced") {
      const hint = node("button", t("힌트 보기", "Show hint"), "secondary");
      hint.type = "button";
      hint.onclick = () => {
        hint.replaceWith(node("p", t("첫 글자", "Starts with") + "　" + card.answer[0] + "…"));
        answer.focus();
      };
      form.append(hint);
    }
    form.append(feedback, submit);
    result.append(node("span", t("교재 ", "Page ") + card.page + t("쪽", ""), "tag"),
      node("div", card.prompt, "question"), form);
    answer.focus({preventScroll: true});
    form.onsubmit = async event => {
      event.preventDefault();
      if (submit.disabled) return;
      if (answer.disabled) {
        index++;
        next();
        return;
      }
      answer.disabled = submit.disabled = true;
      try {
        const graded = await post("/check", {...card, page: String(card.page),
          response: answer.value, lang});
        if (current !== revision) return;
        if (!graded.ok) misses.push(card);
        form.querySelector(".secondary")?.remove();
        feedback.className = graded.ok ? "" : "wrong";
        feedback.replaceChildren(node("b", graded.feedback),
          node("div", t("정답　", "Answer　") + card.answer),
          node("div", "[" + card.page + "] " + card.quote));
        feedback.hidden = false;
        el("bar").value = index + 1;
        submit.textContent = index + 1 === cards.length ?
          t("결과 보기", "Results") : t("다음 문제 →", "Next →");
      } catch (error) {
        if (current !== revision) return;
        answer.disabled = false;
        report(error);
      } finally {
        submit.disabled = false;
        if (current === revision) submit.focus({preventScroll: true});
      }
    };
  }
  next();
}

async function generate() {
  if (!source || !el("count").reportValidity()) return;
  reset();
  el("controls").disabled = true;
  el("status").textContent = "처리 중 / Processing…";
  el("bar").value = 2;
  try {
    const args = {...source};
    for (const key of ["mode", "level", "pages", "count", "focus", "lang", "format"]) {
      args[key] = el(key).value;
    }
    const data = await post("/study", args);
    if (data.cards) round(data.cards, args.lang, args.level);
    else showDocuments(data.docs, args.mode === "deck" ? "tsv" : args.format);
    if (matchMedia("(max-width: 790px)").matches) {
      el("heading").scrollIntoView({block: "start"});
    }
  } catch (error) {
    el("bar").value = 0;
    report(error);
  } finally {
    el("controls").disabled = false;
  }
}

el("file").onchange = () => inspect(false);
el("sample").onclick = () => inspect(true);
el("go").onclick = generate;
el("mode").onchange = options;
options();
