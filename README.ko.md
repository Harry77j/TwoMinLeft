<div align="center">

[English](README.md) | **한국어**

# <img src="docs/logo.svg" alt="TwoMinLeft logo" width="38" height="38"> TwoMinLeft

*"쉬는 시간은 지켜져야 합니다."*

**발표 시간과 휴대폰 동기화를 한 번에 잡는 무료·오프라인 타이머.**  
100% 무료 오픈소스 · 계정 없음 · 구독 없음.

[![Version](docs/badges/version.svg)](https://github.com/Harry77j/TwoMinLeft/releases)
[![Free](docs/badges/free.svg)](LICENSE)
[![Platform](docs/badges/platform.svg)](#빠른-시작-설치-없음)
[![License: MIT](docs/badges/license.svg)](LICENSE)

**[▶ 웹 타이머 열기 (설치 없음)](https://harry77j.github.io/TwoMinLeft/)** • **[⬇️ Windows .exe (선택)](#오프라인-데스크톱-앱-선택-windows-exe)** • **[사용 가이드](docs/guide.md)**

</div>

<p align="center">
  <img src="docs/demo.gif" alt="TwoMinLeft 데모: Ready, Talk, Warning, Live Message, Q&A, Stage Display, Web Mirror" width="840">
</p>

---

## 빠른 시작 (설치 없음)

1. **[harry77j.github.io/TwoMinLeft](https://harry77j.github.io/TwoMinLeft/)** 열기 (Windows · macOS · 태블릿 · 폰).
2. **Talk** / **Q&A** 분을 직접 입력하거나 프리셋(`5+2` 등) 선택.
3. **`Enter`** 또는 **`Space`**를 눌러 시작.

첫 로드 후에는 오프라인에서도 동작하며, 브라우저에서 *"홈 화면에 추가 / 앱 설치"*로 PWA 앱처럼 보안 경고 없이 쓸 수 있습니다.

---

## 오프라인 데스크톱 앱 (선택, Windows .exe)

듀얼 모니터용 **Stage Display(`D`)**, **발표자 큐 CSV(`Q`)**, **라이브 메시지(`S`)**, **오프라인 QR 폰 미러**가 필요하다면 데스크톱 버전을 사용하세요.

1. [Releases](https://github.com/Harry77j/TwoMinLeft/releases/latest)에서 **`TwoMinLeft_v0.1.1.exe`** 다운로드.
2. 더블 클릭으로 실행 (설치 없음 · 계정 없음 · 완전 오프라인).
3. **`Enter`** 또는 **`Space`**로 타이머 시작.

**핵심 단축키:** `Enter` 시작/일시정지 • `N` 다음 단계 • `D` 보조 화면 • `S` 메시지

<details>
<summary>처음 실행 시 Windows 보안 안내가 뜰 때</summary>

무료 오픈소스 미서명 `.exe` 특성상 Windows SmartScreen 안내가 한 번 뜰 수 있습니다. **추가 정보 → 실행**을 클릭하세요.

<p align="center">
  <img src="docs/images/smartscreen-steps.png" alt="Windows SmartScreen 안내: 추가 정보 클릭 후 실행 클릭" width="640">
</p>

</details>

### macOS에서 실행하기 (앱 다운로드 또는 Python)

설치가 필요 없는 **[웹 타이머](https://harry77j.github.io/TwoMinLeft/)**는 macOS Safari·Chrome에서도 바로 동작합니다(오프라인 PWA 지원).

데스크톱 앱은 [Releases](https://github.com/Harry77j/TwoMinLeft/releases/latest)에서 **`TwoMinLeft_macOS.zip`**을 받아 압축을 푼 뒤 `TwoMinLeft.app`을 응용 프로그램 폴더로 옮기세요. 미서명 앱이므로 처음 실행할 때는 **우클릭 → 열기**로 실행하면 됩니다.

Python으로 직접 실행하려면(Python 3.10+, 외부 패키지 0개):

```bash
git clone https://github.com/Harry77j/TwoMinLeft.git
cd TwoMinLeft
python3 timer_app.py
```

macOS에서는 `⌘ + ,`로 설정이 열립니다. Homebrew Python에서 tkinter가 없다면 `brew install python-tk`를 먼저 실행하세요.

---

## 왜 TwoMinLeft인가요?

학회 좌장, 학생, 교수님이 구독료나 불안정한 학회 Wi-Fi 걱정 없이 발표 시간을 깔끔하게 관리할 수 있도록 만들었습니다.

- **오프라인 기본:** 인터넷 없이 노트북에서 단독 실행.
- **시인성 높은 화면:** 순수 블랙 배경, 노란 경고, 빨간 초과 표시, 선택형 알림음.
- **보조 화면(`D`):** 발표자용 큰 숫자 화면 + 원클릭 크기 조절(**Corner | ¼ | Half | Full**).
- **라이브 메시지(`S`):** *"마무리해 주세요"*, *"마이크 가까이 말씀해 주세요"* 같은 짧은 안내 표시.
- **필요할 때만 폰 연동:** 내 폰이나 발표자 폰에서 실시간으로 남은 시간 확인.

---

## 오프라인 기본 (선택형 폰 연동)

기본적으로 모든 동작은 100% 오프라인이며, 직접 켜지 않는 한 어떤 데이터도 외부로 나가지 않습니다.

- **같은 Wi-Fi (기본):** 우측 하단 **Local** 버튼을 누르면 QR 코드와 링크가 열립니다. 인터넷·외부 서버 없이 같은 Wi-Fi의 폰/태블릿에서 바로 볼 수 있습니다.
- **다른 Wi-Fi / 모바일 데이터 (선택, 기본 꺼짐):** 노트북으로 발표하고 폰 데이터로 확인해야 할 때는 **Online ▾** 버튼으로 **실행 중에만 유지되는 임시 링크**를 만들 수 있습니다(계정 없음 · 클라우드 저장 없음). 활성화되면 초록색(**● Online**)으로 표시되며, 폰 화면 꺼짐을 방지하고, **Stop Online**을 누르거나 앱을 닫으면 즉시 사라집니다.
- **깔끔한 발표자 화면:** Stage Display(`D`)와 폰 미러 화면에서는 `N to advance`, `Press Enter to pause` 같은 진행자용 힌트를 자동으로 숨깁니다.

<details>
<summary><b>단축키 전체 보기</b></summary>

| 키 | 동작 |
|---|---|
| `Enter` / `Space` | 시작 또는 일시정지 (`Space`는 입력창 밖에서 동작) |
| `P` | 일시정지 (보조 단축키) |
| `아무 키` | 일시정지 상태에서 재개 |
| `N` / `R` | 다음 단계 / 초기화 |
| `=` / `-` | 30초 추가 / 감소 |
| `D` / `I` | Stage Display / 미니 타이머 |
| `S` | 발표자 메시지 전송 |
| `Q` / `L` | 발표자 큐 / 세션 로그 |
| `H` / `F` | 컨트롤 숨김 / 전체화면 |
| `M` / `T` | 알림음 음소거 / 항상 위 |
| `Ctrl + ,` (`⌘ + ,`) | 설정 및 가이드 열기 |
| `Esc` | 팝업 닫기 / 전체화면 종료 |

</details>

<details>
<summary><b>발표자 큐 & CSV 가져오기 (`Q`)</b></summary>

- 발표 순서를 미리 정리하고 시간 수정·순서 변경 가능.
- [`sample_speakers.csv`](sample_speakers.csv) 형식으로 스프레드시트 일괄 가져오기 지원.
- 발표자가 자기 링크(`?speaker=1`, `?speaker=2`, ...)를 열면 초록 점 표시.
- **Copy All Links** 버튼으로 전체 링크를 한 번에 복사.
- 전체 화면 가이드: [docs/guide.md](docs/guide.md) (영문).

</details>

<details>
<summary><b>고급: 외부 링크 옵션 (다른 Wi-Fi / 모바일 데이터)</b></summary>

발표자나 폰이 다른 네트워크에 있을 때 **Online ▾** 버튼 또는 **설정(`Ctrl + ,` / `⌘ + ,`)**에서 선택할 수 있습니다.

1. **Public Link (시간 제한 없음) - Cloudflare:** 고정 시간 제한 없는 무료 링크.
2. **Quick Link (60분) - Pinggy:** 빠른 설정, 60분 무료 링크.
3. **커스텀 도메인 (선택):** Cloudflare 도메인을 보유하고 있다면 설정에 Tunnel Token과 URL을 입력해 고정 링크로 쓸 수 있습니다. 토큰은 내 PC(`timer_config.json`, gitignore 처리)에만 저장됩니다.

참고: 보안이 엄격한 대학/기관망에서는 외부 링크가 차단될 수 있습니다. 오프라인 모드와 같은 Wi-Fi 공유는 항상 동작하며, 발표자는 설치나 계정이 필요 없습니다.

</details>

<details>
<summary><b>체크섬(SHA256) 확인 & 소스 직접 실행/빌드</b></summary>

**SHA256 (`TwoMinLeft_v0.1.1.exe`):**  
`FD0CF36FA8360F71E02085CA282EEE87BF00EC38A327585A6666496D63D8B12C`

Python 소스에서 직접 실행하기 (Python 3.10+, 외부 패키지 없음):

```bash
git clone https://github.com/Harry77j/TwoMinLeft.git
cd TwoMinLeft
python timer_app.py   # macOS/Linux: python3 timer_app.py
```

Windows `.exe` 직접 빌드:

```bash
pip install pyinstaller
python -m PyInstaller --onefile --windowed --clean --noconfirm --icon "docs\twominleft.ico" --add-data "docs\twominleft.ico;." --name "TwoMinLeft_v0.1.1" "timer_app.py"
```

</details>

---

## 라이선스

[MIT License](LICENSE)
