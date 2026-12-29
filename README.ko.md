<div align="center">

[English](README.md) | **한국어**

# <img src="docs/logo.svg" alt="TwoMinLeft logo" width="38" height="38"> TwoMinLeft

*"교수님, 발표 언제 끝나나요...?"*

학회나 세미나에서 좌장과 발표자 사이에 미묘한 긴장감이 흐르는 순간이 있죠.  
불안정한 Wi-Fi나 복잡한 설치 없이 브라우저만 열면 바로 쓰는 **무료 오프라인 타이머**입니다.  
계정도, 구독도 없습니다.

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

Windows, macOS, 태블릿, 스마트폰 어디서나 열기만 하면 됩니다.

1. **[harry77j.github.io/TwoMinLeft](https://harry77j.github.io/TwoMinLeft/)** 접속
2. **Talk** / **Q&A** 분 입력 또는 `5+2` 같은 프리셋 선택
3. **`Enter`** 또는 **`Space`**로 시작

한 번 열어두면 인터넷이 끊겨도 그대로 돌아갑니다. 브라우저의 *"홈 화면에 추가"*로 앱처럼 두고 쓰셔도 됩니다.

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
웹 타이머는 Safari나 Chrome에서 바로 열립니다. 데스크톱 앱이 필요하다면 아래 순서대로 설치하세요.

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

## 단순한 시계 그 이상

발표자는 열변을 토하고, 진행자는 흐름을 끊지 않으면서 시간을 지켜야 하죠. 그럴 때 필요한 것만 담았습니다.

- **인터넷이 끊겨도 걱정 없음:** 오프라인을 기본으로 설계해 노트북 하나면 어디서든 안정적으로 돌아갑니다.
- **발표자와 진행자 모두를 배려:** 완전 블랙 배경에 큼직한 숫자, 노란 경고·빨간 초과 표시, 선택형 알림음을 넣었습니다.
- **보조 화면(`D`):** 발표자만 볼 수 있는 깔끔한 화면입니다. 버튼 하나로 크기를 바꿉니다 (**Corner | ¼ | Half | Full**).
- **조용한 메시지(`S`):** 흐름을 끊지 않고 *"마무리해 주세요"*, *"마이크를 가까이 대주세요"* 같은 메모를 띄웁니다.
- **간편한 스마트폰 연동:** QR 코드 하나로 발표자 폰이나 내 폰에서 남은 시간을 실시간으로 함께 봅니다.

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

참고: 학교나 기관의 Wi-Fi 정책에 따라 외부 링크가 차단될 수 있습니다. 오프라인 모드와 같은 Wi-Fi로 공유하는 방식은 문제없이 동작하며, 발표자는 별도 설치나 로그인이 필요 없습니다.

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
