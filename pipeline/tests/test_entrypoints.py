import json

from understand.entrypoints import detect, route_path
from understand.model import File, Provenance, RepoModel, Symbol


def test_route_path_drops_groups():
    assert route_path("") == "/"
    assert route_path("(marketing)/blog/[slug]/") == "/blog/[slug]"


def model_with(files):
    m = RepoModel(repo="r", url="u", commit="c", extractor="test")
    for p in files:
        m.files[f"file:{p}"] = File(id=f"file:{p}", path=p, language="typescript")
    return m


def test_next_page_and_scripts_detected():
    m = model_with(["app/page.tsx", "app/blog/page.tsx", "scripts/seed.mjs"])
    m.symbols["sym:home"] = Symbol(id="sym:home", name="Home", kind="function", file="app/page.tsx", start_line=2)
    sources = {
        "package.json": json.dumps({"dependencies": {"next": "1"}, "scripts": {"dev": "next dev", "seed": "node scripts/seed.mjs"}}, indent=1),
        "app/page.tsx": "import x from 'y';\nexport default function Home() {}\n",
        "app/blog/page.tsx": "const Blog = () => null;\n",
    }
    found = {e.id: e for e in detect(m, sources.get)}
    assert found["entry:route:/"].target == "sym:home" and found["entry:route:/"].line == 2
    assert found["entry:route:/blog"].target == "file:app/blog/page.tsx"  # no default-export symbol found
    assert found["entry:script:seed"].target == "file:scripts/seed.mjs"
    assert found["entry:script:seed"].provenance is Provenance.STATIC_RESOLVED
    assert found["entry:script:dev"].provenance is Provenance.STATIC_HEURISTIC


def test_no_next_dependency_means_no_routes():
    m = model_with(["app/page.tsx"])
    found = detect(m, {"package.json": json.dumps({"scripts": {}})}.get)
    assert found == []
