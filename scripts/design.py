"""Self-contained theme-aware visual cards for the profile. No network or dependencies."""
import base64
import hashlib
import html
import re
import textwrap
from pathlib import Path

PALETTES = {
    "light": {"bg":"#f8f3ed","paper":"#f0e6d9","rule":"#ddcdbb","ink":"#302720","muted":"#68564b","accent":"#a74d2b","pale":"#ead9cb","glass":"#fdfaf5","merge":"#6a437d","merge_bg":"#eee3f1","open":"#276745","open_bg":"#e1eee2","draft":"#66594f","draft_bg":"#e9e1d8"},
    "dark": {"bg":"#201c19","paper":"#2b211c","rule":"#50392e","ink":"#f7eadd","muted":"#c9b4a4","accent":"#f0a273","pale":"#39291f","glass":"#2c2420","merge":"#d1a8ee","merge_bg":"#3c2945","open":"#a1d8ac","open_bg":"#263b2e","draft":"#d8c5b2","draft_bg":"#38302a"}
}
SANS = "Arial, Helvetica, sans-serif"
SERIF = "Georgia, 'Times New Roman', serif"
MONO = "Consolas, 'Courier New', monospace"

def esc(v):
    # Reject characters XML 1.0 cannot represent in an SVG.
    v = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]", "", str(v))
    return html.escape(v, quote=True)

def compact(v):
    return " ".join(str(v).split())

def svg(w,h,title,desc,body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {w} {h}" role="img" aria-labelledby="title desc"><title id="title">{esc(title)}</title><desc id="desc">{esc(desc)}</desc>{body}</svg>\n'

def t(x,y,s,size,fill,font=SANS,weight="400",extra=""):
    return f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" fill="{fill}" font-weight="{weight}" {extra}>{esc(s)}</text>'

def rect(x,y,w,h,fill,stroke="none",rx=0):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}"/>'

def line(x1,y1,x2,y2,stroke,sw=1):
    return f'<path d="M{x1} {y1}L{x2} {y2}" stroke="{stroke}" stroke-width="{sw}" fill="none"/>'

def arrow(x,y,color):
    return f'<path d="M{x} {y+12}l12 -12m-9 0h9v9" fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>'

def dot(x,y,r,color):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}"/>'

def image(data,x,y,w,h):
    return f'<image x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="xMidYMid slice" xlink:href="data:image/jpeg;base64,{data}"/>'

def art_data(root, name):
    if not re.fullmatch(r"[a-z0-9-]+",name):
        raise ValueError("Invalid illustration key")
    return base64.b64encode((root/".github/assets/art"/(name+".jpg")).read_bytes()).decode("ascii")

def wrap(s, width, lines):
    result = textwrap.wrap(compact(s), width=width, break_long_words=True, break_on_hyphens=False)
    if len(result)>lines:
        result=result[:lines]
        result[-1]=result[-1].rstrip(" .")[:max(1,width-1)]+"…"
    return result

def gradient(name, start, end):
    return f'<linearGradient id="{name}"><stop offset="0" stop-color="{start}"/><stop offset="1" stop-color="{end}" stop-opacity="0"/></linearGradient>'

def hero(theme,art):
    p=PALETTES[theme]; w,h=1080,360
    b='<defs><clipPath id="frame"><rect x="1" y="1" width="1078" height="358" rx="17"/></clipPath><clipPath id="art"><rect x="604" y="0" width="476" height="360"/></clipPath></defs>'
    b+=rect(1,1,1078,358,p["bg"],p["rule"],17)
    b+='<g clip-path="url(#frame)">'
    b+='<g clip-path="url(#art)">'+image(art,604,0,476,360)+'</g>'
    b+=f'<path d="M604 0V360" stroke="{p["rule"]}" stroke-width="1"/>'
    b+=line(43,43,86,43,p["accent"],3)
    b+=t(43,76,"SOFTWARE ENGINEERING",16,p["accent"],SANS,"700",'letter-spacing="3"')
    b+=t(40,151,"Anuj",79,p["ink"],SERIF,"400",'letter-spacing="-2"')
    b+=t(40,222,"Wankhede.",79,p["ink"],SERIF,"400",'letter-spacing="-2"')
    b+=t(43,264,"Open source · C++ · Python · AI systems",23,p["muted"])
    b+=line(43,287,558,287,p["rule"])
    b+=f'<circle cx="51" cy="320" r="6" fill="{p["accent"]}"/><circle class="pulse" cx="51" cy="320" r="10" fill="none" stroke="{p["accent"]}" stroke-width="1.3"/>'
    b+=t(70,326,"Open to remote opportunities",20,p["ink"],SANS,"600")
    b+=f'<style>.pulse{{animation:ping 3s ease-out infinite;transform-origin:51px 320px}}@keyframes ping{{0%,25%{{opacity:.75;transform:scale(.8)}}100%{{opacity:0;transform:scale(1.6)}}}}@media(prefers-reduced-motion:reduce){{.pulse{{animation:none}}}}</style>'
    b+='</g>'
    return svg(w,h,"Anuj Wankhede","Software engineering. Open source, C++, Python, AI systems. Open to remote opportunities.",b)

