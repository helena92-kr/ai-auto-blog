"""AI 블로그 초안 생성 스크립트 — 매일 2개 (IT·AI 툴 + 연말정산) + 썸네일

주제 중복 방지:
- content/posts/ 의 기존 글(발행·초안 모두) 제목을 읽어, 프롬프트에 "이미 다룬 주제"로 넣는다.
- AI가 고른 주제가 기존 제목과 겹치면 최대 2번 다시 고르게 하고,
  끝까지 겹치면 그 카테고리 글은 건너뛴다(중복 초안 생성 방지).
"""

import os
import re
import json
import base64
from datetime import datetime, timezone, timedelta
from openai import OpenAI

KST = timezone(timedelta(hours=9))
TODAY = datetime.now(KST).strftime("%Y-%m-%d")
POSTS_DIR = "content/posts"
IMAGES_DIR = "static/images/thumbnails"

TOPIC_HISTORY_LIMIT = 30   # 프롬프트에 넣을 기존 글 제목 수(최신순)
DUP_MIN_SHARED = 2         # 중복 판정: 겹치는 핵심 단어 최소 개수
DUP_RATIO = 0.6            # 중복 판정: 후보 주제 단어 대비 겹침 비율
MAX_TOPIC_RETRIES = 2      # 중복일 때 주제를 다시 고르는 최대 횟수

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
            "- 근거를 확인하지 못한 수치는 단정하지 말고, 국세청·법령 원문에서 확인 가능한 내용만 써\n"
            "- 1500~2000자\n"
            "- 마크다운 형식\n"
            "- 제목은 # 없이 순수 텍스트로, 검색에 잘 걸리게 써\n"
            "- 본문만 반환 (front matter 없이)\n"
            "- 마지막에 \"## 참고 자료\" 섹션에 국세청·홈택스 등 공식 출처 URL을 넣어 줘"
        ),
    },
]

# ---------------------------------------------------------------- 주제 중복 방지

FRONT_MATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.S)
TOKEN_RE = re.compile(r"[0-9a-z가-힣]+")

# 제목 끝에 붙는 조사 — 떼어 내야 'ChatGPT와'와 'ChatGPT'가 같은 단어로 잡힌다.
# 두 글자 이상 형태만 떼고, 한 글자 조사는 영문·숫자 뒤(‘Zapier와’)에서만 떼어 낸다.
# (‘자동화하는’의 ‘는’, ‘결과’의 ‘과’처럼 한글 명사·활용형을 망가뜨리지 않기 위해서다.)
JOSA_MULTI = (
    "으로서", "으로써", "에서는", "으로", "에서", "에게", "까지", "부터",
    "보다", "처럼", "라고", "이라", "라는", "이나", "이며", "만큼",
)
JOSA_AFTER_LATIN = ("와", "과", "를", "을", "로")

# '연동해'·'자동화하는' 같은 활용형을 어간으로 맞춘다(긴 형태부터 검사).
VERB_ENDINGS = ("하는", "하기", "해서", "하여", "한", "할", "해")

# 제목의 부제(‘ — ’, ‘:’, ‘|’) 앞부분만 따로 비교하기 위한 구분자.
TITLE_SPLIT_RE = re.compile(r"\s+[—–\-|:]\s+|\s*[—–|]\s*|\s*:\s*")

# 어느 글에나 나오는 단어 — 주제를 구분하지 못하므로 비교에서 뺀다.
STOPWORDS = {
    "가이드", "실전", "총정리", "완벽", "정리", "방법", "초보자", "쉽게", "시작",
    "활용", "활용법", "사용법", "이용", "위한", "대한", "하는", "하기", "쓰는",
    "업무", "업무자동화", "연말정산", "귀속", "2026", "2026년", "년",
    "및", "등", "것", "수", "때", "with", "for", "the", "and", "to", "in", "of",
}


def _read_front_matter(path):
    """파일 앞부분의 front matter를 key/value로 읽는다(따옴표 제거)."""
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    except OSError:
        return {}
    m = FRONT_MATTER_RE.match(text)
    if not m:
        return {}
    fm = {}
    for line in m.group(1).splitlines():
        if ":" not in line or line.lstrip().startswith("#"):
            continue
        key, _, value = line.partition(":")
        fm[key.strip()] = value.strip().strip('"').strip("'")
    return fm


