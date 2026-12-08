"""AI 블로그 초안 생성 스크립트 — 매일 2개 (IT·AI 툴 + 연말정산)"""

import os
import json
from datetime import datetime, timezone, timedelta
from openai import OpenAI

KST = timezone(timedelta(hours=9))
TODAY = datetime.now(KST).strftime("%Y-%m-%d")
POSTS_DIR = "content/posts"

client = OpenAI()

CATEGORIES = [
    {
        "name": "it-ai",
        "topic_prompt": (
            "IT·AI 툴 활용법 블로그를 운영 중이야. "
            "오늘 쓸 주제를 하나만 제안해 줘. "
            "예시 카테고리: ChatGPT/Claude/Gemini 활용 팁, AI 자동화(n8n·Zapier·Make), "
            "생산성 앱 사용법, 코딩 없이 AI 쓰는 법, AI 이미지·영상 도구, "
            "엑셀·노션·구글시트 AI 기능, 개발자 도구 추천. "
            "검색량이 높고 실용적인 주제를 한 줄로 답해."
        ),
        "write_prompt": (
            "규칙:\n"
            "- IT·AI 툴 활용법 블로그 글이야\n"
            "- 초보자도 따라할 수 있게 단계별로 설명해\n"
            "- 1500~2000자\n"
            "- 마크다운 형식\n"
            "- 제목은 # 없이 순수 텍스트로, 검색에 잘 걸리게 써\n"
            "- 본문만 반환 (front matter 없이)\n"
            "- 마지막에 \"## 참고 자료\" 섹션에 공식 문서나 출처 URL을 넣어 줘"
        ),
    },
    {
        "name": "tax",
        "topic_prompt": (
            "연말정산 시리즈 블로그를 운영 중이야. "
            "오늘 쓸 주제를 하나만 제안해 줘. "
            "예시 카테고리: 2026년 귀속 연말정산 개정 세법, 신용카드·체크카드 공제 전략, "
            "의료비·교육비·기부금 세액공제, 월세·주택청약 소득공제, "
            "맞벌이 부부 절세 전략, 프리랜서·부업 종합소득세, "
            "홈택스 미리보기 활용법, 연말정산 실수 사례와 해결법. "
            "직장인이 실제로 검색할 만한 구체적 주제를 한 줄로 답해."
        ),
        "write_prompt": (
            "규칙:\n"
            "- 연말정산 시리즈 블로그 글이야\n"
            "- 직장인이 바로 써먹을 수 있게 구체적으로 설명해\n"
            "- 금액, 한도, 공제율 등 숫자를 정확히 써\n"
            "- 1500~2000자\n"
            "- 마크다운 형식\n"
            "- 제목은 # 없이 순수 텍스트로, 검색에 잘 걸리게 써\n"
            "- 본문만 반환 (front matter 없이)\n"
            "- 마지막에 \"## 참고 자료\" 섹션에 국세청·홈택스 등 공식 출처 URL을 넣어 줘"
        ),
    },
]


def generate_post(category):
    topic = os.environ.get("TOPIC", "").strip()
    if not topic:
        resp = client.responses.create(model="gpt-4.1-mini", input=category["topic_prompt"])
        topic = resp.output_text.strip()

    prompt = f"""아래 주제로 한국어 블로그 글을 써 줘.

주제: {topic}

{category["write_prompt"]}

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

    slug = TODAY + "-" + category["name"] + "-" + title[:30].replace(" ", "-").lower()
    slug = "".join(c for c in slug if c.isalnum() or c in "-_")

    front_matter = f"""---
title: "{title}"
date: {TODAY}
draft: true
categories: ["{category["name"]}"]
tags: {json.dumps(tags, ensure_ascii=False)}
---
"""

    os.makedirs(POSTS_DIR, exist_ok=True)
    path = os.path.join(POSTS_DIR, f"{slug}.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write(front_matter + "\n" + body + "\n")

    print(f"Generated: {path}")
    print(f"Title: {title}")


for cat in CATEGORIES:
    print(f"\n--- {cat['name']} ---")
    generate_post(cat)
