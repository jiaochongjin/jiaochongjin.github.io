# -*- coding: utf-8 -*-
"""定时同步 GitHub 公开仓库数据到个人网站（data/repos.json）。

运行方式：由 Windows 计划任务每 3 小时调用一次，也可手动执行：
    py -3 scripts\\sync_repos.py

流程：
    1. 通过 gh CLI 取得已登录账号的访问令牌（自动续期，无需手工填写）
    2. 调用 GitHub 公开 API 拉取 jiaochongjin 的全部公开仓库
    3. 生成 data/repos.json（排除站点仓库本身，按最近推送时间倒序）
    4. 内容有变化时通过 GitHub Contents API 提交到 main 分支，GitHub Pages 会自动重新发布
"""
import base64
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

GITHUB_USER = "jiaochongjin"
SITE_REPO = "jiaochongjin/jiaochongjin.github.io"
SELF_REPO_NAME = (GITHUB_USER + ".github.io").lower()
BRANCH = "main"
DATA_PATH = "data/repos.json"
COMMIT_MESSAGE = "chore: 定时同步公开仓库数据"

ROOT = Path(__file__).resolve().parent.parent
LOCAL_DATA = ROOT / "data" / "repos.json"
LOG_DIR = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "JiaoWebsite"
LOG_FILE = LOG_DIR / "sync.log"

KEEP_FIELDS = [
    "name", "html_url", "description", "language", "stargazers_count",
    "forks_count", "pushed_at", "created_at", "topics", "fork", "archived", "homepage",
]


def log(msg):
    try:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        if LOG_FILE.exists() and LOG_FILE.stat().st_size > 512 * 1024:
            LOG_FILE.write_text("", encoding="utf-8")
        with LOG_FILE.open("a", encoding="utf-8") as f:
            f.write("[%s] %s\n" % (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), msg))
    except Exception:
        pass
    print(msg)


def gh_token():
    env_token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if env_token:
        return env_token
    try:
        out = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, timeout=30)
        if out.returncode == 0 and out.stdout.strip():
            return out.stdout.strip()
    except Exception:
        pass
    raise RuntimeError("未找到 GitHub 令牌：请先执行 gh auth login")


def api(url, token, method="GET", body=None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {
        "Authorization": "Bearer " + token,
        "Accept": "application/vnd.github+json",
        "User-Agent": "jiaochongjin-site-sync",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if data is not None:
        headers["Content-Type"] = "application/json"
    last = None
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, data=data, headers=headers, method=method)
            with urllib.request.urlopen(req, timeout=60) as resp:
                raw = resp.read()
            return json.loads(raw.decode("utf-8")) if raw else {}
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            last = e
            if e.code in (403, 401):
                raise
        except Exception as e:  # 网络抖动重试
            last = e
        time.sleep(2 + attempt * 2)
    raise last


def fetch_public_repos(token):
    url = "https://api.github.com/users/%s/repos?per_page=100&sort=pushed&type=owner" % GITHUB_USER
    repos = api(url, token)
    if not isinstance(repos, list):
        raise RuntimeError("获取公开仓库失败")
    out = []
    for r in repos:
        name = (r.get("name") or "")
        if name.lower() == SELF_REPO_NAME or r.get("private"):
            continue
        item = {}
        for k in KEEP_FIELDS:
            v = r.get(k)
            if k == "stargazers_count":
                v = v or 0
            if k == "forks_count":
                v = v or 0
            item[k] = v
        out.append(item)
    out.sort(key=lambda x: x.get("pushed_at") or "", reverse=True)
    return out


def build_payload(repos):
    return {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "user": GITHUB_USER,
        "repos": repos,
    }


def upload(token, content_text):
    """仅在内容与远端不同（忽略时间戳）时提交到 main 分支。

    返回 (状态描述, 与远端一致的最终文件内容)。内容未变化时返回远端原文，
    避免本地文件的时间戳漂移导致工作区出现无意义改动。
    """
    contents_url = "https://api.github.com/repos/%s/contents/%s" % (SITE_REPO, DATA_PATH)
    remote = api(contents_url + "?ref=" + BRANCH, token)
    new_repos = json.loads(content_text)["repos"]
    if isinstance(remote, dict) and remote.get("content"):
        try:
            old_text = base64.b64decode(remote["content"]).decode("utf-8")
            old_repos = json.loads(old_text).get("repos")
            if old_repos == new_repos:
                return "unchanged", old_text
        except Exception:
            pass
    body = {
        "message": COMMIT_MESSAGE,
        "content": base64.b64encode(content_text.encode("utf-8")).decode("ascii"),
        "branch": BRANCH,
    }
    if isinstance(remote, dict) and remote.get("sha"):
        body["sha"] = remote["sha"]
    res = api(contents_url, token, method="PUT", body=body)
    if not isinstance(res, dict) or not res.get("commit"):
        raise RuntimeError("提交 data/repos.json 失败：%s" % (res,))
    return "updated -> " + res["commit"]["sha"][:7], content_text


def main():
    try:
        token = gh_token()
        repos = fetch_public_repos(token)
        payload = build_payload(repos)
        content_text = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
        status, final_text = upload(token, content_text)
        LOCAL_DATA.parent.mkdir(parents=True, exist_ok=True)
        LOCAL_DATA.write_text(final_text, encoding="utf-8", newline="\n")
        log("同步完成：%d 个公开仓库，%s" % (len(repos), status))
        return 0
    except Exception as e:
        log("同步失败：%s" % e)
        return 1


if __name__ == "__main__":
    sys.exit(main())
