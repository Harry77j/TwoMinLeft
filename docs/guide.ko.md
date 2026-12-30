# TwoMinLeft 가이드

발표·세미나를 하는 대학원생, 교수님, 좌장분들을 위한 시각 가이드입니다.

[← README로 돌아가기](../README.ko.md)

**목차:** [1. 시작·일시정지·경고](#1-시작일시정지경고) • [2. 발표자 큐](#2-발표자-큐-q) • [3. 라이브 메시지](#3-라이브-메시지-s) • [4. Stage Display](#4-stage-display-d) • [5. 세션 로그](#5-세션-로그-l) • [6. 발표자와 공유하기](#6-발표자와-공유하기) • [7. 설정](#7-설정-ctrl--) • [꿀팁](#진행할-때-유용한-팁)

---

## 1. 시작·일시정지·경고

**Talk**, **Talk Warn**, **Q&A**, **Q&A Warn**을 직접 입력하거나 `15+5`, `20+10` 같은 프리셋을 누른 뒤 **`Enter`**를 누르면 바로 시작합니다.

- **진행 중 (Play):** 큰 흰색 숫자와 줄어드는 진행 바, `Started` / `Ends at` 시간이 표시됩니다. 파란 버튼은 **Pause (`Enter`)**로 바뀝니다.
- **일시정지 (`Enter` 또는 `P`):** **Talk**, **Q&A**, **Buffer** 중 언제든 멈춤 가능. 다시 **`Enter`**(또는 아무 키)를 눌러 재개합니다.
- **경고:** 설정한 경고 시간이 되면 숫자·배지·테두리가 **노란색**으로, 시간을 초과하면 **빨간색**으로 변합니다.
- **다음 단계 (`N`):** `TALK` → `Q&A` → `BUFFER` → 다음 발표자 순서로 넘어갑니다.
- **빠른 조절 (`=` / `-`):** 진행 중에도 30초씩 시간을 늘리거나 줄일 수 있습니다.

### 진행 중 (Talk)
![TwoMinLeft 발표 진행 화면](images/01-talk-running.png)

### 일시정지 (`Enter`로 멈춤, 아무 키나 눌러 재개)
![TwoMinLeft 일시정지 화면](images/02-paused.png)

### 경고 (마감 전 노란색 표시)
![TwoMinLeft 경고 상태 화면](images/03-warning.png)

---

## 2. 발표자 큐 (`Q`)

**`Q`**를 누르면 발표 목록을 미리 구성할 수 있습니다. 변경 사항은 내 PC(`timer_queue.json`)에 자동 저장됩니다.

- **직접 입력:** 창 안에서 발표자 이름과 Talk / Q&A / Buffer 시간을 바로 수정합니다.
- **CSV 가져오기:** [`sample_speakers.csv`](../sample_speakers.csv) 형식의 스프레드시트 일정표를 한 번에 불러옵니다.
- **순서 변경/삭제:** 항목을 위아래로 옮기거나 한 줄씩 지우고, 전체 목록을 비울 수 있습니다.
- **Copy All Links:** 로비 링크와 각 발표자 전용 링크(`?speaker=1`, `?speaker=2` ...)를 한 번에 복사합니다.
- **접속 표시:** 발표자가 본인 링크를 열면 이름 옆에 초록 점이 켜집니다.

![TwoMinLeft 발표자 큐 창](images/05-speaker-queue.png)

---

## 3. 라이브 메시지 (`S`)

**`S`**를 누르면 발표 흐름을 끊지 않고 짧은 안내를 화면에 조용히 띄웁니다.

- **자주 쓰는 버튼:** **Mic**, **Wrap Up**, **Next Slide**, **Slower**, **Q&A**
- **직접 입력:** 텍스트를 입력한 뒤 **`Enter`**로 보냅니다.
- **옵션 설정:** 메시지 **깜빡임**과 **15초 뒤 자동 사라짐**을 설정에서 켜고 끕니다.
- **Clear:** 누르는 즉시 메시지가 사라집니다.

![TwoMinLeft 라이브 메시지 배너](images/04-live-message.png)

---

## 4. Stage Display (`D`)

**`D`**를 누르면 프로젝터나 보조 모니터, 화면 공유용 발표자 전용 타이머가 열립니다.

- **심플한 화면:** 복잡한 버튼이나 진행자 힌트 없이 **단계 배지 · 큰 숫자 · 메시지 · 진행 바**만 보여줍니다.
- **크기 조절:** 오른쪽 위에서 **Corner**, **¼**, **Half**, **Full** 중 선택합니다.
- **자동 맞춤:** 창 크기에 맞춰 숫자가 최대한 크게 조절됩니다.
- **항상 위 (`T`):** 누르면 슬라이드나 Zoom 화면 위에 고정됩니다.

### Half / Full 보기
![TwoMinLeft Stage Display Half 크기](images/06-stage-display.png)

### Corner 보기 (구석에 작게 띄우기)
![TwoMinLeft Stage Display Corner 크기](images/06b-stage-corner.png)

---

## 5. 세션 로그 (`L`)

**`L`**을 누르면 **Completed Sessions** 창이 열리며, 각 발표의 실제 소요 시간을 확인할 수 있습니다.

- **상세 기록:** 완료된 발표의 종료 시각, 발표자 이름, 계획 대비 실제 Talk/Q&A 시간을 기록합니다.
- **파일 저장:** **Export CSV**로 전체 기록을 파일로 내보냅니다.
- **로그 비우기:** 새 세션을 시작할 때는 **Clear Log**를 누릅니다.
- **안전한 종료:** **`Esc`**나 **Close**로 창을 닫아도 타이머는 계속 작동합니다.

![TwoMinLeft 세션 로그 창](images/08-session-log.png)

---

## 6. 발표자와 공유하기

앱 설치나 로그인 없이 발표자의 노트북이나 스마트폰 브라우저로 실시간 타이머를 공유합니다.

| 옵션 | 추천 상황 | 준비물 | 시간 제한 |
| --- | --- | --- | --- |
| **Local (같은 Wi-Fi)** | 같은 강의실 / 학교 망 | 기본 내장 (**Local** 클릭) | 없음 |
| **Online: Cloudflare** | 종일 진행되는 학회 | 무료 `cloudflared` 도구 | 고정 제한 없음 |
| **Online: Pinggy** | 잠깐 빠른 공유 | 기본 `ssh.exe` 사용 | 링크당 60분 |

1. **같은 Wi-Fi (`Local`):** 오른쪽 아래 **Local**을 누르면 오프라인 QR 코드와 주소가 나타납니다. 스캔 후 본인 발표를 선택하면 실시간 타이머로 전환됩니다.
2. **다른 Wi-Fi / 모바일 데이터 (`Online ▾`):** 오른쪽 아래 **Online ▾**에서 **Cloudflare** 또는 **Pinggy**를 선택합니다. 켜지면 초록색(**● Online**)으로 바뀌며, 다시 눌러 QR 코드·링크 복사·**Stop Online**을 씁니다.
3. **모바일 최적화:** 폰 화면 꺼짐을 방지하며(Screen Wake Lock), 세로·가로 화면 모두 숫자를 크게 보여줍니다.
4. **전용 링크 공유:** **큐(`Q`)** 창의 **Copy All Links**를 누르면 로비와 발표자별 링크를 한 번에 복사합니다.

### Local QR 코드 (같은 Wi-Fi, 완전 오프라인)
외부 사이트 없이 내 PC에서 직접 생성합니다. *(스크린샷의 IP는 예시입니다.)*

![TwoMinLeft 오프라인 Local Wi-Fi QR 코드 팝업](images/09-local-qr.png)

### 옵션 A: Pinggy (SSH)
가입 없이 기본 `ssh.exe`로 바로 무료 링크를 엽니다(링크당 60분). **Pinggy (SSH)**를 누르고 파란 URL이 뜨면 **Copy Public URL**을 클릭하세요.

![TwoMinLeft 설정에서 Pinggy SSH 링크 활성 화면](images/09-share-pinggy.png)

무료 Pinggy 링크를 처음 열면 안내 화면이 뜹니다. 발표자에게 **Enter site**만 누르면 바로 타이머로 들어간다고 안내하면 됩니다.

![Pinggy 첫 접속 안내 화면](images/09b-pinggy-warning.png)

### 옵션 B: Cloudflare Tunnel
시간 제한 없는 무료 링크입니다. Pinggy와 달리 `cloudflared` 보조 프로그램이 `TwoMinLeft.exe`에 **포함되어 있지 않으므로** 한 번만 별도 설치해야 합니다.

- **Windows:** `winget install Cloudflare.cloudflared` (또는 `cloudflared.exe`를 `TwoMinLeft_v0.1.3.exe`와 같은 폴더에 저장)
- **macOS:** `brew install cloudflared`
- **직접 다운로드:** [Cloudflare 공식 `cloudflared` 다운로드 페이지](https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/)

설치 후 **Cloudflare Tunnel**을 누르고 5~15초 뒤 DNS 확인이 끝나면 **Copy Public URL**을 클릭합니다. 학회용 고정 링크가 필요하면 아래 Named Tunnel 칸에 본인의 **Token**과 **URL**을 입력합니다.

![TwoMinLeft 설정에서 Cloudflare Tunnel 링크 활성 화면](images/10-share-cloudflare.png)

### 발표자 브라우저 화면

어떤 방식으로 접속해도 발표자는 설치 없이 동일한 화면을 봅니다.

1. **Speaker Lobby:** 목록에서 본인 발표를 고르거나 **Stage View**로 현재 발표자를 따라갑니다.

![웹 브라우저 Speaker Lobby 화면](images/11-web-lobby.png)

2. **실시간 타이머:** 시작 즉시 큰 숫자와 진행 바 화면이 나타납니다. **Corner**, **¼**, **Half**, **Full**, **Pop-out**으로 크기를 조절합니다.

![웹 브라우저 실시간 발표자 타이머 화면](images/12-web-live-timer.png)

---

## 7. 설정 (`Ctrl + ,` / `⌘ + ,`)

상단 메뉴 **Settings** 또는 **`Ctrl + ,`** (macOS: **`⌘ + ,`**)로 엽니다.

- **General**
  - **Audio:** 알림음 설정 및 **Sound Test**로 볼륨 확인.
  - **Window & Stage Display:** 항상 위(`T`), 컨트롤 숨기기(`H`), **Stage Display(`D`)**, 드래그 가능한 **Mini Timer(`I`)**.
  - **Web Mirror:** 로컬 미러 서버, LAN 링크 복사, **Pinggy** / **Cloudflare** 외부 링크 시작.
  - **Named Tunnel (선택):** 본인 Cloudflare 도메인용 Token과 URL 입력 (내 PC에만 저장).
  - **Queue & Speaker Messages:** Buffer 후 자동 시작, 메시지 깜빡임, 15초 자동 숨김 설정.
- **Guide:** 앱 내 단축키와 사용법 확인.
- **About:** 현재 버전(`v0.1.3`) 및 라이선스 정보.

![TwoMinLeft 설정 창](images/07-settings.png)

---

## 진행할 때 유용한 팁

- **Wi-Fi 없어도 OK:** 타이머 자체는 완전 오프라인이며, 링크 공유 시에만 네트워크가 필요합니다.
- **노트북 절전 모드 해제:** 긴 세션 동안 진행자 노트북이 잠들지 않게 설정해 두세요.
- **소리 미리 체크:** 첫 발표 전 **Settings → Sound Test**를 눌러두면 안심할 수 있습니다.
- **안심 `Esc` 키:** **`Esc`**는 팝업을 닫거나 전체화면을 종료할 뿐, 타이머를 끄지는 않습니다.

[← README로 돌아가기](../README.ko.md)
