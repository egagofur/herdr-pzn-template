"""PR dan issue dari GitHub (gh) dan GitLab (glab). Hanya membaca."""
import argparse, json, os, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core

GH_PR = "number,title,url,repository,author,createdAt,updatedAt,labels,isDraft,commentsCount,body"
GH_ISSUE = "number,title,url,repository,author,createdAt,updatedAt,labels,commentsCount,body,assignees"
BODY = 6000


def gh(kind, who, role):
    r = core.sh(["gh", "search", kind, f"--{who}=@me", "--state=open", "--limit", "100", "--json", GH_PR if kind == "prs" else GH_ISSUE], timeout=45)
    if r.returncode: raise RuntimeError(r.stderr.strip()[:200])
    return [{
        "key": f"{x['repository']['nameWithOwner']}#{x['number']}", "host": "github.com", "repo": x["repository"]["nameWithOwner"],
        "number": x["number"], "title": x["title"], "url": x["url"], "author": x["author"]["login"], "created": x["createdAt"],
        "updated": x["updatedAt"], "labels": [l["name"] for l in x["labels"]], "draft": x.get("isDraft", False),
        "comments": x["commentsCount"], "body": (x["body"] or "")[:BODY], "roles": [role],
        "assignees": [u["login"] for u in x.get("assignees", [])], "milestone": None} for x in json.loads(r.stdout)]


def gl_api(host, url):
    r = core.sh(["glab", "api", "--hostname", host, url], timeout=45)
    if r.returncode: raise RuntimeError((r.stderr or r.stdout).strip()[:200])
    return json.loads(r.stdout)


def gl_pages(host, url, most=5):
    rows = []
    for page in range(1, most + 1):
        got = gl_api(host, f"{url}&page={page}")
        rows += got
        if len(got) < 100: break
    return rows


def gl(host, kind, scope, role):
    path = "merge_requests" if kind == "prs" else "issues"
    return [{
        "key": x["references"]["full"], "host": host, "repo": x["references"]["full"].rsplit("!" if kind == "prs" else "#", 1)[0],
        "number": x["iid"], "project": x["project_id"], "title": x["title"], "url": x["web_url"], "author": x["author"]["username"],
        "created": x["created_at"], "updated": x["updated_at"], "labels": x["labels"], "draft": x.get("draft", False),
        "comments": x.get("user_notes_count", 0), "body": (x["description"] or "")[:BODY], "roles": [role],
        "assignees": [u["username"] for u in x.get("assignees") or []], "milestone": (x.get("milestone") or {}).get("title")}
        for x in gl_pages(host, f"{path}?scope={scope}&state=opened&per_page=100&order_by=updated_at")]


def refresh():
    jobs = []
    if core.CFG["github"]:
        jobs += [("prs", "github review", lambda: gh("prs", "review-requested", "review")), ("prs", "github author", lambda: gh("prs", "author", "mine")),
                 ("issues", "github assignee", lambda: gh("issues", "assignee", "assigned")), ("issues", "github author", lambda: gh("issues", "author", "mine"))]
    for h in core.CFG["gitlab_hosts"]:
        jobs += [("prs", h + " review", lambda h=h: gl(h, "prs", "reviews_for_me", "review")), ("prs", h + " author", lambda h=h: gl(h, "prs", "created_by_me", "mine")),
                 ("issues", h + " assignee", lambda h=h: gl(h, "issues", "assigned_to_me", "assigned")), ("issues", h + " author", lambda h=h: gl(h, "issues", "created_by_me", "mine"))]

    def one(job):
        try: return job[0], job[1], job[2](), None
        except Exception as e: return job[0], job[1], None, str(e)
    with ThreadPoolExecutor(6) as pool:
        results = list(pool.map(one, jobs))
    with core.edit("forge.json", {}) as store:
        raw = store.setdefault("raw", {})
        errors = {}
        for kind, name, rows, err in results:
            if err: errors[f"{name} {kind}"] = err  # keep the last good rows
            else: raw[f"{kind}|{name}"] = rows
        live = {f"{k}|{n}" for k, n, _ in jobs}
        for gone in set(raw) - live: del raw[gone]
        for kind in ("prs", "issues"):
            merged = {}
            for source, rows in raw.items():
                if not source.startswith(kind + "|"): continue
                for x in rows:
                    k = x["host"] + "/" + x["key"]
                    if k in merged: merged[k]["roles"] = sorted(set(merged[k]["roles"] + x["roles"]))
                    else: merged[k] = dict(x, id=k)
            store[kind] = sorted(merged.values(), key=lambda x: x["updated"], reverse=True)
        store["errors"], store["at"] = errors, core.now()
        day = store.setdefault("daily", {})
        day[core.now()[:10]] = {"review": sum("review" in x["roles"] and not x["draft"] for x in store["prs"]), "mine": sum("mine" in x["roles"] for x in store["prs"])}
        print(json.dumps({"prs": len(store["prs"]), "issues": len(store["issues"]), "errors": errors}, ensure_ascii=False))


def find(id):
    f = core.read("forge.json", {})
    for kind in ("prs", "issues"):
        for x in f.get(kind, []):
            if id in (x["id"], x["key"]): return kind, x
    raise SystemExit(f"{id} tidak ada di cache; jalankan refresh")


def comments(kind, x):
    if x["host"] == "github.com":
        r = core.sh(["gh", "api", f"repos/{x['repo']}/issues/{x['number']}/comments?per_page=100"], timeout=30)
        if r.returncode: raise SystemExit(r.stderr.strip())
        rows = [{"by": c["user"]["login"], "at": c["created_at"], "text": c["body"][:1500]} for c in json.loads(r.stdout)]
    else:
        what = "merge_requests" if kind == "prs" else "issues"
        notes = gl_api(x["host"], f"projects/{x['project']}/{what}/{x['number']}/notes?per_page=30&sort=desc")
        rows = [{"by": c["author"]["username"], "at": c["created_at"], "text": c["body"][:1500]} for c in notes if not c["system"]][::-1]
    return rows[-5:]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    s = p.add_subparsers(dest="cmd", required=True)
    s.add_parser("refresh")
    s.add_parser("list").add_argument("kind", choices=["prs", "issues"])
    s.add_parser("comments").add_argument("id")
    s.add_parser("show").add_argument("id")
    a = s.add_parser("send"); a.add_argument("id"); a.add_argument("text")
    a = p.parse_args()
    if a.cmd == "refresh": return refresh()
    if a.cmd == "list":
        for x in core.read("forge.json", {}).get(a.kind, []): print(x["id"], ",".join(x["roles"]), x["title"], x["url"], sep=" | ")
        return
    kind, x = find(a.id)
    if a.cmd == "show": print(json.dumps(x, ensure_ascii=False, indent=1))
    elif a.cmd == "comments": print(json.dumps(comments(kind, x), ensure_ascii=False))
    else:
        core.to_coordinator("\n".join([f"[{'PR' if kind == 'prs' else 'Issue'} {x['key']}] {a.text}", f"Item: {x['title']} | oleh {x['author']} | {x['host']}",
                                       "Link: " + x["url"], f"Detail lengkap: python3 -I scripts/forge.py show {x['id']}", core.NOTE]))
        with core.edit("sent.json", {}) as sent: sent[x["id"]] = core.now()


main()
