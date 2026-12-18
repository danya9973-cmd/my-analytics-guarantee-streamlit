#!/bin/zsh
# 원본 저장소(my-analytics-guarantee)에서 검증을 통과해 publish_site.py 가 내놓은 스냅샷과 앱 코드만 이 공개 저장소로 복사한다.
# 원천 데이터 · duckdb · rules · records 는 복사하지 않는다.
set -e
HERE=${0:A:h:h}
SRC=${1:-$HERE/../my-analytics-guarantee}
cp "$SRC"/site/data/snapshot_weekly.json "$SRC"/site/data/snapshot_monthly.json "$HERE"/site/data/
cp "$SRC"/streamlit_app.py "$SRC"/requirements.txt "$HERE"/
cp "$SRC"/dash/*.py "$HERE"/dash/
cp "$SRC"/.streamlit/config.toml "$HERE"/.streamlit/
mkdir -p "$HERE"/site/assets/logo
cp "$SRC"/site/assets/logo/gcgf-signature.png "$HERE"/site/assets/logo/   # 재단 CI 시그니처(사이드바 로고)
echo "복사 끝 — git -C \"$HERE\" status 로 바뀐 파일을 보고 커밋 · push 하세요"
