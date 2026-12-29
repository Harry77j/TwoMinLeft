<div align="center">

[English](README.md) | **한국어**

# <img src="docs/logo.svg" alt="TwoMinLeft logo" width="38" height="38"> TwoMinLeft

*"교수님.. 언제 끝..."*

**발표 시간을 지켜주는 무료 오프라인 타이머이며, 스마트폰과도 실시간 연동됩니다.**  
계정 생성이나 구독 없이 브라우저에서 즉시 실행하세요.

[![Version](docs/badges/version.svg)](https://github.com/Harry77j/TwoMinLeft/releases)
[![Free](docs/badges/free.svg)](LICENSE)
[![Platform](docs/badges/platform.svg)](#빠른-시작-설치-없음)
[![License: MIT](docs/badges/license.svg)](LICENSE)

**[▶ 웹 타이머 열기 (설치 없음)](https://harry77j.github.io/TwoMinLeft/)** • **[⬇️ Windows .exe 받기](#데스크톱-앱-선택)** • **[그림으로 보는 가이드](docs/guide.ko.md)**

</div>

<p align="center">
  <img src="docs/demo.gif" alt="TwoMinLeft 데모: Ready, Talk, Warning, Live Message, Q&A, Stage Display, Web Mirror" width="840">
</p>

---

## 빠른 시작 (설치 없음)

Windows, macOS, 태블릿, 스마트폰 어디서든 바로 사용 가능합니다.

1. **[harry77j.github.io/TwoMinLeft](https://harry77j.github.io/TwoMinLeft/)** 접속
2. **Talk** / **Q&A** 시간 입력 또는 `5+2` 같은 프리셋 선택
3. **`Enter`** 또는 **`Space`**로 타이머 시작

인터넷이 끊겨도 문제없습니다. 브라우저의 *"홈 화면에 추가"* 기능을 통해 앱처럼 편리하게 사용 가능합니다.

---

## 데스크톱 앱 (선택)

듀얼 모니터용 **Stage Display(`D`)**, **발표자 큐 CSV(`Q`)**, **라이브 메시지(`S`)**, **QR 폰 미러** 기능이 필요하다면 데스크톱 버전을 추천합니다.

### Windows
1. [Releases](https://github.com/Harry77j/TwoMinLeft/releases/latest)에서 **`TwoMinLeft_v0.1.1.exe`** 다운로드
2. 파일 더블 클릭하여 실행 (설치 과정 없는 완전 오프라인 방식)
3. **`Enter`** 또는 **`Space`**로 시작

**자주 쓰는 키:** `Enter` 시작/일시정지 • `N` 다음 단계 • `D` 보조 화면 • `S` 메시지

<details>
<summary>처음 실행할 때 Windows 경고창이 뜨나요?</summary>

무료 개인 오픈소스 프로젝트라 유료 코드 서명이 포함되어 있지 않습니다. 처음 한 번만 안내창이 뜰 수 있으며, **추가 정보 → 실행**을 클릭하면 정상적으로 작동합니다.

<p align="center">
  <img src="docs/images/smartscreen-steps.png" alt="Windows SmartScreen 안내: 추가 정보 클릭 후 실행 클릭" width="640">
</p>

</details>

### macOS
웹 타이머는 Safari나 Chrome에서 바로 사용 가능합니다. 데스크톱 앱이 필요하다면 아래 절차를 따르세요.

1. [Releases](https://github.com/Harry77j/TwoMinLeft/releases/latest)에서 **`TwoMinLeft_macOS.zip`** 다운로드 및 압축 해제
2. `TwoMinLeft.app`을 응용 프로그램 폴더로 이동
3. 미서명 앱이므로 첫 실행 시 **우클릭 → 열기** 선택

Python으로 직접 실행할 수도 있습니다 (Python 3.10+ 필요, 외부 패키지 설치 불필요):

```bash
git clone https://github.com/Harry77j/TwoMinLeft.git
cd TwoMinLeft
python3 timer_app.py
```

macOS에서 `⌘ + ,`를 누르면 설정창이 열립니다. Homebrew Python에 tkinter가 없다면 `brew install python-tk`를 먼저 실행하세요.

---

## 주요 장점

학회 좌장, 대학원생, 교수님이 불안정한 Wi-Fi나 구독료 걱정 없이 쓰도록 만들었습니다.

- **오프라인 우선:** 인터넷 연결 없이 노트북 하나로 모든 작업이 가능합니다.
- **가독성 높은 화면:** 블랙 배경, 노란 경고, 빨간 초과 표시 및 선택형 알림음을 지원합니다.
- **보조 화면(`D`):** 발표자만 확인하는 큰 숫자 화면입니다. 버튼 하나로 크기를 조절합니다 (**Corner | ¼ | Half | Full**).
- **조용한 메시지(`S`):** 발표를 방해하지 않고 *"마무리해 주세요"*, *"마이크를 가까이 대주세요"* 같은 안내를 띄웁니다.
- **폰 연동:** QR 코드나 링크를 통해 발표자 폰으로 화면을 실시간 공유합니다.

---

## 오프라인이 기본입니다 (폰 연동은 선택)

사용자가 직접 켜지 않는 한 어떤 데이터도 외부로 나가지 않습니다.

- **같은 Wi-Fi 사용 시 (기본):** 오른쪽 아래 **Local**을 누르면 QR 코드와 링크가 나타납니다. 인터넷 없이도 같은 네트워크라면 즉시 연결됩니다.
- **다른 Wi-Fi / 모바일 데이터 사용 시 (선택):** 노트북은 발표용, 폰은 데이터로 확인하고 싶을 때 **Online ▾**을 누르세요. 앱이 켜져 있는 동안만 유효한 **임시 링크**를 생성합니다(계정 및 클라우드 저장 없음). 활성화 시 초록색(**● Online**)으로 표시되며, **Stop Online**을 누르거나 앱을 닫으면 즉시 연결이 끊깁니다.
- **깔끔한 발표자 화면:** Stage Display(`D`)와 폰 화면에서는 `N to advance` 같은 진행자용 힌트를 자동으로 숨깁니다.

<details>
<summary><b>단축키 모아보기</b></summary>

| 키 | 동작 |
|---|---|
| `Enter` / `Space` | 시작 / 일시정지 (`Space`는 입력창 밖에서 동작) |
| `P` | 일시정지 (보조 키) |
| `아무 키` | 일시정지 해제 |
| `N` / `R` | 다음 단계 / 초기화 |
| `=` / `-` | 30초 추가 / 감소 |
| `D` / `I` | Stage Display / 미니 타이머 |
| `S` | 발표자에게 메시지 전송 |
| `Q` / `L` | 발표자 큐 / 세션 로그 |
| `H` / `F` | 컨트롤 숨기기 / 전체화면 |
| `M` / `T` | 소리 끄기 / 항상 위에 고정 |
| `Ctrl + ,` (`⌘ + ,`) | 설정 & 가이드 열기 |
| `Esc` | 팝업 닫기 / 전체화면 종료 |

</details>

<details>
<summary><b>발표자 큐 & CSV 가져오기 (`Q`)</b></summary>

- 발표 순서를 미리 등록하고 시간 수정 및 순서 변경을 관리합니다.
- [`sample_speakers.csv`](sample_speakers.csv) 형식으로 엑셀/시트 일정을 한 번에 불러옵니다.
- 발표자가 본인 링크(`?speaker=1`, `?speaker=2` ...)를 열면 초록색 점이 표시됩니다.
- **Copy All Links** 버튼으로 전체 링크를 한 번에 복사합니다.
- 상세 설명은 [docs/guide.ko.md](docs/guide.ko.md)를 참고하세요.

</details>

<details>
<summary><b>고급: 외부 링크 옵션 (다른 Wi-Fi / 모바일 데이터)</b></summary>

폰이나 발표자가 다른 네트워크에 있다면 **Online ▾** 버튼 또는 **설정(`Ctrl + ,` / `⌘ + ,`)**에서 선택합니다.

1. **Public Link (시간 제한 없음) - Cloudflare:** 별도 제한 없이 무료로 사용합니다.
2. **Quick Link (60분) - Pinggy:** 빠르게 열 수 있는 60분 무료 링크입니다.
3. **내 도메인 연결 (선택):** Cloudflare 도메인이 있다면 설정의 Tunnel Token과 URL을 입력해 고정 링크로 씁니다. 토큰은 내 PC(`timer_config.json`, gitignore 처리)에만 저장됩니다.

참고: 학교나 기관의 Wi-Fi 정책에 따라 외부 링크가 차단될 수 있습니다. 오프라인 모드와 같이 Wi-Fi를 공유하는 방식은 문제없이 동작하며, 발표자는 별도 설치나 로그인이 필요 없습니다.

</details>

<details>
<summary><b>SHA256 체크섬 & 소스 직접 실행 / 빌드</b></summary>

**SHA256 (`TwoMinLeft_v0.1.1.exe`):**  
`FD0CF36FA8360F71E02085CA282EEE87BF00EC38A327585A6666496D63D8B12C`

Python 3.10+ 환경에서 직접 실행할 수 있습니다 (외부 패키지 불필요):

```bash
git clone https://github.com/Harry77j/TwoMinLeft.git
cd TwoMinLeft
python timer_app.py   # macOS/Linux: python3 timer_app.py
```

Windows `.exe` 직접 빌드 방법:

```bash
pip install pyinstaller
python -m PyInstaller --onefile --windowed --clean --noconfirm --icon "docs\twominleft.ico" --add-data "docs\twominleft.ico;." --name "TwoMinLeft_v0.1.1" "timer_app.py"
```

</details>

---

## 라이선스

[MIT License](LICENSE)