def _parse_list(value):
    """'["it-ai", "tax"]' 같은 값을 리스트로 바꾼다."""
    value = (value or "").strip()
    if value.startswith("[") and value.endswith("]"):
        value = value[1:-1]
    return [v.strip().strip('"').strip("'") for v in value.split(",") if v.strip()]


def load_existing_posts():
    """content/posts/ 의 글 목록(제목·카테고리·날짜)을 최신순으로 돌려준다."""
    posts = []
    if not os.path.isdir(POSTS_DIR):
        return posts
    for name in sorted(os.listdir(POSTS_DIR)):
        if not name.endswith(".md"):
            continue
        fm = _read_front_matter(os.path.join(POSTS_DIR, name))
        title = fm.get("title", "").strip()
        if not title:
            continue
        posts.append({
            "file": name,
            "title": title,
            "categories": _parse_list(fm.get("categories", "")),
            "date": fm.get("date", ""),
            "draft": fm.get("draft", "").lower() == "true",
        })
    posts.sort(key=lambda p: (p["date"], p["file"]), reverse=True)
    return posts


def _normalize(word):
    """소문자로 바꾸고, 형태를 해치지 않는 선에서 조사를 떼어 낸다."""
    w = word.lower()
    if len(w) >= 3:
        for josa in JOSA_MULTI:
            if w.endswith(josa) and len(w) - len(josa) >= 2:
                return w[: -len(josa)]
        for ending in VERB_ENDINGS:
            if w.endswith(ending) and len(w) - len(ending) >= 2:
                return w[: -len(ending)]
        if w[-1] in JOSA_AFTER_LATIN and re.search(r"[0-9a-z]", w[:-1]):
            return w[:-1]
    return w


def keywords(text):
    """제목/주제에서 비교용 핵심 단어 집합을 만든다."""
    words = {_normalize(token) for token in TOKEN_RE.findall((text or "").lower())}
    return {w for w in words if len(w) >= 2 and w not in STOPWORDS}


def _is_same_topic(candidate, other):
    shared = candidate & other
    return len(shared) >= DUP_MIN_SHARED and len(shared) / min(len(candidate), len(other)) >= DUP_RATIO


def find_duplicate(topic, titles):
    """주제가 기존 제목과 '사실상 같은 말'이면 그 제목을, 아니면 빈 문자열을 돌려준다.

    단어 겹침이 뚜렷할 때만 잡는 보수적인 검사다. 의미가 비슷한지는 프롬프트에서
    기존 제목 목록을 주고 모델이 판단하게 한다.
    """
    candidate = keywords(topic)
    if not candidate:
        return ""
    for title in titles:
        variants = {title}
        head = TITLE_SPLIT_RE.split(title)[0]
        if head and head != title:
            variants.add(head)
        for variant in variants:
            other = keywords(variant)
            if other and _is_same_topic(candidate, other):
                return title
    return ""


def _history_block(titles):
    return "[이미 다룬 주제 — 같은 주제·같은 각도는 다시 고르지 마]\n" + "\n".join(f"- {t}" for t in titles)


def _request_topic(category, titles, extra=""):
    """카테고리 프롬프트에 기존 제목 목록을 붙여 새 주제 한 줄을 받는다."""
    prompt = category["topic_prompt"]
    if titles:
        prompt += (
            "\n\n" + _history_block(titles)
            + "\n\n위 목록과 겹치지 않는 새 주제를 한 줄로 답해. "
            "목록에 없는 하위 주제(특정 도구·특정 공제 항목·특정 상황)를 찾아보고, "
            "정말 새로 쓸 주제가 없을 때만 SKIP이라고만 답해."
        )
    if extra:
        prompt += "\n\n" + extra
    resp = client.responses.create(model="gpt-4.1-mini", input=prompt)
    return resp.output_text.strip().splitlines()[0].strip()


