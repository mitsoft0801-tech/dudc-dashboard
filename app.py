import os
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# -------------------------------------------------------------
# 0. Streamlit 기본 페이지 설정
# -------------------------------------------------------------
st.set_page_config(
    page_title="대구도시개발공사 & 국토교통부 실거래 주거비 절감액 비교 대시보드",
    page_icon="🏢",
    layout="wide",
    initial_sidebar_state="expanded",
)

# 맑은 고딕 한글 폰트 설정
plt.rc("font", family="Malgun Gothic")
plt.rcParams["axes.unicode_minus"] = False


# -------------------------------------------------------------
# 1. 데이터 로드 및 캐싱 함수 (들여쓰기 오류 수정 완료)
# -------------------------------------------------------------
@st.cache_data
def load_data():
  paths_to_check = [
      os.path.join(r"D:\DUDC", "분석용_통합데이터_3개년.csv"),
      "분석용_통합데이터_3개년.csv",
      os.path.join(r"D:\DUDC", "test_3y.csv"),
      "test_3y.csv",
      os.path.join(r"D:\DUDC", "분석용_통합데이터.xlsx"),
      "분석용_통합데이터.xlsx",
      os.path.join(r"D:\DUDC", "분석용_통합데이터.csv"),
      "분석용_통합데이터.csv",
  ]

  target_path = None
  for p in paths_to_check:
    if os.path.exists(p):
      target_path = p
      break

  if target_path is None:
    st.error("❌ 데이터 파일을 찾을 수 없습니다. D:\\DUDC 폴더 내 파일을 확인해 주세요.")
    st.stop()

  # 파일 읽기
  if target_path.endswith(".csv"):
    df = pd.read_csv(target_path, low_memory=False)
  else:
    df = pd.read_excel(target_path)

  # 데이터 타입 및 결측치 정제
  df["출처"] = df["출처"].astype(str).str.strip()
  df["공급유형"] = df["공급유형"].astype(str).str.strip()
  df["지역키"] = df["지역키"].astype(str).str.strip()
  df["면적유형"] = df["면적유형"].astype(str).str.strip()
  df["계약년도"] = (
      pd.to_numeric(df["계약년도"], errors="coerce").fillna(0).astype(int)
  )
  df["보증금_만원"] = pd.to_numeric(df["보증금_만원"], errors="coerce").fillna(0)
  df["월세_만원"] = pd.to_numeric(df["월세_만원"], errors="coerce").fillna(0)
  df["전용면적"] = pd.to_numeric(df["전용면적"], errors="coerce").fillna(0)

  return df, target_path


df, loaded_file_path = load_data()

# -------------------------------------------------------------
# 2. 사이드바 네비게이션
# -------------------------------------------------------------
st.sidebar.title("🏢 대구광역시 주거비")
st.sidebar.caption("대구도시개발공사 & 국토교통부 주거비 실거래 융합 플랫폼")

menu = st.sidebar.radio(
    "📊 분석 메뉴 선택",
    [
        "주거비 절감액 시뮬레이터",
        "지역별 임대료 격차 맵",
        "공급유형별 시장 경쟁력 진단",
        "시계열 가격 트렌드",
    ],
)

st.sidebar.divider()
st.sidebar.markdown(f"""
**데이터 활용 현황**
* **대구도시개발공사**: {len(df[df['출처'] == '대구도시개발공사']):,}건
* **국토교통부 실거래**: {len(df[df['출처'] == '국토교통부']):,}건
* **총 분석 데이터**: {len(df):,}건
""")