def button(theme,label,kind):
    p=PALETTES[theme]; w=176; h=48
    b=rect(1,1,w-2,h-2,p["paper"],p["rule"],10)
    # Use distinct functional symbols (not brand marks).
    if kind=="email":
        b+=f'<path d="M15 16h19v14H15zM15 16l9.5 8 9.5-8" fill="none" stroke="{p["accent"]}" stroke-width="1.7" stroke-linejoin="round"/>'
    elif kind=="linkedin":
        b+=f'<path d="M15 28v-10m0-4v-1m7 15V18m0 4c0-6 11-6 11 0v6" fill="none" stroke="{p["accent"]}" stroke-width="2" stroke-linecap="round"/>'
    else:
        b+=f'<path d="M21 16l-8 8 8 8m9-16 8 8-8 8" stroke="{p["accent"]}" fill="none" stroke-width="1.7" stroke-linecap="round"/>'
    b+=t(46,30,label,17,p["ink"],SANS,"600")
    b+=arrow(146,17,p["accent"])
    return svg(w,h,label,label+" link",b)

def pr_card(theme, pr, state, date_text, note=""):
    p=PALETTES[theme]; w,h=1080,142
    status="MERGED" if state=="merged" else ("DRAFT" if pr.get("draft") else "OPEN")
    key="merge" if status=="MERGED" else ("draft" if status=="DRAFT" else "open")
    repo=pr["repo"]+" #"+str(pr["number"])
    title=compact(pr["title"])
    b=rect(1,1,w-2,h-2,p["bg"],p["rule"],13)
    b+=rect(15,15,92,112,p["paper"],"none",10)
    c=p[key]
    # Branch/merge glyph is a meaningful status icon.
    if state=="merged":
        b+=f'<path d="M46 39v59m0-35c0 17 23 17 31 6" stroke="{c}" fill="none" stroke-width="3.2" stroke-linecap="round"/>'
        b+=dot(46,37,6,c)+dot(46,99,6,c)+dot(79,66,6,c)
    else:
        b+=f'<path d="M46 40v59m31-59v19c0 15-12 16-16 16" stroke="{c}" fill="none" stroke-width="3.2" stroke-linecap="round"/>'
        b+=dot(46,37,6,c)+dot(46,99,6,c)+dot(77,37,6,c)
    b+=t(128,42,wrap(repo,49,1)[0],22,p["accent"],MONO,"700")
    # Two lines at most; the clickable image alt and expanded list retain the full title.
    title_lines=wrap(title,55,2)
    for i,s in enumerate(title_lines):
        b+=t(128,77+i*27,s,24,p["ink"],SANS,"600")
    if len(title_lines)==1 and note:
        b+=t(128,108,wrap(note,72,1)[0],18,p["muted"])
    b+=line(861,18,861,124,p["rule"])
    b+=rect(882,25,168,35,p[key+"_bg"],"none",8)
    b+=dot(899,43,4,c)+t(913,49,status,16,c,SANS,"700",'letter-spacing="1"')
    b+=t(883,86,date_text,17,p["muted"],SANS,"400")
    b+=t(883,114,"View pull request",17,p["accent"],SANS,"600")+arrow(1039,101,p["accent"])
    return svg(w,h,repo+" — "+status, title+" · "+date_text+(" · "+note if note else ""),b)

