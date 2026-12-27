# Next Gen Tutor 3.1 on Agensi

## 3.1 candidate status

The small next-gen-tutor.zip is separate from the repository archive and the Vercel app. Local extraction and the standalone equation script were checked, including a sign error, --hint and teacher-defined points. The archive does not provide the web interface, browser typography, photo OCR or the Korean exam solver. No buyer-agent session, live tool discovery or paid integration has been verified. Do not publish until buyer-side testing and independent accuracy review are complete.

## Listing draft

**Next Gen Tutor — Source-Based STEM Study Coach**

Turn selected lecture pages into a guided study session in Korean or English. Start with a prerequisite check, follow the reasoning, and try a fresh problem. Ask for a student paper and an instructor key with page references. The included Python checker covers selected real equations and four SI calculations. Your agent labels unchecked answers and keeps outside references separate.

**Use cases**

- Prepare a mechanics quiz from slides 4–8 and reserve the answer key for a tutor.
- Diagnose a reversed force sign and try another example.
- Compare an explanation with a supporting passage, with optional public search after approval.

**Suggested price** $9 one-time as an introductory test. This reflects a narrow checker and a reusable bilingual workflow. No subscription is proposed. Validate willingness to pay with instructors before changing price. Optional tools are charged separately by Agensi. A buyer's agent may have its own costs.

**Requires** An Agensi-connected agent. Document reading depends on host file access. For automatic checks list Python 3.11+ and SymPy 1.14 individually under Requires. Without execution provide guided explanations with an unchecked label. No seller server, extra seller account or API key. No local desktop UI, persistent analytics or guaranteed Word/PDF generation in the skill. Never advertise live tool execution before a connected test.

## Evidence and setup

Reviewed [What you can sell](https://www.agensi.io/docs/what-you-can-sell), [Creator guide](https://www.agensi.io/learn/how-to-sell-skills-on-agensi), [Packaging](https://www.agensi.io/docs/packaging), [Writing tool steps](https://www.agensi.io/docs/skills-that-use-tools), [Tools in skills](https://www.agensi.io/docs/tools-in-skills), [MCP reference](https://www.agensi.io/docs/tools) and [sign-in](https://www.agensi.io/docs/mcp-server).

1. Follow [MCP setup](https://www.agensi.io/docs/mcp-setup) with the new Streamable HTTP connector https://mcp.agensi.io/mcp/auth and OAuth. No token belongs in this repo. In this environment the older public /mcp endpoint returned 33 entries for tools/list. A read-only find_tools search returned a sign-in requirement. No quote or paid execution was attempted.
2. After sign-in use find_tools with query and optionally kind or limit (1–25), then with tool set to a returned ID. Verify provider parameters, required fields, limits and example_request. Public catalog IDs below were observed on provider pages. They still require reconciliation with the connected account. No provider request schemas were obtained. Google lists Gemini media [tools](https://www.agensi.io/tools/google). A general tutoring endpoint for Gemini or Grok was not established. Neither is configured.
3. Build with `python package_skill.py`. Test the standalone checker and sample in the intended buyer agent. In Creator Dashboard choose Submit a Skill only after authorization. Upload next-gen-tutor.zip, inspect suggested tools, manually select missing ones and remove extras. Maximum 10. Choose at most the four below. On a live listing inspect skill_tools with skill_slug and reason. set_skill_tools replaces the list and must not be called casually.
4. Show the sanitized outgoing request first. After data consent use quote_tool with tool, skill_slug, request and reason. Use only the provider's discovered example structure, which may include pathParams, queryParams and body. Present the exact quote and payload. Wait for specific approval even if the account allows automatic spending. Only then use run_tool with quote_id, confirm true, price_usd and reason. Do not supply approve_token. Use check_job only for a returned pending job per its current schema. Stop on errors and unknown status. No silent retry or top-up.
5. Before release test denial, disconnection and a separately authorized small run with original inputs. Check citation support, expiry, actual spend, and the agent's removal of temporary code. An agent instruction alone cannot enforce a provider-side spending limit.

|Optional action|Public catalog identifier|Observed starting USD|
|---|---|---:|
|[Perplexity](https://www.agensi.io/tools/perplexity)|perplexity.web.answer.fast|0.013/call|
|[Exa](https://www.agensi.io/tools/exa)|exa.web.answer|0.0065/call|
|[ElevenLabs](https://www.agensi.io/tools/elevenlabs)|elevenlabs:text-to-speech|0.052/1,000 characters|
|[FLUX Schnell](https://www.agensi.io/tools/black-forest-labs)|replicate.image-gen.flux-schnell|0.0039/image|

A study session without enrichment uses zero paid tools. One Exa search, 1,000 narration characters and one image would total about $0.0624 at these displayed rates. Pricing can change. Only a fresh quote applies. Keep estimates out of SKILL.md.

The original 2.0 candidate was one root SKILL.md and five supporting text files. Website limits are 50 MB and 1,000 files. Agent upload limits are 5 MB and 100 text files. Delivery is text only. The independent checker is below the 20 KB script guideline and imports no sibling files. Bundled scripts cannot call Agensi tools. No upload, review, title reservation, ownership clearance by Agensi or listing activation has occurred.

## 2.1 candidate check

Rechecked the public MCP endpoint with tools/list. It returned 33 tools and the expected discovery, quoting and execution parameter names. Calling find_tools with the generic query “web search” and limit 1 returned a sign-in requirement. No buyer login, skill installation, quotation, provider execution or listing submission occurred. The 7,065-byte ZIP contains six text files. It excludes the desktop polynomial solver, OCR and classroom UI. The optional local proposal command works with a manually supplied file and is separate from Agensi.

## 3.0 review build

Rechecked the two linked official selling guides, packaging and tools-in-skills pages. Maximum ten tools. Website limit 50 MB and 1,000 files, agent upload 5 MB and 100 text files. The 11,907-byte candidate has seven UTF-8 entries including one root SKILL.md, two standalone scripts, three references with an original example and the MIT license. Both scripts are under 20 KB. The local desk, MathJax, DOCX renderer, OCR, proposal adapter, benchmarks and learner files are excluded.

The buyer agent can guide a transcription and use scripts/diagnose.py for provisional real linear and quadratic steps and final branches, given Python and SymPy. The skill cannot recognize handwriting automatically, verify arbitrary reasoning or reproduce the web desk. Without a runtime require manual review. In a buyer sandbox check loading, references, first error, correction, unsupported branch and a repeat attempt with no prior state. Test offline, denied and failed requests first. The ZIP and simulated workflow tests have passed locally. Buyer installation and live provider behavior remain unverified. Hold the listing until these checks and independent accuracy review pass.
