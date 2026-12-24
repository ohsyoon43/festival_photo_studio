# 축제 사진관 전시 앱

## 1. Supabase
1. supabase.com에서 새 프로젝트를 만듭니다.
2. SQL Editor에 `schema.sql` 전체를 붙여 넣고 Run.
3. Project Settings > API Keys에서 URL, anon(publishable) 키, service_role(secret) 키를 확인합니다.

## 2. GitHub
새 저장소에 이 폴더의 내용을 모두 올립니다. `assets`, `.streamlit` 폴더 구조를 그대로 유지하세요.
진짜 키가 든 `secrets.toml`은 절대 올리지 마세요.

## 3. Streamlit Community Cloud
1. share.streamlit.io에서 저장소를 선택하고 Main file은 `app.py`.
2. Advanced settings에서 Python 3.12를 고르고, Secrets에 `.streamlit/secrets.toml.example` 형식으로 키를 입력합니다.
3. Deploy.

## 4. 사용
- 관리자(노트북): 앱 주소. 초기 비밀번호 0000, 로그인 후 바로 바꾸세요.
- 전시(전자교탁): `앱주소/?view=display&embed=true` 를 열고 "전체화면으로 전시 시작"을 누릅니다. 안 되면 F11.

## 전시 화면 조작
- 방향키(←, →) 또는 아래 ◀ ▶ 버튼으로 슬라이드 이동
- 아래 가운데 숫자가 현재 슬라이드 / 전체
- 관리자 왼쪽 메뉴에서도 이동, 일시정지 가능
- 이전에 만든 schema.sql을 이미 실행했다면 새 Supabase 프로젝트에서 새 schema.sql을 실행

## 행사 전 점검
- 전날 접속해서 Supabase와 Streamlit이 잠들어 있지 않은지 확인
- 실제 CR2 5장 업로드: 방향, 화질 확인
- 전자교탁 절전 모드와 알림 끄기
- 전시 주소와 사진 주소는 아는 사람은 볼 수 있으니 외부에 공유하지 않기
