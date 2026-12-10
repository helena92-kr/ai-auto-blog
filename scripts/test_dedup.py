"""scripts/generate_post.py 의 주제 중복 방지 로직 테스트.

네트워크·API 키 없이 스텁 클라이언트로 실행한다:
    python3 scripts/test_dedup.py
"""
import importlib.util
import json
import os
import types

os.environ.setdefault("OPENAI_API_KEY", "sk-test-dummy")

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
os.chdir(REPO)

spec = importlib.util.spec_from_file_location("gen", os.path.join(REPO, "scripts/generate_post.py"))
gen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen)


class FakeResponses:
    """미리 정한 응답을 차례로 돌려주는 스텁."""

    def __init__(self, replies):
        self.replies = list(replies)
        self.prompts = []

    def create(self, **kwargs):
        self.prompts.append(kwargs.get("input", ""))
        text = self.replies.pop(0) if self.replies else '{"title": "테스트", "tags": [], "body": "본문"}'
        return types.SimpleNamespace(output_text=text, output=[])


def use(replies):
    fake = FakeResponses(replies)
    gen.client = types.SimpleNamespace(responses=fake)
    return fake


def cleanup_test_posts():
    for name in os.listdir("content/posts"):
        if "oo-테스트" in name or name.startswith("oo-"):
            os.remove(os.path.join("content/posts", name))


print("== 1. 기존 글 읽기 ==")
posts = gen.load_existing_posts()
print("  글 수:", len(posts))
for p in posts:
    print(f"  [{p['date']}] {p['categories']} draft={p['draft']} :: {p['title']}")
assert len(posts) >= 4, posts
assert any("구글 시트" in p["title"] and p["categories"] == ["it-ai"] for p in posts)
assert any(p["categories"] == ["tax"] and p["draft"] is False for p in posts)
titles = [p["title"] for p in posts]

print("\n== 2. 단어 정규화 ==")
assert gen.keywords("ChatGPT와 Zapier를 연동해") >= {"chatgpt", "zapier"}
assert "자동화" in gen.keywords("업무 자동화하는 법")
assert "결과" in gen.keywords("결과 보고서")          # '과'를 조사로 떼지 않는다
print("  OK")

print("\n== 3. 중복 판정 ==")
cases = [
    ("2026년 귀속 연말정산 신용카드 소득공제 총정리", True),
    ("2026년 귀속 연말정산 신용카드 소득공제 한도", True),
    ("2026년 귀속 연말정산 신용카드 공제 한도 변경과 효율적 카드 사용법", False),
    ("ChatGPT와 Zapier를 연동해 반복 업무 자동화하는 실전 가이드", True),
    ("ChatGPT와 Zapier 연동으로 반복 업무 자동화", True),
    ("ChatGPT와 구글 시트 연동해 업무 자동화하는 실전 가이드", True),
    ("Zapier로 업무 이메일 자동화하는 실전 가이드", True),
    ("ChatGPT와 Zapier로 업무 이메일 자동화하는 방법 - 초보자 실전 가이드", True),
    ("2026년 귀속 연말정산 의료비·교육비 세액공제 정리", False),
    ("2026년 귀속 연말정산 맞벌이 부부 절세 전략", False),
    ("노션 AI로 회의록 정리하는 법", False),
    ("월세 세액공제와 주택청약 소득공제", False),
    ("클로드 프로젝트 기능으로 업무 문서 관리하기", False),
    ("n8n으로 RSS 수집 자동화 만들기", False),
    ("2026년 귀속 연말정산 기부금 세액공제 한도", False),
    ("AI 이미지 생성 도구 비교", False),
    ("ChatGPT로 엑셀 수식 자동 생성하기", False),
]
for topic, expected in cases:
    clash = gen.find_duplicate(topic, titles)
    assert bool(clash) == expected, (topic, clash, expected)
    print(f"  OK  {'중복' if clash else '새 주제':4} {topic}" + (f"  (≈ {clash})" if clash else ""))

print("\n== 4. 중복이면 다시 고르기 ==")
fake = use([
    "2026년 귀속 연말정산 신용카드 소득공제 한도 분석",   # 기존 글과 중복
    "맞벌이 부부 연말정산 절세 전략",                    # 새 주제
])
topic = gen.pick_topic(gen.CATEGORIES[1], posts)
print("  선택된 주제:", topic)
assert topic == "맞벌이 부부 연말정산 절세 전략", topic
assert len(fake.prompts) == 2
assert "이미 다룬 주제" in fake.prompts[0] and "구글 시트" in fake.prompts[0]
assert "겹칩니다" in fake.prompts[1]
print("  OK: 첫 프롬프트에 기존 제목 30개 이하 포함, 재요청 사유 포함")

print("\n== 5. SKIP 응답 ==")
use(["SKIP"])
assert gen.pick_topic(gen.CATEGORIES[0], posts) is None
print("  OK: SKIP → None(이번 글 건너뜀)")

print("\n== 6. 계속 중복이면 건너뛰기 ==")
fake = use([
    "2026년 귀속 연말정산 신용카드 소득공제 총정리",
    "2026년 귀속 연말정산 신용카드 소득공제 한도",
    "2026년 귀속 연말정산 신용카드 소득공제 한도 변경",
])
assert gen.pick_topic(gen.CATEGORIES[1], posts) is None
assert len(fake.prompts) == 3
print("  OK: 재시도 2회 후에도 중복 → None")

print("\n== 7. 글 생성 전체 흐름 ==")
cleanup_test_posts()
use([json.dumps({"title": "OO 테스트 글", "tags": ["테스트"], "body": "본문입니다.\n\n## 참고 자료\n- https://example.com"})])
os.environ["TOPIC"] = "테스트 주제"
gen.generate_post(gen.CATEGORIES[0], posts)
del os.environ["TOPIC"]
created = [f for f in os.listdir("content/posts") if "oo-테스트-글" in f]
assert len(created) == 1, created
with open(os.path.join("content/posts", created[0]), encoding="utf-8") as f:
    text = f.read()
assert "draft: false" in text and 'title: "OO 테스트 글"' in text and 'categories: ["it-ai"]' in text
print("  OK:", created[0])
print("  OK: front matter(draft:false, categories) 정상")

print("\n== 8. 같은 제목이면 덮어쓰지 않기 ==")
use([json.dumps({"title": "OO 테스트 글", "tags": ["테스트"], "body": "두 번째 본문"})])
os.environ["TOPIC"] = "테스트 주제"
gen.generate_post(gen.CATEGORIES[0], posts)
del os.environ["TOPIC"]
files = sorted(f for f in os.listdir("content/posts") if "oo-테스트-글" in f)
print("  파일:", files)
assert len(files) == 2 and any("-2.md" in f for f in files)
cleanup_test_posts()
print("  OK: -2 접미사로 별도 저장, 테스트 파일 정리 완료")

print("\n모든 테스트 통과")
