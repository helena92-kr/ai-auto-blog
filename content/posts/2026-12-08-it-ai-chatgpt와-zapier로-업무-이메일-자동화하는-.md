---
title: "Zapier로 업무 이메일 자동화하기 — 시트에 한 줄 쓰면 ChatGPT가 메일 초안을 만든다"
date: 2026-12-08
draft: false
categories: ["it-ai"]
tags: ["Zapier", "ChatGPT", "이메일 자동화", "업무 자동화", "Gmail"]
thumbnail: "/images/thumbnails/2026-12-08-it-ai-chatgpt와-zapier로-업무-이메일-자동화하는-.png"
---

거래처 회신, 안내 메일, 후속 연락. 내용은 매번 비슷한데 쓰는 데는 20분씩 걸립니다. 이 반복을 없애는 가장 단순한 방법은 **구글 시트에 한 줄 적으면 ChatGPT가 본문을 쓰고, Gmail 초안까지 만들어 두는** 자동화입니다. Zapier 무료 계정으로 시작할 수 있고, 코드는 한 줄도 쓰지 않습니다.

이 글은 Zapier의 ChatGPT 앱과 Gmail 앱을 쓰는 방법을, 2026년 12월 현재 화면 기준으로 정리했습니다.

---

## 만들 것

```
[구글 시트에 새 행]  →  [ChatGPT가 본문 작성]  →  [Gmail 초안 생성]
```

시트에는 이렇게 열을 만들어 둡니다.

| 받는 사람 | 이름 | 요청 사항 | 톤 | 메모 |
|---|---|---|---|---|
| buyer@example.com | Kim | 견적서 재발송 요청 | 정중 | 지난주 발송분 누락 |

Zap이 돌면 "받는 사람"에게 보낼 본문이 자동으로 만들어지고, Gmail 받은편지함에 초안으로 저장됩니다. **발송은 사람이 확인하고 누릅니다.** 처음 몇 주는 이렇게 쓰는 게 안전합니다.

---

## 1단계: Zap 만들기

1. [Zapier](https://zapier.com)에 가입하고 로그인합니다.
2. **Create → Zap**을 누릅니다. (화면에 따라 'Make a Zap'으로 표시됩니다.)
3. Trigger에 **Google Sheets**를, Event에 **New Spreadsheet Row**(새 행 추가)를 선택합니다.
4. 구글 계정을 연결하고, 위에서 만든 스프레드시트와 워크시트를 고릅니다.

무료 플랜은 월 실행 횟수와 단계 수에 제한이 있습니다. 요금 페이지에서 현재 조건을 확인하고, 우선은 테스트용 시트로 시작하세요.

---

## 2단계: ChatGPT 액션 — 'Conversation'

1. Action에서 **ChatGPT(OpenAI)** 앱을 고릅니다.
2. Event는 **Conversation**을 선택합니다. Zapier가 권장하는 액션이고, 최신 Responses API로 동작합니다. (같은 앱의 **Send Prompt**는 예전 Completions API를 쓰는 레거시 액션이라 권장하지 않습니다.)
3. **계정 연결**: Connect를 누르면 OpenAI 로그인 화면이 열립니다. API 키를 복사해 붙여 넣는 방식이 아니라 계정으로 로그인해 권한을 허용하는 방식이니, 화면 안내를 그대로 따르면 됩니다.
4. **Model**은 목록에서 고릅니다. 비용을 아끼려면 소형 모델로 시작해 결과가 부족할 때 올리세요.
5. **Instructions**(역할·톤)에는 회사 공통 규칙을 넣습니다. 예:

```
너는 B2B 거래처 담당자의 비서야.
- 정중한 존댓말, 인사-본론-마무리 3단 구성
- 본문은 5문장 이내, 이모지와 감탄 부호 금지
- 확정되지 않은 일정·금액은 절대 만들어 내지 말고 "확인 후 안내드리겠습니다"로 쓸 것
```

6. **User message**에는 시트의 열을 매핑합니다.

```
받는 사람: {{Name}}
요청 사항: {{Request}}
톤: {{Tone}}
추가 메모: {{Memo}}
위 내용으로 메일 본문만 작성해 줘. 제목도 한 줄로 제안해 줘.
```

---

## 3단계: Gmail 액션 — 처음엔 '초안'

1. Action에서 **Gmail**을 고르고, Event는 **Create Draft**(초안 작성)를 선택합니다.
2. Gmail 계정을 연결합니다.
3. **To**에는 `{{Email}}`, **Subject**에는 ChatGPT가 만든 제목, **Body**에는 본문을 매핑합니다.

며칠 써 보고 문장이 마음에 들면 Event를 **Send Email**로 바꿔 완전 자동으로 돌릴 수 있습니다. 다만 아래 조건을 먼저 걸어 두세요.

- 요청 사항이 비어 있으면 발송하지 않기 (Zapier의 **Filter** 단계)
- 받는 사람 주소 형식이 맞지 않으면 중단
- 발송 후에는 같은 시트의 "상태" 열에 시각을 기록 (Google Sheets의 **Update Spreadsheet Row** 액션)

---

## 4단계: 테스트와 활성화

1. Zap 편집 화면에서 **Test**를 눌러 각 단계를 차례로 실행합니다.
2. 시트에 테스트 행을 하나 넣고, Gmail 초안이 실제로 생기는지 확인합니다.
3. 문제가 없으면 **Publish**(활성화)를 누릅니다.

처음에는 하루 1~2건만 흘려보내고, 프롬프트를 세 번 정도 다듬으면 실무에 쓸 수 있는 수준이 됩니다.

---

## 실무에서 자주 걸리는 부분

- **개인정보**: 고객 이름·연락처·계약 조건이 외부 서비스로 전송됩니다. 회사 규정상 허용되는 범위인지 먼저 확인하세요.
- **환각**: AI는 없는 일정이나 금액을 만들어 낼 수 있습니다. 위 Instructions처럼 "확정되지 않은 정보는 쓰지 말 것"을 명시하고, 초안 검토 단계를 유지하세요.
- **실패 알림**: Zap이 실패하면 Zapier가 메일로 알려 줍니다. 이 알림을 끄지 말고, 실패가 반복되면 Task History에서 원인을 확인하세요.
- **실행 횟수**: 한 건당 단계 수만큼 task가 소모됩니다. 3단계 Zap이면 1건에 3 task입니다. 월 사용량을 보고 단계를 줄이거나 실행 조건을 좁히세요.

---

## 정리

Zapier + ChatGPT + Gmail 조합은 코딩 없이 반복 메일 작성 시간을 크게 줄여 줍니다. 핵심은 세 가지입니다. **Instructions에 회사 톤과 금지 규칙을 적을 것, 처음에는 '초안'으로 돌릴 것, Filter로 빈 값·잘못된 주소를 막을 것.**

## 참고 자료

- Zapier ChatGPT(OpenAI) 연동: https://zapier.com/apps/chatgpt/integrations
- Zapier Gmail 연동: https://zapier.com/apps/gmail/integrations
- OpenAI Responses API 문서: https://platform.openai.com/docs/api-reference/responses
