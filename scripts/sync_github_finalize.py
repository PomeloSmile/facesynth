"""Finalize GitHub state for the v1.0.0 delivery (run when github.com is reachable).

What it does (idempotent, best effort):
  1. close Issue #10 (completed enhancements) and comment on Issue #9;
  2. add a self-review comment to PR #11 pointing to docs/code-review.md;
  3. close milestones M1-M3 and set due dates; keep M4 open;
  4. create a GitHub Project (v2) board and add Issues #1-#10 if the token allows it;
  5. create Release v1.0.0 (tag must already be pushed).

Usage:
    python scripts/sync_github_finalize.py --dry-run
    python scripts/sync_github_finalize.py

Token: read from %TEMP%\\gh_token_facesynth.txt (never printed).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

REPO = "PomeloSmile/facesynth"
API = "https://api.github.com"

PR_REVIEW_BODY = (
    "作者自查（单人项目，按 `docs/code-review.md` 的 12 项清单执行）：\n\n"
    "- 身份隔离：`assert_no_identity_overlap` 强制校验，单测覆盖重复/泄漏身份；\n"
    "- 阈值来源：仅标定集，按目标 FAR 取最小阈值；`test_frozen_thresholds_do_not_depend_on_test_data` "
    "证明平移测试集分数后 τ/δ 不变；\n"
    "- 灰区与质量门控：灰区不自动接受、硬失败优先，单测覆盖；\n"
    "- bootstrap：按身份整组重采样，不按 pair；\n"
    "- sweep-margin：复用已有 embeddings 不重算，坏输入抛错；\n"
    "- 回归：pytest 137 passed、ruff check/format 通过、CI 绿。\n\n"
    "遗留：单人自查无第二审查人；跨家族模型、SCRFD 未做（见 docs/design-vs-implementation.md）。"
)


def token() -> str:
    value = os.environ.get("GITHUB_TOKEN", "").strip()
    if value:
        return value
    path = Path(os.environ.get("TEMP", ".")) / "gh_token_facesynth.txt"
    if not path.is_file():
        sys.exit(f"token file not found: {path}")
    return path.read_text(encoding="utf-8").strip()


class GitHub:
    def __init__(self, token_value: str, dry_run: bool) -> None:
        self.token = token_value
        self.dry_run = dry_run

    def request(self, method: str, path: str, body: dict | None = None, *, api: str = API):
        url = path if path.startswith("http") else f"{api}{path}"
        data = None if body is None else json.dumps(body).encode("utf-8")
        req = urllib.request.Request(url, data=data, method=method)
        req.add_header("Authorization", f"Bearer {self.token}")
        req.add_header("Accept", "application/vnd.github+json")
        req.add_header("User-Agent", "facesynth-finalize")
        if data is not None:
            req.add_header("Content-Type", "application/json")
        if self.dry_run and method != "GET":
            print(f"[dry-run] {method} {url} {json.dumps(body, ensure_ascii=False)[:120]}")
            return {"dry_run": True}
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                raw = resp.read().decode("utf-8")
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace")[:300]
            print(f"[warn] {method} {url} -> HTTP {exc.code}: {detail}")
            return {"error": exc.code, "detail": detail}
        except Exception as exc:  # network unreachable etc.
            print(f"[warn] {method} {url} -> {type(exc).__name__}: {exc}")
            return {"error": str(exc)}


def ensure_comment(gh: GitHub, issue: int, marker: str, body: str) -> None:
    comments = gh.request("GET", f"/repos/{REPO}/issues/{issue}/comments?per_page=100")
    if isinstance(comments, list) and any(marker in c.get("body", "") for c in comments):
        print(f"issue #{issue}: comment already present")
        return
    result = gh.request("POST", f"/repos/{REPO}/issues/{issue}/comments", {"body": body})
    print(f"issue #{issue}: comment ->", result.get("html_url", result))


def ensure_pr_review(gh: GitHub) -> None:
    reviews = gh.request("GET", f"/repos/{REPO}/pulls/11/reviews?per_page=100")
    if isinstance(reviews, list) and any("作者自查" in r.get("body", "") for r in reviews):
        print("PR #11: review already present")
        return
    result = gh.request(
        "POST",
        f"/repos/{REPO}/pulls/11/reviews",
        {"body": PR_REVIEW_BODY, "event": "COMMENT"},
    )
    print("PR #11 review ->", result.get("html_url", result))


def update_milestones(gh: GitHub) -> None:
    milestones = gh.request("GET", f"/repos/{REPO}/milestones?state=all&per_page=100")
    if not isinstance(milestones, list):
        print("milestones: cannot list")
        return
    due_dates = {
        1: "2026-12-23T00:00:00Z",
        2: "2026-12-23T00:00:00Z",
        3: "2026-12-24T00:00:00Z",
        4: "2026-12-26T00:00:00Z",
    }
    for item in milestones:
        number = item.get("number")
        title = item.get("title", "")
        due = due_dates.get(number)
        if not due:
            continue
        state = "closed" if number in (1, 2, 3) else "open"
        result = gh.request(
            "PATCH",
            f"/repos/{REPO}/milestones/{number}",
            {"state": state, "due_on": due},
        )
        print(f"milestone #{number} {title[:16]}: -> {state} due {due}", result.get("state", ""))

    # GitHub milestones are numbered by creation order; match by title if numbers differ.
    for item in milestones:
        title = item.get("title", "")
        number = item.get("number")
        if title.startswith(("M1", "M2", "M3")):
            gh.request("PATCH", f"/repos/{REPO}/milestones/{number}", {"state": "closed"})


def create_project_board(gh: GitHub) -> None:
    query = {
        "query": ('query($owner:String!){repository(owner:$owner,name:"facesynth"){id owner{id}}}'),
        "variables": {"owner": "PomeloSmile"},
    }
    info = gh.request("POST", f"{API}/graphql", query)
    try:
        owner_id = info["data"]["repository"]["owner"]["id"]
    except Exception:
        print(
            "project board: GraphQL not available (token may lack project scope); "
            "use docs/board.md as the repo mirror"
        )
        return
    created = gh.request(
        "POST",
        f"{API}/graphql",
        {
            "query": (
                "mutation($ownerId:ID!,$title:String!){createProjectV2(input:{ownerId:$ownerId,"
                "title:$title}){projectV2{id url}}}"
            ),
            "variables": {"ownerId": owner_id, "title": "FaceSynth 交付看板"},
        },
    )
    project = (created.get("data") or {}).get("createProjectV2", {}).get("projectV2")
    if not project:
        print("project board: createProjectV2 failed; see docs/board.md")
        return
    print("project board:", project.get("url"))
    for number in range(1, 11):
        issue = gh.request("GET", f"/repos/{REPO}/issues/{number}")
        node_id = issue.get("node_id")
        if node_id:
            gh.request(
                "POST",
                f"{API}/graphql",
                {
                    "query": (
                        "mutation($projectId:ID!,$contentId:ID!){addProjectV2ItemById(input:"
                        "{projectId:$projectId,contentId:$contentId}){item{id}}}"
                    ),
                    "variables": {"projectId": project["id"], "contentId": node_id},
                },
            )


def create_release(gh: GitHub) -> None:
    result = gh.request("GET", f"/repos/{REPO}/releases/tags/v1.0.0")
    if isinstance(result, dict) and result.get("html_url"):
        print("release v1.0.0: already exists", result["html_url"])
        return
    notes = (
        "FaceSynth v1.0.0 — 课程实训交付版。\n\n"
        "- 协议：身份级划分、按目标 FAR 取最小阈值、灰区复核、冻结测试、按身份聚类 bootstrap；\n"
        "- 模型：ArcFace R50（主）+ GlintR100（同协议第二主干），ONNX Runtime CPU；\n"
        "- 数据：DigiFace-1M（合成，OpenXLab 流式）、CASIA-FaceV5（真实亚洲）、AT&T/ORL；\n"
        "- 压力：Stress-240 八因子退化（冻结阈值、双口径）；\n"
        "- 服务：FastAPI + SQLite 复核 + Vue 3 四页签（印花集主题）；\n"
        "- 质量：pytest 137 条、ruff、CI、model-smoke 真模型接线；\n"
        "- 交付文档：progress / code-review / board / defense-prep / design-vs-implementation "
        "与精简版设计文档；全新克隆复跑记录 evidence/replay-v1.0.0.txt。\n\n"
        "详见 CHANGELOG.md。"
    )
    result = gh.request(
        "POST",
        f"/repos/{REPO}/releases",
        {"tag_name": "v1.0.0", "name": "FaceSynth v1.0.0", "body": notes, "draft": False},
    )
    print("release v1.0.0 ->", result.get("html_url", result))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    gh = GitHub(token(), args.dry_run)

    repo = gh.request("GET", f"/repos/{REPO}")
    if repo.get("error"):
        print("GitHub API unreachable; retry when network is available.")
        return 2
    print("repo:", repo.get("full_name"), "pushed:", repo.get("pushed_at"))

    ensure_comment(
        gh,
        10,
        "增强项已完成",
        "增强项已完成并入库（commit `62609ab`）：第二主干 GlintR100（`digiface-1200-r100`）、"
        "Stress-240 八因子退化（`stress.json`）、CI 真模型冒烟（`model-smoke.yml`，run 51617648682）。"
        "详见 `docs/implementation-status.md` §0-a-4 与 `docs/code-review.md`。关闭本 Issue。",
    )
    closed = gh.request("PATCH", f"/repos/{REPO}/issues/10", {"state": "closed"})
    print("issue #10 closed:", closed.get("state", closed))

    ensure_comment(
        gh,
        9,
        "交付收尾进度",
        "交付收尾进度（2026-12-25）：已补齐 `docs/progress.md`、`docs/code-review.md`、"
        "`docs/board.md`、`docs/defense-prep.md`、`docs/design-vs-implementation.md`、精简版设计文档、"
        "`evidence/replay-v1.0.0.txt`，版本升至 v1.0.0。剩余人工项：WorkBuddy 界面截 S08/S09、"
        "封面姓名/学号/本机配置 3 处占位。",
    )
    ensure_pr_review(gh)
    update_milestones(gh)
    create_project_board(gh)
    create_release(gh)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
