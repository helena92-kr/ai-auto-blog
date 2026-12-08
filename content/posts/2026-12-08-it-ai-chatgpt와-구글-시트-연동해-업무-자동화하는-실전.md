---
title: "ChatGPT와 구글 시트 연동해 업무 자동화하는 실전 가이드"
date: 2026-12-08
draft: true
categories: ["it-ai"]
tags: ["ChatGPT", "구글 시트", "업무 자동화", "IT 활용법", "AI 도구"]
---

업무 효율성을 높이기 위해 AI 도구와 기존 툴을 연동하는 사례가 늘고 있습니다. 그 중 ChatGPT와 구글 시트(Google Sheets)를 연결해 업무를 자동화하는 방법은 초보자도 쉽게 따라 할 수 있는 실용적인 방법입니다. 이번 글에서는 ChatGPT를 구글 시트와 연동해 반복 작업을 자동화하는 실전 가이드를 단계별로 자세히 소개합니다.

---

### 1단계: 준비물 확인 및 구글 시트 생성

먼저 작업할 구글 시트를 만듭니다. 구글 계정만 있으면 누구나 무료로 사용할 수 있습니다. 예를 들어 제품 리뷰 데이터를 ChatGPT로 자동 분석하고 싶다면, 리뷰 내용을 모아 둔 시트를 준비하세요.

- 구글 계정 로그인 후 [구글 시트 바로가기](https://sheets.google.com) 접속
- 새 시트 만들기
- 데이터(예: 리뷰, 질문 등) 입력 또는 준비

---

### 2단계: OpenAI API 키 발급

ChatGPT와 연동하려면 OpenAI에서 API 키를 발급받아야 합니다. API 키는 ChatGPT 모델에 직접 요청을 보내는 데 필요한 인증 토큰입니다.

- [OpenAI 홈페이지](https://platform.openai.com/signup)에서 회원가입 및 로그인
- 대시보드에서 API 키 생성
- 생성된 키는 안전하게 복사해 둡니다.

---

### 3단계: 구글 앱 스크립트 열기

구글 시트 메뉴에서 `확장 프로그램` → `Apps Script`를 클릭하면 구글의 자바스크립트 기반 스크립트 편집기를 열 수 있습니다. 여기에 ChatGPT API를 호출하는 코드를 작성할 예정입니다.

---

### 4단계: ChatGPT 요청 함수 작성

아래 예시는 기본적인 ChatGPT API 요청 코드입니다. 복사해서 붙여 넣고, YOUR_OPENAI_API_KEY 부분에 앞서 발급받은 API 키를 넣으세요.

```javascript
const OPENAI_API_KEY = 'YOUR_OPENAI_API_KEY';

/**
 * ChatGPT API에 요청을 보내는 함수
 * @param {string} prompt - ChatGPT에게 전달할 메시지
 * @return {string} - ChatGPT의 응답
 */
function callChatGPT(prompt) {
  const url = 'https://api.openai.com/v1/chat/completions';
  const payload = {
    model: 'gpt-3.5-turbo',
    messages: [{ role: 'user', content: prompt }],
    max_tokens: 200
  };

  const options = {
    method: 'post',
    contentType: 'application/json',
    headers: { 'Authorization': 'Bearer ' + OPENAI_API_KEY },
    payload: JSON.stringify(payload),
    muteHttpExceptions: true
  };

  const response = UrlFetchApp.fetch(url, options);
  const json = JSON.parse(response.getContentText());
  if (json.choices && json.choices.length > 0) {
    return json.choices[0].message.content.trim();
  } else {
    return 'Error: 응답이 없습니다.';
  }
}
```

---

### 5단계: 구글 시트 함수로 만들기

스크립트를 수정해 구글 시트 셀에서 바로 호출할 수 있는 사용자 정의 함수를 만듭니다. 예를 들어 A2 셀에 텍스트가 있을 때 그 텍스트를 ChatGPT에 보내 결과를 출력하도록 합니다.

```javascript
/**
 * 구글 시트에서 호출할 함수
 * =CHATGPT(A2)
 */
function CHATGPT(input) {
  if (!input) return '입력값이 없습니다.';
  return callChatGPT(input);
}
```

저장 후 구글 시트로 돌아가 `=CHATGPT(A2)` 라고 입력하면 해당 셀의 내용을 ChatGPT가 처리해서 결과를 반환합니다.

---

### 6단계: 실제 활용 예시

- 고객 피드백 요약: 각 셀에 고객 문의 내용을 넣고 자동으로 요약 생성
- 아이디어 브레인스토밍: 키워드 입력 후 관련 아이디어 생성
- 번역 및 문법 검사: 작성된 문장 교정 및 번역 자동화

특히 복잡한 규칙 코딩 없이, 간단한 함수만으로도 다양한 업무를 AI와 결합해 처리할 수 있다는 점이 큰 장점입니다.

---

### 7단계: 주의사항 및 팁

- API 호출 시 과도한 사용은 비용이 발생할 수 있으니 테스트 시 주의
- API 키 노출 위험 방지를 위해 스크립트 공유 시 주의
- 처리 속도가 느린 경우 여러 셀 동시에 호출하지 말고 순차 처리 권장

---

### 마무리

이번 가이드를 통해 누구나 쉽게 ChatGPT와 구글 시트를 연동해 업무 자동화를 시작할 수 있습니다. 반복적인 업무를 줄이고 AI의 도움을 받아 생산성을 올려 보세요. 더 다양한 활용법은 직접 시도하며 경험을 쌓아가는 것도 추천드립니다.


## 참고 자료

- OpenAI API 공식 문서: https://platform.openai.com/docs/api-reference/chat/create
- 구글 앱 스크립트 공식 문서: https://developers.google.com/apps-script/guides/sheets
- 구글 시트 사용자 정의 함수: https://developers.google.com/apps-script/guides/sheets/functions

