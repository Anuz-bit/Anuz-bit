<!-- HERO:START -->
<p><img src=".github/assets/turbo/hero.svg" width="100%" alt="Anuj Wankhede, software developer, agentic AI and open source, Pune. Animation: three bugs knock the letters of the name to the floor and three patches lift them back."></p>
<!-- HERO:END -->

**Anuj Wankhede.** I'm an IT student at VIT Pune (9.24 CGPA) who builds AI agents and fixes bugs in editors and terminals. I spent summer 2026 on a chatbot for farmers, and I join Siemens as an intern in summer 2027.

<a href="https://linkedin.com/in/anuj-wankhede"><img src=".github/assets/turbo/btn-linkedin.svg" alt="LinkedIn" height="39"></a>&nbsp;
<a href="mailto:anujwankhede1312@gmail.com"><img src=".github/assets/turbo/btn-email.svg" alt="Email" height="39"></a>&nbsp;
<a href="https://leetcode.com/u/Anuj1305"><img src=".github/assets/turbo/btn-leetcode.svg" alt="LeetCode" height="39"></a>&nbsp;
<a href="https://medium.com/@anujwankhede1312"><img src=".github/assets/turbo/btn-medium.svg" alt="Medium" height="39"></a>

<kbd>F1</kbd> [Code](#this-readme-runs-your-code) &nbsp; <kbd>F2</kbd> [Break](#break-this-readme) &nbsp; <kbd>F3</kbd> [Farm](#a-question-lands-on-a-farm) &nbsp; <kbd>F4</kbd> [Work](#projects) &nbsp; <kbd>F5</kbd> [Glasses](#glasses-that-wake-the-driver) &nbsp; <kbd>F6</kbd> [Skills](#skills)

## This README runs your code

If you learned C on a blue screen, you remember `graphics.h`. **Write a few lines, and they'll compile and run right here on my profile, with your name on them.** Make a mistake, and the compiler replies with the error.

<!-- RUN:START -->
<p><img src=".github/assets/turbo/run-3-815bdc93.svg" width="100%" alt="An old Turbo C++ screen compiles and draws programs written by visitors, one after another"></p>

<a href="https://github.com/Anuz-bit/Anuz-bit/issues/new?title=readme%3A+run&body=Change+the+code%2C+then+press+the+green+button.+It+will+compile+and+run+on+the+README+in+about+a+minute.%0A%0A%60%60%60cpp%0Acircle%28320%2C+240%2C+100%29%3B%0A%60%60%60"><img src=".github/assets/turbo/btn-run.svg" alt="Write code" height="39"></a> &nbsp;or start from: [Tunnel](https://github.com/Anuz-bit/Anuz-bit/issues/new?title=readme%3A+run&body=Change+the+code%2C+then+press+the+green+button.+It+will+compile+and+run+on+the+README+in+about+a+minute.%0A%0A%60%60%60cpp%0Afor+%28int+r+%3D+10%3B+r+%3C+400%3B+r+%2B%3D+12%29+%7B%0A++setcolor%28r+%2F+12+%25+15+%2B+1%29%3B%0A++circle%28320%2C+240%2C+r%29%3B%0A%7D%0A%60%60%60) · [Star](https://github.com/Anuz-bit/Anuz-bit/issues/new?title=readme%3A+run&body=Change+the+code%2C+then+press+the+green+button.+It+will+compile+and+run+on+the+README+in+about+a+minute.%0A%0A%60%60%60cpp%0Afor+%28int+a+%3D+0%3B+a+%3C+360%3B+a+%2B%3D+5%29+%7B%0A++setcolor%28a+%2F+5+%25+6+%2B+9%29%3B%0A++line%28320%2C+240%2C%0A+++++++320+%2B+230+%2A+cos%28a%29%2C+240+%2B+230+%2A+sin%28a%29%29%3B%0A%7D%0A%60%60%60) · [City at night](https://github.com/Anuz-bit/Anuz-bit/issues/new?title=readme%3A+run&body=Change+the+code%2C+then+press+the+green+button.+It+will+compile+and+run+on+the+README+in+about+a+minute.%0A%0A%60%60%60cpp%0Afor+%28int+x+%3D+0%3B+x+%3C+640%3B+x+%2B%3D+40%29+%7B%0A++int+h+%3D+80+%2B+random%28260%29%3B%0A++setfillstyle%28SOLID_FILL%2C+BLUE%29%3B%0A++bar%28x%2C+480+-+h%2C+x+%2B+36%2C+480%29%3B%0A++setfillstyle%28SOLID_FILL%2C+YELLOW%29%3B%0A++for+%28int+y+%3D+490+-+h%3B+y+%3C+470%3B+y+%2B%3D+20%29%0A++++if+%28random%282%29%29+bar%28x+%2B+8%2C+y%2C+x+%2B+16%2C+y+%2B+10%29%3B%0A%7D%0A%60%60%60)

3 programs so far. Latest from [Anuz-bit](https://github.com/Anuz-bit).
<!-- RUN:END -->

<details>
<summary>What the compiler understands</summary>

The screen is 640 × 480 with 16 colours, and `(0, 0)` is the top left corner.

| | |
| --- | --- |
| Draw | `line` `circle` `rectangle` `ellipse` `arc` `putpixel` `moveto` `lineto` `linerel` |
| Fill | `bar` `fillellipse`, after `setfillstyle(SOLID_FILL, RED)` |
| Style | `setcolor(YELLOW)` or `setcolor(14)`, `setlinestyle(0, 0, 3)` |
| Maths | `sin` `cos` `tan` `atan2` `sqrt` `pow` `abs` `floor` `ceil` `random(n)` `PI` |
| C | `int` `float` `for` `while` `if` `else` `break` `continue` `? :` and the usual operators |

`#include`, `void main()`, `initgraph` and `getch` are fine too, so your old lab programs may just work. There's no text output, and programs can have up to 900 characters and 1,500 shapes.

It's a [small C interpreter](tools/tinyc.py) I keep in this repo. Your code never touches a real compiler or a shell.

</details>

## Break this README

These are three real bugs I wrote patches for. Each window replays one of them. **Press a red button and that bug comes back on this page, for everyone,** until somebody repairs it. Break all three and my name falls off the top.

<!-- BUGS:START -->
### The paragraph that joined the wrong step

<p><img src=".github/assets/turbo/orca-fixed.svg" width="100%" alt="A paragraph snaps back under step 1, where it belongs."></p>

In Orca's editor, a paragraph typed after a nested list could end up inside the nested step. I reworked the Markdown tokenizer so it stays with the step it belongs to, and added nine regression cases. [stablyai/orca #86204](https://github.com/stablyai/orca/pull/86204) · **merged**

<a href="https://github.com/Anuz-bit/Anuz-bit/issues/new?title=readme%3A+break+list&body=Press+the+green+button+to+submit+this.+The+README+will+change+in+about+a+minute."><img src=".github/assets/turbo/btn-break.svg" alt="Break it" height="39"></a>

### The code block with no colours

<p><img src=".github/assets/turbo/bat-fixed.svg" width="100%" alt="A highlighter scans a YAML block and colours appear line by line."></p>

bat left YAML blocks inside Markdown uncoloured. Now they are highlighted, whether the label says `yaml`, `YML` or anything between, and the Markdown after them still renders correctly. [sharkdp/bat #4344](https://github.com/sharkdp/bat/pull/4344) · **merged**

<a href="https://github.com/Anuz-bit/Anuz-bit/issues/new?title=readme%3A+break+yaml&body=Press+the+green+button+to+submit+this.+The+README+will+change+in+about+a+minute."><img src=".github/assets/turbo/btn-break.svg" alt="Break it" height="39"></a>

### The cursor that fell out of the window

<p><img src=".github/assets/turbo/nvim-fixed.svg" width="100%" alt="A line wraps, the window scrolls one row and the cursor stays visible."></p>

In Neovim, when the bottom line wrapped, the cursor could end up below the window where you can't see it. My patch checks the scroll position again before drawing, with regression tests in Lua. [neovim/neovim #43503](https://github.com/neovim/neovim/pull/43503) · **closed**

<a href="https://github.com/Anuz-bit/Anuz-bit/issues/new?title=readme%3A+break+cursor&body=Press+the+green+button+to+submit+this.+The+README+will+change+in+about+a+minute."><img src=".github/assets/turbo/btn-break.svg" alt="Break it" height="39"></a>
<!-- BUGS:END -->

<details>
<summary>How the buttons work</summary>

Every button on this page opens a GitHub issue with the title filled in. Submit it, and a [workflow](.github/workflows/readme.yml) changes the page, replies and closes the issue, usually within a minute. Every night the README repairs itself and checks the status of my pull requests.

</details>

[See all my public pull requests](https://github.com/pulls?q=is%3Apr+author%3AAnuz-bit+is%3Apublic)

## A question lands on a farm

<p><img src=".github/assets/turbo/field.svg" width="100%" alt="Animation: a farmer's question falls on a field like rain. The nearest plants light up, water connects them in order, and the answer appears as four steps."></p>

At Shivrai Technologies (May to August 2026) I built Python services for a support chatbot that farmers can ask how to do something in the app. One search finds the passages closest to the question. A second follows the links between them, so the answer comes back as steps in the right order.

I also built an advisory agent there. It calls two tools over MCP, one for irrigation and one for crop disease, and turns the results into a single daily message.

## Projects

<a href="https://github.com/Anuz-bit/Combinatix"><img src=".github/assets/turbo/combinatix.svg" width="49%" alt="Combinatix: exact C++20 combinatorics"></a>
<a href="https://github.com/Anuz-bit/Clause-Sense"><img src=".github/assets/turbo/clausesense.svg" width="49%" alt="ClauseSense: contracts read as a graph"></a>
<a href="https://github.com/Anuz-bit/CREDIX"><img src=".github/assets/turbo/credix.svg" width="49%" alt="CREDIX: flags credit risk early"></a>
<a href="https://github.com/Anuz-bit/Invoice_IQ"><img src=".github/assets/turbo/invoiceiq.svg" width="49%" alt="InvoiceIQ: invoices in, clean data out"></a>

| Project | What it does | Built with |
| --- | --- | --- |
| [Combinatix](https://github.com/Anuz-bit/Combinatix) | Header-only library for exact factorials and combinatorics, with overflow checks | C++20, CMake |
| [ClauseSense](https://github.com/Anuz-bit/Clause-Sense) | Analyses contracts using their layout, vector search and a graph of clauses | Python, FastAPI, Qdrant, Neo4j, React |
| [CREDIX](https://github.com/Anuz-bit/CREDIX) | Hackathon prototype that predicts credit risk before a payment is missed, and explains why | Python, XGBoost, LightGBM, MLflow |
| [InvoiceIQ](https://github.com/Anuz-bit/Invoice_IQ) | Extracts invoice data with an LLM, validates it and catches duplicates | Python, FastAPI, Pydantic, SQLite |
| GridSync | Transformer maintenance records for Maharashtra's state electricity company, built in a team of five | Flutter, Firebase |

## Glasses that wake the driver

<p><img src=".github/assets/turbo/glasses.svg" width="100%" alt="Animation: a pair of eyes behind smart glasses droop and close, the frame flashes red with the words WAKE UP, and the eyes open."></p>

Smart glasses that notice a driver's eyes closing and sound an alert. Conference paper, AIDE 2025. Patent application filed in India, No. 202521056651.

## Skills

This block is labelled `YML`, in capitals, on purpose. Run `bat README.md` with [my patch](https://github.com/sharkdp/bat/pull/4344) and it lights up in your terminal too.

```YML
languages: [Python, C++, TypeScript, C, Java, SQL, Lua]
ai:
  agents: [LangChain, LangGraph, MCP]
  retrieval: [RAG, Qdrant, Neo4j]
backend: [FastAPI, Firebase, Pydantic]
practice: [regression testing, Git, CMake, GitHub Actions]
open_to: remote work
```