def project_card(theme, project, meta, art):
    p=PALETTES[theme]; w,h=540,292
    b='<defs><clipPath id="frame"><rect x="1" y="1" width="538" height="290" rx="15"/></clipPath><clipPath id="panel"><rect x="278" y="0" width="262" height="292"/></clipPath></defs>'
    b+=rect(1,1,w-2,h-2,p["bg"],p["rule"],15)
    b+='<g clip-path="url(#frame)"><g clip-path="url(#panel)">'+image(art,278,0,262,292)+'</g></g>'
    b+=line(278,1,278,291,p["rule"])
    category=project["category"].upper()+(" · ARCHIVED" if meta.get("archived") else "")
    for i,item in enumerate(wrap(category,24,2)):
        b+=t(20,32+i*17,item,13,p["accent"],SANS,"700",'letter-spacing="1"')
    b+=t(18,92,project["name"],34,p["ink"],SERIF,"400")
    for i,item in enumerate(wrap(project["short"],26,3)):
        b+=t(20,126+i*23,item,18,p["muted"])
    b+=line(20,197,258,197,p["rule"])
    for i,item in enumerate(wrap(project["card_stack"],24,2)):
        b+=t(20,221+i*17,item,15,p["accent"],MONO,"600")
    b+=t(20,269,"Explore repository",17,p["ink"],SANS,"600")+arrow(242,255,p["accent"])
    return svg(w,h,project["name"],project["description"]+" · "+project["stack"],b)

def toolkit(theme):
    p=PALETTES[theme];w,h=1080,224
    b=rect(1,1,w-2,h-2,p["bg"],p["rule"],13)
    cols=[
        ("01","SYSTEMS","C++ · Python · Java","DSA · OOP · Git"),
        ("02","INTELLIGENCE","RAG · MCP · LangChain","LangGraph · graph retrieval"),
        ("03","BACKEND & DATA","FastAPI · SQL · Firebase","Qdrant · Neo4j · Pydantic")
    ]
    for i,(num,label,l1,l2) in enumerate(cols):
        x=29+i*354
        if i:b+=line(x-14,22,x-14,202,p["rule"])
        b+=rect(x,23,50,37,p["paper"],p["rule"],7)
        # Functional group label symbol, not a decorative statistic.
        if i==0:
            b+=f'<path d="M{x+17} 33l-8 8 8 8m16-16 8 8-8 8" fill="none" stroke="{p["accent"]}" stroke-width="2"/>'
        elif i==1:
            b+=f'<path d="M{x+12} 42h26m-13-10v20" stroke="{p["accent"]}" stroke-width="1.4"/>'
            for dx,dy in ((12,42),(38,42),(25,31),(25,53)):b+=dot(x+dx,dy,3,p["accent"])
        else:
            b+=f'<ellipse cx="{x+25}" cy="33" rx="13" ry="5" fill="none" stroke="{p["accent"]}" stroke-width="1.5"/><path d="M{x+12} 33v17c0 7 26 7 26 0V33M{x+12} 41c0 7 26 7 26 0" fill="none" stroke="{p["accent"]}" stroke-width="1.5"/>'
        b+=t(x,94,label,16,p["accent"],SANS,"700",'letter-spacing="1.4"')
        b+=t(x,130,l1,21,p["ink"],SANS,"600")
        b+=t(x,161,l2,18,p["muted"])
    b+=line(29,178,1050,178,p["rule"])
    b+=t(29,205,"ENGINEERING PRACTICE",15,p["accent"],SANS,"700",'letter-spacing="1.2"')+t(263,205,"Regression testing · CMake · GitHub Actions",18,p["ink"])
    return svg(w,h,"Engineering toolkit","Systems: C++, Python, Java, DSA, OOP, Git. AI: RAG, MCP, LangChain, LangGraph, graph retrieval. Backend: FastAPI, SQL, Firebase, Qdrant, Neo4j, Pydantic. Engineering practice: regression tests, CMake, GitHub Actions.",b)