# -------------------------------------------------------------
# [Page 1] 주거비 절감액 시뮬레이터
# -------------------------------------------------------------
if menu == "주거비 절감액 시뮬레이터":
  st.title("💰 공공임대 vs 민간 실거래 주거비 절감액 시뮬레이터")
  st.markdown(
      "시민이 희망하는 **지역(동), 면적 구분, 공공 공급유형**을 선택하면 동일"
      " 입지의 민간 실거래가 대비 **연간 절감액**과 **보증금 경감 효과**를"
      " 실시간 산출합니다."
  )

  df_dudc = df[df["출처"] == "대구도시개발공사"]
  df_molit = df[df["출처"] == "국토교통부"]

  col1, col2, col3 = st.columns(3)
  with col1:
    dudc_dongs = sorted(
        [d for d in df_dudc["지역키"].dropna().unique() if d and d != "nan"]
    )
    selected_dong = st.selectbox(
        "1. 거주 희망 지역 (동 선택)",
        dudc_dongs,
        index=dudc_dongs.index("수성구 지산동")
        if "수성구 지산동" in dudc_dongs
        else 0,
    )
  with col2:
    selected_area = st.selectbox(
        "2. 희망 전용면적 구분",
        [
            "소형 (60㎡ 이하)",
            "중소형 (60㎡ 초과~85㎡ 이하)",
            "중형 (85㎡ 초과)",
        ],
    )
  with col3:
    supplies = sorted(
        [s for s in df_dudc["공급유형"].dropna().unique() if s and s != "nan"]
    )
    selected_supply = st.selectbox("3. 비교 희망 공공 공급유형", supplies)

  dudc_sub = df_dudc[
      (df_dudc["지역키"] == selected_dong)
      & (df_dudc["면적유형"] == selected_area)
      & (df_dudc["공급유형"] == selected_supply)
  ]

  molit_sub = df_molit[
      (df_molit["지역키"] == selected_dong)
      & (df_molit["면적유형"] == selected_area)
  ]

  dudc_dep = (
      dudc_sub["보증금_만원"].mean()
      if not dudc_sub.empty
      else df_dudc[df_dudc["공급유형"] == selected_supply]["보증금_만원"].mean()
  )
  dudc_rent = (
      dudc_sub["월세_만원"].mean()
      if not dudc_sub.empty
      else df_dudc[df_dudc["공급유형"] == selected_supply]["월세_만원"].mean()
  )

  molit_dep = (
      molit_sub["보증금_만원"].mean()
      if not molit_sub.empty
      else df_molit[df_molit["면적유형"] == selected_area]["보증금_만원"].mean()
  )
  molit_rent = (
      molit_sub["월세_만원"].mean()
      if not molit_sub.empty
      else df_molit[df_molit["면적유형"] == selected_area]["월세_만원"].mean()
  )

  dudc_dep = 0 if np.isnan(dudc_dep) else dudc_dep
  dudc_rent = 0 if np.isnan(dudc_rent) else dudc_rent
  molit_dep = 0 if np.isnan(molit_dep) else molit_dep
  molit_rent = 0 if np.isnan(molit_rent) else molit_rent

  yearly_saving = ((molit_rent - dudc_rent) * 12) + (
      (molit_dep - dudc_dep) * 0.04
  )
  dep_saving_pct = (1 - (dudc_dep / molit_dep)) * 100 if molit_dep > 0 else 0

  st.divider()
  m1, m2, m3, m4 = st.columns(4)
  m1.metric(
      "🏢 대구도시개발공사 보증금",
      f"{dudc_dep:,.0f} 만원",
      f"-{molit_dep - dudc_dep:,.0f} 만원",
  )
  m2.metric(
      "🏢 대구도시개발공사 월세",
      f"{dudc_rent:,.1f} 만원",
      f"-{molit_rent - dudc_rent:,.1f} 만원",
  )
  m3.metric(
      "💵 연간 실질 주거비 절감액",
      f"{yearly_saving:,.0f} 만원/년",
      delta="민간 대비 절감",
  )
  m4.metric("📉 보증금 부담 경감률", f"{dep_saving_pct:.1f} %", delta="비용 경감")

  st.markdown("<br>", unsafe_allow_html=True)
  fig = go.Figure()
  fig.add_trace(
      go.Bar(
          name="대구도시개발공사",
          x=["보증금 (만원)", "연간 월세 총액 (만원)"],
          y=[dudc_dep, dudc_rent * 12],
          marker_color="#2ecc71",
          text=[f"{dudc_dep:,.0f}만", f"{dudc_rent * 12:,.0f}만"],
          textposition="auto",
      )
  )
  fig.add_trace(
      go.Bar(
          name="국토교통부 실거래 평균",
          x=["보증금 (만원)", "연간 월세 총액 (만원)"],
          y=[molit_dep, molit_rent * 12],
          marker_color="#3498db",
          text=[f"{molit_dep:,.0f}만", f"{molit_rent * 12:,.0f}만"],
          textposition="auto",
      )
  )
  fig.update_layout(
      barmode="group",
      title=f"[{selected_dong}] {selected_supply} vs 민간 실거래 가격 비교",
      height=430,
      yaxis_title="금액 (만원)",
  )
  st.plotly_chart(fig, use_container_width=True)