def pick_topic(category, existing):
    """기존 글과 겹치지 않는 주제를 고른다. 쓸 주제가 없으면 None(이번 글 건너뜀)."""
    titles = [p["title"] for p in existing][:TOPIC_HISTORY_LIMIT]
    topic = _request_topic(category, titles)
    for _ in range(MAX_TOPIC_RETRIES):
        if topic.upper().startswith("SKIP"):
            return None
        clash = find_duplicate(topic, titles)
        if not clash:
            return topic
        print(f"  중복 주제 감지: '{topic}' ≈ '{clash}' — 다시 고릅니다")
        topic = _request_topic(
            category,
            titles,
            extra=f"방금 제안한 '{topic}'은(는) 이미 다룬 '{clash}'와 겹칩니다. 다른 각도의 주제를 한 줄로 답해.",
        )
    if topic.upper().startswith("SKIP") or find_duplicate(topic, titles):
        return None
    return topic


# ---------------------------------------------------------------- 글 생성

def generate_post(category, existing):
    topic = os.environ.get("TOPIC", "").strip()
    if not topic:
        topic = pick_topic(category, existing)
        if not topic:
            print(f"  주제가 기존 글과 계속 겹쳐 이번 {category['name']} 글은 건너뜁니다.")
            return

    print(f"  주제: {topic}")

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

    # 같은 이름의 파일이 있으면 덮어쓰지 않고 번호를 붙인다.
    path = os.path.join(POSTS_DIR, f"{slug}.md")
    suffix = 2
    while os.path.exists(path):
        path = os.path.join(POSTS_DIR, f"{slug}-{suffix}.md")
        suffix += 1
    slug = os.path.splitext(os.path.basename(path))[0]

    # 썸네일 생성 (Responses API + image_generation 도구)
    thumb_path = ""
    thumb_url = ""
    try:
        img_prompt = (
            f"블로그 썸네일을 만들어 줘. 주제: {title}. "
            "플랫 디자인, 그라데이션 배경, 미니멀 아이콘. "
            "텍스트/글자 없이 아이콘과 도형만 사용."
        )
        resp = client.responses.create(
            model="gpt-4.1-mini",
            input=img_prompt,
            tools=[{"type": "image_generation"}],
        )
        # 응답에서 이미지 출력 찾기
        img_bytes = None
        for item in resp.output:
            if hasattr(item, "result") and hasattr(item.result, "image"):
                img_bytes = base64.b64decode(item.result.image)
                break
            elif hasattr(item, "type") and item.type == "image_generation_call":
                if hasattr(item, "result"):
                    img_bytes = base64.b64decode(item.result)
                    break
        if not img_bytes:
            # 출력 구조 디버깅
            for item in resp.output:
                print(f"  output item type: {type(item).__name__}, attrs: {[a for a in dir(item) if not a.startswith('_')]}")
            raise ValueError("No image found in response output")
        os.makedirs(IMAGES_DIR, exist_ok=True)
        thumb_file = f"{slug}.png"
        thumb_path = os.path.join(IMAGES_DIR, thumb_file)
        with open(thumb_path, "wb") as f:
            f.write(img_bytes)
        thumb_url = f"/images/thumbnails/{thumb_file}"
        print(f"Thumbnail: {thumb_path}")
    except Exception as e:
        print(f"Thumbnail generation failed (post continues): {e}")

    front_matter_lines = [
        "---",
        f'title: "{title}"',
        f"date: {TODAY}",
        "draft: false",  # PR 검수를 거쳐 머지되면 그대로 발행되도록
        f'categories: ["{category["name"]}"]',
        f"tags: {json.dumps(tags, ensure_ascii=False)}",
    ]
    if thumb_url:
        front_matter_lines.append(f'thumbnail: "{thumb_url}"')
    front_matter_lines.append("---\n")
    front_matter = "\n".join(front_matter_lines)

    os.makedirs(POSTS_DIR, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(front_matter + "\n" + body + "\n")

    print(f"Generated: {path}")
    print(f"Title: {title}")


if __name__ == "__main__":
    existing = load_existing_posts()
    print(f"기존 글 {len(existing)}편의 제목을 중복 검사에 사용합니다.")

    for cat in CATEGORIES:
        print(f"\n--- {cat['name']} ---")
        generate_post(cat, existing)
        # 같은 실행에서 방금 만든 글도 다음 카테고리의 중복 검사에 반영한다.
        existing = load_existing_posts()
