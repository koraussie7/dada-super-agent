#!/usr/bin/env python3
"""Logseq MCP Bridge — headless Logseq MCP server for AI agents."""
import os, sys, json, re, hashlib, subprocess
from datetime import datetime, date
from pathlib import Path
from typing import Optional

VAULT = Path(os.path.expanduser("~/obsidian-vault"))
PAGES_DIR = VAULT / "pages"
JOURNALS_DIR = VAULT / "journals"
for d in [PAGES_DIR, JOURNALS_DIR, VAULT / "assets", VAULT / "templates", VAULT / "logseq"]:
    d.mkdir(parents=True, exist_ok=True)

def vault_md_files():
    files = []
    for f in VAULT.rglob("*.md"):
        rel = f.relative_to(VAULT)
        if any(p.startswith(".") for p in rel.parts): continue
        if f.parent.name == "logseq": continue
        if f.parent.name in ("assets", ".git"): continue
        files.append(f)
    return files

def to_id(text): return hashlib.md5(text.encode()).hexdigest()[:12]
def now_iso(): return datetime.now().isoformat()
def find_blocks(content):
    blocks, cur, lvl = [], [], 0
    for line in content.split("\n"):
        if line.strip().startswith("- ") or line.strip().startswith("* "):
            if cur: blocks.append({"level": lvl, "text": "\n".join(cur).strip()}); lvl = len(line)//2; cur = [line.strip()]
            else: lvl = len(line)//2; cur = [line.strip()]
        elif line.strip(): cur.append(line.strip())
    if cur: blocks.append({"level": lvl, "text": "\n".join(cur).strip()})
    return blocks
def md_title(c): m=re.search(r'^# (.+)',c,re.M); return m.group(1) if m else ""
def frontmatter(c):
    m=re.match(r'^---\n(.*?)\n---',c,re.DOTALL)
    if not m: return {}
    return {l.split(":")[0].strip():l.split(":",1)[1].strip().strip('"') for l in m.group(1).split("\n") if ":" in l}

def tool_list_pages():
    return [{"name":f.stem,"title":md_title(f.read_text() or "") or f.stem,"path":str(f.relative_to(VAULT)),"folder":str(f.parent.name)} for f in sorted(vault_md_files()) if f.parent.name!="journals"]

def tool_list_journals(days=30):
    return [{"date":f.stem,"path":str(f.relative_to(VAULT)),"word_count":len(f.read_text().split())} for f in sorted(VAULT.glob("journals/*.md"),reverse=True)[:days]]

def tool_read_page(path):
    fp=VAULT/path
    if not fp.exists() or not str(fp).startswith(str(VAULT)): return {"error":"Not found"}
    c=fp.read_text(); return {"path":path,"title":md_title(c)or fp.stem,"frontmatter":frontmatter(c),"blocks":find_blocks(c),"word_count":len(c.split()),"content":c[:5000]}

def tool_search(query, max_results=10):
    q=query.lower(); results=[]
    for f in vault_md_files():
        c=f.read_text() if f.exists() else ""
        if q in c.lower():
            lines=[l for l in c.split("\n") if q in l.lower()]
            results.append({"path":str(f.relative_to(VAULT)),"title":md_title(c)or f.stem,"folder":str(f.parent.name),"matches":len(lines),"snippets":[l.strip()[:200] for l in lines[:3]]})
    results.sort(key=lambda r:r["matches"],reverse=True); return results[:max_results]

def tool_create_page(name,content=""):
    safe=name.replace(" ","-").replace("/","-"); fp=PAGES_DIR/f"{safe}.md"
    if fp.exists(): return {"error":"Exists","path":str(fp.relative_to(VAULT))}
    fp.write_text(f"---\ntitle: {name}\ncreated: {now_iso()}\n---\n\n# {name}\n\n{content}\n"); return {"success":True,"path":str(fp.relative_to(VAULT)),"name":safe}

def tool_append_block(path,block_text,level=0):
    fp=VAULT/path
    if not fp.exists(): return {"error":"Not found"}
    with open(fp,"a") as f: f.write(f"\n{'  '*level}- {block_text}  \n  id:: {to_id(block_text)}\n")
    return {"success":True}

def tool_today_journal():
    t=date.today().isoformat(); fp=JOURNALS_DIR/f"{t}.md"
    if not fp.exists(): fp.write_text(f"---\ndate: {t}\n---\n\n# {t}\n\n")
    return {"path":str(fp.relative_to(VAULT)),"date":t}

def tool_tag_query(tag):
    results=[]
    for f in vault_md_files():
        c=f.read_text() if f.exists() else ""
        fm=frontmatter(c)
        if tag.lower() in fm.get("tags","").lower() or f"[[{tag}]]" in c:
            results.append({"path":str(f.relative_to(VAULT)),"title":md_title(c)or f.stem,"folder":str(f.parent.name)})
    return results

def tool_vault_stats():
    all_f=vault_md_files(); w=sum(len(f.read_text().split()) for f in all_f)
    return {"pages":len([f for f in all_f if f.parent.name!="journals"]),"journals":len([f for f in all_f if f.parent.name=="journals"]),"total_files":len(all_f),"total_words":w,"vault_path":str(VAULT),"last_updated":now_iso()}

TOOLS={k:eval("tool_"+k) for k in ["list_pages","list_journals","read_page","search","create_page","append_block","today_journal","tag_query","vault_stats"]}

if __name__=="__main__":
    if len(sys.argv)>1 and sys.argv[1]=="mcp":
        for line in sys.stdin:
            try: req=json.loads(line.strip()); r=TOOLS.get(req.get("tool")); print(json.dumps({"result":r(**req.get("args",{}))if r else {"error":"Unknown tool"}}),flush=True)
            except: print(json.dumps({"error":"Invalid"}),flush=True)
    elif len(sys.argv)>1:
        tool=sys.argv[1]; args=json.loads(sys.argv[2]) if len(sys.argv)>2 else {}
        print(json.dumps(TOOLS.get(tool,lambda**_:{"error":"Unknown"})(**args),indent=2))
    else:
        print("Usage: logseq-bridge.py <tool> <json_args> | mcp | stats")