# -------------------------------------------------------------
# [Page 2] 지역별 임대료 격차 맵
# -------------------------------------------------------------
elif menu == "지역별 임대료 격차 맵":
  st.title("🗺️ 대구 주요 동별 임대료 격차 및 할인율 분석")
  st.markdown(
      "대구시 법정동별 **공공임대 평균 임대료 vs 민간 실거래가 격차**와 **월세"
      " 할인율**을 비교합니다."
  )

  dudc_dong = (
      df[df["출처"] == "대구도시개발공사"]
      .groupby("지역키")
      .agg(
          공사_보증금=("보증금_만원", "mean"),
          공사_월세=("월세_만원", "mean"),
          공사_건수=("보증금_만원", "count"),
      )
      .reset_index()
  )

  molit_dong = (
      df[df["출처"] == "국토교통부"]
      .groupby("지역키")
      .agg(
          민간_보증금=("보증금_만원", "mean"),
          민간_월세=("월세_만원", "mean"),
          민간_건수=("보증금_만원", "count"),
      )
      .reset_index()
  )

  merged_dong = pd.merge(dudc_dong, molit_dong, on="지역키", how="inner")
  merged_dong["월세할인율(%)"] = (
      (1 - (merged_dong["공사_월세"] / merged_dong["민간_월세"])) * 100
  ).round(1)
  merged_dong["보증금할인율(%)"] = (
      (1 - (merged_dong["공사_보증금"] / merged_dong["민간_보증금"]))
      * 100
  ).round(1)

  col1, col2 = st.columns([1.1, 0.9])
  with col1:
    st.subheader("📊 주요 동별 민간 대비 월세 할인율 TOP 10 (%)")
    top_discount = (
        merged_dong[merged_dong["공사_건수"] >= 5]
        .sort_values(by="월세할인율(%)", ascending=False)
        .head(10)
    )
    fig_bar = px.bar(
        top_discount,
        x="월세할인율(%)",
        y="지역키",
        orientation="h",
        color="월세할인율(%)",
        color_continuous_scale="Blues",
        text="월세할인율(%)",
        title="공사 월세 혜택 상위 지역 (5건 이상 공급 동)",
    )
    fig_bar.update_layout(
        yaxis=dict(autorange="reversed"), height=420, xaxis_title="할인율 (%)"
    )
    st.plotly_chart(fig_bar, use_container_width=True)

  with col2:
    st.subheader("📋 동별 실거래 가격 비교 테이블")
    st.dataframe(
        merged_dong[
            [
                "지역키",
                "공사_보증금",
                "민간_보증금",
                "공사_월세",
                "민간_월세",
                "월세할인율(%)",
            ]
        ]
        .sort_values(by="월세할인율(%)", ascending=False)
        .style.format({
            "공사_보증금": "{:,.0f} 만원",
            "민간_보증금": "{:,.0f} 만원",
            "공사_월세": "{:,.1f} 만원",
            "민간_월세": "{:,.1f} 만원",
            "월세할인율(%)": "{:.1f} %",
        }),
        height=420,
        use_container_width=True,
    )


# -------------------------------------------------------------
# [Page 3] 공급유형별 시장 경쟁력 진단
# -------------------------------------------------------------
elif menu == "공급유형별 시장 경쟁력 진단":
  st.title("🎯 공급유형별 시장 가격 경쟁력 진단")
  st.markdown(
      "대구도시개발공사의 공급유형별 가격 경쟁력과 공급 포트폴리오를"
      " 진단합니다."
  )

  supply_summary = (
      df[df["출처"] == "대구도시개발공사"]
      .groupby("공급유형")
      .agg(
          세대수=("단지건물명", "count"),
          평균면적=("전용면적", "mean"),
          평균보증금=("보증금_만원", "mean"),
          평균월세=("월세_만원", "mean"),
      )
      .reset_index()
  )

  molit_avg_dep = df[df["출처"] == "국토교통부"]["보증금_만원"].mean()
  molit_avg_rent = df[df["출처"] == "국토교통부"]["월세_만원"].mean()

  supply_summary["민간대비_보증금할인율(%)"] = (
      (1 - (supply_summary["평균보증금"] / molit_avg_dep)) * 100
  ).round(1)
  supply_summary["민간대비_월세할인율(%)"] = (
      (1 - (supply_summary["평균월세"] / molit_avg_rent)) * 100
  ).round(1)

  c1, c2 = st.columns(2)
  with c1:
    fig_pie = px.pie(
        supply_summary,
        names="공급유형",
        values="세대수",
        title="공급유형별 계약 세대수 비중",
        hole=0.4,
    )
    st.plotly_chart(fig_pie, use_container_width=True)

  with c2:
    fig_comp = px.bar(
        supply_summary,
        x="공급유형",
        y=["민간대비_보증금할인율(%)", "민간대비_월세할인율(%)"],
        barmode="group",
        title="공급유형별 민간 시세 대비 할인율 (%)",
        color_discrete_sequence=["#3498db", "#2ecc71"],
    )
    fig_comp.update_layout(yaxis_title="할인율 (%)")
    st.plotly_chart(fig_comp, use_container_width=True)

  st.subheader("📌 공급유형별 세부 경쟁력 지표 요약표")
  st.dataframe(
      supply_summary.style.format({
          "평균면적": "{:.1f} ㎡",
          "평균보증금": "{:,.0f} 만원",
          "평균월세": "{:,.1f} 만원",
          "민간대비_보증금할인율(%)": "{:.1f} %",
          "민간대비_월세할인율(%)": "{:.1f} %",
      }),
      use_container_width=True,
  )


