# 보증 심사 처리 대시보드 (Streamlit)

주간 · 월간 운영 파이프라인이 낸 스냅샷(`site/data/snapshot_*.json`)을 읽어 보여 주는 화면입니다.
화면은 스냅샷을 읽기만 하고 숫자를 다시 세지 않습니다. 원천 데이터와 계산 파이프라인은 이 저장소에 없습니다.

## 실행
```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
```

## 갱신
원본 저장소에서 파이프라인 → 검증 → publish_site.py 를 돌린 뒤:
```bash
tools/sync.sh            # 스냅샷과 앱 코드만 복사
git add -A && git commit -m "WXX 스냅샷" && git push
```