def hero_mobile(theme,art):
    p=PALETTES[theme]; w,h=540,384
    b='<defs><clipPath id="frame"><rect x="1" y="1" width="538" height="382" rx="14"/></clipPath></defs>'
    b+=rect(1,1,538,382,p["bg"],p["rule"],14)
    b+='<g clip-path="url(#frame)">'+image(art,0,230,540,154)+'</g>'
    b+=line(0,230,540,230,p["rule"])
    b+=line(24,24,66,24,p["accent"],3)
    b+=t(24,54,"SOFTWARE ENGINEERING",16,p["accent"],SANS,"700",'letter-spacing="2"')
    b+=t(22,112,"Anuj Wankhede.",51,p["ink"],SERIF)
    b+=t(24,147,"Open source · C++ · Python · AI systems",18,p["muted"])
    b+=line(24,169,516,169,p["rule"])
    b+=dot(30,195,5,p["accent"])+t(45,202,"Open to remote opportunities",20,p["ink"],SANS,"600")
    return svg(w,h,"Anuj Wankhede","Software engineering, open source, C++, Python, AI systems. Open to remote opportunities.",b)

def pr_mobile(theme,pr,state,date_text,note=""):
    p=PALETTES[theme]; w,h=540,184
    status="MERGED" if state=="merged" else ("DRAFT" if pr.get("draft") else "OPEN")
    key="merge" if status=="MERGED" else ("draft" if status=="DRAFT" else "open")
    repo=pr["repo"]+" #"+str(pr["number"])
    title=compact(pr["title"])
    b=rect(1,1,w-2,h-2,p["bg"],p["rule"],13)
    b+=t(18,29,wrap(repo,42,1)[0],17,p["accent"],MONO,"700")
    for i,item in enumerate(wrap(title,39,3)):
        b+=t(18,59+i*25,item,22,p["ink"],SANS,"600")
    b+=line(18,133,522,133,p["rule"])
    b+=rect(18,145,110,27,p[key+"_bg"],"none",6)
    b+=dot(29,159,3.5,p[key])+t(41,164,status,14,p[key],SANS,"700")
    b+=t(141,164,date_text,15,p["muted"])
    b+=t(379,164,"View PR",16,p["accent"],SANS,"700")+arrow(502,150,p["accent"])
    return svg(w,h,repo+" — "+status,title+" · "+date_text+(" · "+note if note else ""),b)

def toolkit_mobile(theme):
    p=PALETTES[theme];w,h=540,320
    b=rect(1,1,w-2,h-2,p["bg"],p["rule"],13)
    for i,(label,l1,l2) in enumerate([
        ("SYSTEMS","C++ · Python · Java · SQL","DSA · OOP · Git"),
        ("INTELLIGENCE","RAG · MCP · LangChain","LangGraph · graph retrieval"),
        ("BACKEND & DATA","FastAPI · Firebase · Qdrant","Neo4j · Pydantic"),
    ]):
        y=23+i*83
        if i:b+=line(18,y-13,522,y-13,p["rule"])
        b+=t(18,y,label,14,p["accent"],SANS,"700",'letter-spacing="1.3"')
        b+=t(18,y+25,l1,21,p["ink"],SANS,"600")
        b+=t(18,y+48,l2,18,p["muted"])
    b+=line(18,262,522,262,p["rule"])
    b+=t(18,282,"ENGINEERING PRACTICE",14,p["accent"],SANS,"700")
    b+=t(18,306,"Regression tests · CMake · GitHub Actions",18,p["ink"])
    return svg(w,h,"Engineering toolkit","Systems, AI, backend and testing skills.",b)

def pr_stem(pr):
    key=f"{pr['repo']}#{pr['number']}"
    return "pr-"+hashlib.sha256(key.lower().encode()).hexdigest()[:16]

def project_stem(project):
    return "project-"+hashlib.sha256(project["repo"].lower().encode()).hexdigest()[:16]

def paired(stem,alt,width="100%",url=None,mobile=False):
    # Each picture is individually linked at the README layer, not inside an SVG.
    path=".github/assets/atelier/"+stem
    mobile_sources = f'<source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="{path}-mobile-dark.svg"><source media="(max-width: 600px)" srcset="{path}-mobile-light.svg">' if mobile else ""
    content = f'<picture>{mobile_sources}<source media="(prefers-color-scheme: dark)" srcset="{path}-dark.svg"><source media="(prefers-color-scheme: light)" srcset="{path}-light.svg"><img alt="{esc(alt)}" src="{path}-light.svg" width="{width}"></picture>'
    return f'<a href="{esc(url)}">{content}</a>' if url else content