# -------------------------------------------------------------
# [Page 4] 시계열 가격 트렌드
# -------------------------------------------------------------
elif menu == "시계열 가격 트렌드":
  st.title("📈 대구 전월세 시장 변동과 공공주택 기여도")
  st.markdown(
      "대구도시개발공사 임대료 시계열과 민간 부동산 시장의 변동성을 대조하여"
      " **주거비 안정화 기여 효과**를 실증합니다."
  )

  trend_dudc = (
      df[df["출처"] == "대구도시개발공사"]
      .groupby("계약년도")
      .agg(
          공사_평균월세=("월세_만원", "mean"),
          공사_평균보증금=("보증금_만원", "mean"),
          공사_공급건수=("보증금_만원", "count"),
      )
      .reset_index()
  )

  trend_molit = (
      df[df["출처"] == "국토교통부"]
      .groupby("계약년도")
      .agg(
          민간_평균월세=("월세_만원", "mean"),
          민간_평균보증금=("보증금_만원", "mean"),
          민간_거래건수=("보증금_만원", "count"),
      )
      .reset_index()
  )

  trend_all = pd.merge(
      trend_dudc, trend_molit, on="계약년도", how="left"
  ).sort_values("계약년도")

  col1, col2 = st.columns(2)
  with col1:
    fig_rent_trend = go.Figure()
    fig_rent_trend.add_trace(
        go.Scatter(
            x=trend_all["계약년도"],
            y=trend_all["공사_평균월세"],
            mode="lines+markers",
            name="공사 평균 월세",
            line=dict(color="#2ecc71", width=3),
        )
    )
    fig_rent_trend.add_trace(
        go.Scatter(
            x=trend_all["계약년도"],
            y=trend_all["민간_평균월세"],
            mode="lines+markers",
            name="민간 실거래 평균 월세",
            line=dict(color="#e74c3c", width=3, dash="dot"),
        )
    )
    fig_rent_trend.update_layout(
        title="평균 월임대료 추이 비교 (만원)",
        xaxis_title="계약년도",
        yaxis_title="월세 (만원)",
        hovermode="x unified",
    )
    st.plotly_chart(fig_rent_trend, use_container_width=True)

  with col2:
    fig_dep_trend = go.Figure()
    fig_dep_trend.add_trace(
        go.Scatter(
            x=trend_all["계약년도"],
            y=trend_all["공사_평균보증금"],
            mode="lines+markers",
            name="공사 평균 보증금",
            line=dict(color="#27ae60", width=3),
        )
    )
    fig_dep_trend.add_trace(
        go.Scatter(
            x=trend_all["계약년도"],
            y=trend_all["민간_평균보증금"],
            mode="lines+markers",
            name="민간 실거래 평균 보증금",
            line=dict(color="#3498db", width=3, dash="dot"),
        )
    )
    fig_dep_trend.update_layout(
        title="평균 보증금 추이 비교 (만원)",
        xaxis_title="계약년도",
        yaxis_title="보증금 (만원)",
        hovermode="x unified",
    )
    st.plotly_chart(fig_dep_trend, use_container_width=True)

  st.success(
      "💡 **분석 시사점**: 민간 전월세 시장의 급등기에도 대구도시개발공사의"
      " 임대료는 안정적인 기조를 유지하여 시민의 실질 주거비 부담을 낮추는"
      " 안전판 역할을 수행했습니다."
  )