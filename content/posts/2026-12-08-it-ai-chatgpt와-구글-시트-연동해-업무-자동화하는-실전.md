---
title: "ChatGPT와 구글 시트 연동으로 업무 자동화하는 실전 가이드"
date: 2026-12-08
draft: false
categories: ["it-ai"]
tags: ["ChatGPT", "구글 시트", "업무 자동화", "Apps Script", "AI 도구"]
---

구글 시트는 이미 회사에서 쓰고 있고, ChatGPT는 따로 씁니다. 이 둘을 붙이면 "리뷰 300개 요약", "문의 분류", "영어 메일 초안" 같은 일을 시트 안에서 바로 처리할 수 있습니다. 유료 자동화 툴 없이 구글 계정과 OpenAI API 키만 있으면 되고, 코드는 아래 예시를 그대로 붙여 넣으면 됩니다.

이 글은 구글 앱스 스크립트(Apps Script)로 ChatGPT API를 호출해, 시트 셀에서 `=CHATGPT(A2)`처럼 쓰는 방법을 다룹니다.

---

## 1단계: 시트와 API 키 준비

1. [구글 시트](https://sheets.google.com)에서 새 스프레드시트를 만듭니다.
2. A열에는 원문(리뷰·문의·메모 등)을, B열에는 결과를 넣을 자리를 만듭니다.
3. [OpenAI 플랫폼](https://platform.openai.com/)에서 가입 후 API 키를 발급합니다.

주의할 점이 하나 있습니다. **ChatGPT Plus 구독과 API 사용료는 별개**입니다. 구독 중이어도 API는 사용한 만큼 따로 과금되니, 결제 정보와 사용 한도를 먼저 확인해 두세요. 테스트는 소액으로 충분합니다.

---

## 2단계: 앱스 스크립트 열기

시트 메뉴에서 **확장 프로그램 → Apps Script**를 클릭합니다. 새 탭에 스크립트 편집기가 열립니다.

여기서 API 키를 코드에 직접 쓰지 말고, **프로젝트 설정 → 스크립트 속성**에 `OPENAI_API_KEY` 이름으로 저장하세요. 코드에 키를 넣으면 시트를 공유할 때 함께 새어 나갈 수 있습니다.

---

## 3단계: ChatGPT 호출 함수 작성

편집기의 `Code.gs`에 아래를 붙여 넣습니다.

```javascript
/**
 * ChatGPT API 호출
 * @param {string} prompt 사용자 메시지
 * @return {string} 응답 텍스트
 */
function callChatGPT(prompt) {
  const apiKey = PropertiesService.getScriptProperties().getProperty('OPENAI_API_KEY');
  if (!apiKey) return 'API 키가 설정되지 않았습니다.';

  const payload = {
    model: 'gpt-4.1-mini',                       // 필요하면 다른 모델로 변경
    messages: [{ role: 'user', content: prompt }],
    max_completion_tokens: 300
  };

  const res = UrlFetchApp.fetch('https://api.openai.com/v1/chat/completions', {
    method: 'post',
    contentType: 'application/json',
    headers: { Authorization: 'Bearer ' + apiKey },
    payload: JSON.stringify(payload),
    muteHttpExceptions: true
  });

  if (res.getResponseCode() !== 200) {
    return 'Error ' + res.getResponseCode() + ': ' + res.getContentText().slice(0, 200);
  }

  const json = JSON.parse(res.getContentText());
  const choice = json.choices && json.choices[0];
  return choice ? choice.message.content.trim() : 'Error: 응답이 없습니다.';
}
```

---

## 4단계: 시트에서 부르는 함수로 감싸기

같은 파일 아래에 사용자 정의 함수를 추가합니다.

```javascript
/**
 * 시트에서 =CHATGPT(A2) 형태로 호출
 */
function CHATGPT(input, instruction) {
  if (!input) return '';
  const guide = instruction || '한국어로 세 문장 이내로 요약해 줘.';
  return callChatGPT(guide + '\n\n---\n' + input);
}
```

저장한 뒤 시트로 돌아가 `=CHATGPT(A2)`를 입력하면 A2의 내용이 처리되어 결과가 들어옵니다. 두 번째 인자로 지시문을 바꿀 수 있어서, 한 시트에서 요약과 분류를 함께 쓸 수 있습니다.

```
=CHATGPT(A2)                                  → 기본 3문장 요약
=CHATGPT(A2, "긍정/부정/중립 중 하나로만 답해")   → 감정 분류
=CHATGPT(A2, "영어로 번역해")                   → 번역
```

---

## 5단계: 활용 예시

- **고객 리뷰 요약**: 리뷰 원문을 붙이고 키워드·불만 유형을 뽑습니다.
- **문의 분류**: "환불/배송/교환/기타" 중 하나로 자동 태깅해 담당자별로 나눕니다.
- **콘텐츠 초안**: 제품 특징을 한 줄 넣고 상세페이지 문구 초안을 받습니다.
- **번역·교정**: 해외 바이어 메일, 영문 공지문을 다듬습니다.

---

## 6단계: 실무에서 걸리는 부분

- **실행 시간 제한**: 사용자 정의 함수 한 번의 실행은 30초 안에 끝나야 합니다. 수백 행을 한꺼번에 채우면 실패하니, 50행 단위로 나눠 복사하거나 아래처럼 메뉴에서 일괄 실행하는 편이 안전합니다.
- **과금**: 행 수 × 호출 수만큼 비용이 발생합니다. 먼저 10행으로 테스트하고 늘리세요.
- **호출 제한**: 짧은 시간에 몰아 호출하면 API가 429(요청 과다)를 돌려줍니다. 오류가 뜨면 잠시 뒤 다시 실행하세요.
- **민감정보**: 고객 개인정보가 들어간 시트라면, 외부 API로 전송해도 되는 정보인지 먼저 확인해야 합니다.

### 여러 행을 한 번에 처리하는 메뉴 함수

```javascript
function fillColumn() {
  const sheet = SpreadsheetApp.getActiveSheet();
  const lastRow = sheet.getLastRow();
  for (let row = 2; row <= lastRow; row++) {
    if (sheet.getRange(row, 2).getValue()) continue;   // 이미 처리한 행은 건너뜀
    const input = sheet.getRange(row, 1).getValue();
    if (!input) continue;
    sheet.getRange(row, 2).setValue(callChatGPT('세 문장으로 요약해 줘.\n' + input));
    Utilities.sleep(500);                              // 호출 간격
  }
}
```

저장 후 편집기에서 `fillColumn`을 한 번 실행하면 B열이 순서대로 채워집니다. 중간에 멈춰도 이미 채운 행은 건너뛰므로 이어서 실행하면 됩니다.

---

## 정리

구글 시트 + Apps Script + ChatGPT API 조합은 별도 자동화 구독 없이 쓸 수 있는 가장 실용적인 조합입니다. 키는 스크립트 속성에 넣고, 소량으로 테스트한 뒤 행 수를 늘리는 순서만 지키면 됩니다.

## 참고 자료

- OpenAI Chat Completions API: https://platform.openai.com/docs/api-reference/chat
- Apps Script UrlFetchApp: https://developers.google.com/apps-script/reference/url-fetch
- Apps Script 사용자 정의 함수: https://developers.google.com/apps-script/guides/sheets/functions
- Apps Script 할당량과 제한: https://developers.google.com/apps-script/guides/services/quotas
