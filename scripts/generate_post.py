"""AI 블로그 초안 생성 스크립트 — GitHub Actions에서 실행"""

import os
import json
from datetime import datetime, timezone, timedelta
from openai import OpenAI

KST = timezone(timedelta(hours=9))
TODAY = datetime.now(KST).strftime("%Y-%m-%d")
POSTS_DIR = "content/posts"

client = OpenAI()

topic = os.environ.get("TOPIC", "").strip()
if not topic:
    topic_prompt = "오늘 블로그에 쓸 흥미로운 기술 주제 하나를 한 줄로 제안해 줘."
    resp = client.responses.create(model="gpt-4.1-mini", input=topic_prompt)
    topic = resp.output_text.strip()

prompt = f"""아래 주제로 한국어 블로그 글을 써 줘.

주제: {topic}

규칙:
- 1500자 내외
- 마크다운 형식
- 제목은 # 없이 순수 텍스트로
- 본문만 반환 (front matter 없이)
- 마지막에 "## 참고 자료" 섹션에 출처 URL을 넣어 줘

JSON으로 반환: {{"title": "...", "tags": ["...", "..."], "body": "..."}}
"""

resp = client.responses.create(
    model="gpt-4.1-mini",
    input=prompt,
    text={"format": {"type": "json_object"}},
)

data = json.loads(resp.output_text)
title = data["title"]
tags = data.get("tags", [])
body = data["body"]

slug = TODAY + "-" + title[:30].replace(" ", "-").lower()
slug = "".join(c for c in slug if c.isalnum() or c in "-_")

front_matter = f"""---
title: "{title}"
date: {TODAY}
draft: true
tags: {json.dumps(tags, ensure_ascii=False)}
---
"""

os.makedirs(POSTS_DIR, exist_ok=True)
path = os.path.join(POSTS_DIR, f"{slug}.md")
with open(path, "w", encoding="utf-8") as f:
    f.write(front_matter + "\n" + body + "\n")

print(f"Generated: {path}")
print(f"Title: {title}")
