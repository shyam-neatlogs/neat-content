"""Copy our public docs and site into pack/docs/, one file per topic, for the bot's server, which has no internet.

    python scripts/refresh_docs.py

Text is copied word for word. Only long code samples and repeated footers are left out. If any page fails to load,
nothing is changed.
"""
import re
import urllib.request
from datetime import date
from pathlib import Path

DOCS = "https://docs.neatlogs.com/"
SITE = "https://neatlogs.com/"
OUT = Path(__file__).resolve().parents[1] / "pack" / "docs"
LONGEST_CODE = 15  # lines; longer samples are left out
SITE_PAGES = r"(?:index|manifesto|glossary|product/[\w-]+|changelog/updates/[\w-]+)"

# file: what is in it, and the pages that go there. A page goes to the file with the longest matching start.
FILES = {
    "start": ("What neatlogs is, setup, the wizard, coding agents, importing from other tools", ["docs"]),
    "traces": ("Traces, spans and sessions: find, search and read a run", ["docs/investigate", "docs/core-concepts/traces-spans-sessions"]),
    "detections": ("Detections: rules that flag bad runs, and how they lead to incidents and alerts",
                   ["docs/monitoring/create-a-detection", "docs/core-concepts/detections-incidents-alerts"]),
    "alerts": ("Alerts: when and where we tell the team", ["docs/monitoring/create-an-alert"]),
    "analytics": ("Analytics and the home digest: cost, latency, errors and trends", ["docs/monitoring"]),
    "incidents": ("Incidents: investigate a failure, find the cause, hand off a fix and verify it",
                  ["docs/incidents", "docs/investigate/investigate-a-failure", "docs/core-concepts/investigations-fixes-verification"]),
    "evals": ("Evals: AI and human reviewers, questions, results and calibration", ["docs/evals", "docs/core-concepts/evals-evaluators"]),
    "experiments": ("Experiments: rounds, cases, how a fix is judged and how to read the results",
                    ["docs/experiments", "docs/core-concepts/experiments-rounds"]),
    "datasets": ("Datasets: saved cases made from real runs or imported", ["docs/experiments/datasets"]),
    "prompts": ("Prompts and the playground", ["docs/experiments/prompts", "docs/experiments/playground"]),
    "collaboration": ("Comments, mentions, flags, tickets and review in Slack", ["docs/collaboration"]),
    "workspace": ("Projects, members, plans and billing, data and security, Slack and other connections", ["docs/workspace"]),
    "help": ("Fixes for missing traces, imports and connections, and how to reach support", ["docs/help"]),
    "guides": ("Longer how-to guides: chatbots, multi-agent, RAG, MCP", ["guides"]),
    "integrations": ("Every framework, model provider and coding agent we connect to, MCP and skills", ["integrations"]),
    "sdk": ("The Python, TypeScript, Go and browser SDKs", ["sdk"]),
    "cli": ("The command line tool", ["cli"]),
    "api": ("The public API: overview, sign-in, errors and limits. Not every endpoint", ["api-reference"]),
}


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "docs-refresh"})
    with urllib.request.urlopen(request, timeout=60) as reply:
        return reply.read().decode()


def shorten(text, deeper=0):
    """Leave out long code samples, and push headings down so that a page's own title stays on top."""
    out, code = [], None
    for line in text.splitlines():
        fence = re.match(r"\s*(`{3,}|~{3,})", line)
        if code is not None:
            code.append(line)
            if fence and fence[1].startswith(mark) and line.strip() == fence[1]:
                out += code if len(code) - 2 <= LONGEST_CODE else ["[Long code sample left out. It is on the page.]"]
                code = None
        elif fence:
            code, mark = [line], fence[1]
        else:
            out.append("#" * deeper + line if deeper and re.match(r"#+ ", line) else line)
    return "\n".join(out + (code or [])).strip()


def file_for(path):
    starts = [(len(start), name) for name, (_, pages) in FILES.items() for start in pages if f"{path}/".startswith(f"{start}/")]
    return max(starts)[1] if starts else path.split("/")[0]


def docs_pages():
    """Every page in the docs' own full text file, as (file, text)."""
    page = r"^## (?P<title>.+)\n\n(?:> (?P<about>.*)\n\n)?- HTML: \[.*?\]\((?P<url>.*?)\)\n- Markdown: .*\n"
    full = fetch(DOCS + "llms-full.txt")
    found = list(re.finditer(page, full, re.M))
    for this, after in zip(found, found[1:] + [None]):
        body = shorten(full[this.end():after.start() if after else len(full)])
        about = f"{this['about']}\n\n" if this["about"] else ""
        yield file_for(this["url"].removeprefix(DOCS)), f"## {this['title']}\n\n{this['url']}\n\n{about}{body}"


def site_pages():
    """The product, changelog, manifesto and glossary pages of our site."""
    for url in dict.fromkeys(re.findall(rf"\(({SITE}{SITE_PAGES}\.md)\)", fetch(SITE + "llms.txt"))):
        text = re.sub(r"^- Site index for agents: .*\n", "", fetch(url), flags=re.M)
        if "/changelog/" in url:
            text = text.split("\n## Updates\n")[0]  # the same list of all updates under every one
        yield shorten(text, deeper=1)


def main():
    files = {}
    for name, text in docs_pages():
        files.setdefault(name, []).append(text)
    files["site"] = list(site_pages())
    missing = [name for name in [*FILES, "site"] if not files.get(name)]
    if missing:
        raise SystemExit(f"Nothing found for {', '.join(missing)}. Did the docs move? Nothing was changed.")

    about = {name: text for name, (text, _) in FILES.items()} | {"site": "neatlogs.com: home, product pages, every product update, manifesto and glossary"}
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.md"):
        old.unlink()
    for name, pages in files.items():
        (OUT / f"{name}.md").write_text("\n\n---\n\n".join(pages) + "\n")
    lines = [f"- `{name}.md`: {about.get(name, 'New docs pages')} ({len(files[name])} page{'s' * (len(files[name]) > 1)})" for name in [*about, *(files.keys() - about.keys())]]
    (OUT / "README.md").write_text(
        f"# Our public docs and site, copied on {date.today()}\n\nEach page starts with `## ` and its title, then its link. "
        "To find a fact, search these files for a word.\nMade by `scripts/refresh_docs.py`: run it again to refresh. Do not edit by hand.\n\n"
        + "\n".join(lines) + "\n")
    print(f"{sum(map(len, files.values()))} pages, {sum(f.stat().st_size for f in OUT.glob('*.md')) / 1e6:.2f} MB, in {OUT}")


if __name__ == "__main__":
    main()
