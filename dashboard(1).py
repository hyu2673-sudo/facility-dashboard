from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="시설물 안전점검 대시보드", layout="wide")
st.title("🏗️ 시설물 안전점검 대시보드")

# ---------------------------------------------------------
# 1. 데이터 불러오기 (CSV 3개를 dashboard.py와 같은 폴더에 두세요)
# ---------------------------------------------------------
DATA_DIR = Path(__file__).parent  # CSV는 이 파일과 같은 폴더에 둠
F_MAP = "지역별_지도용.csv"
F_GRADE = "등급별_피벗해제_업로드용.csv"
F_KIND = "종류별_노후시설물_기록수.csv"


def read_csv(name):
    for enc in ("utf-8-sig", "cp949"):
        try:
            return pd.read_csv(DATA_DIR / name, encoding=enc)
        except UnicodeDecodeError:
            continue
    raise ValueError(f"{name} 인코딩을 읽을 수 없어요")


@st.cache_data
def load():
    return read_csv(F_MAP), read_csv(F_GRADE), read_csv(F_KIND)


try:
    df_map, df_grade, df_kind = load()
except FileNotFoundError as e:
    st.error(f"CSV 파일을 못 찾았어요: {e.filename}\n\n"
             f"아래 3개 파일을 dashboard.py와 같은 폴더에 넣어주세요.\n"
             f"- {F_MAP}\n- {F_GRADE}\n- {F_KIND}")
    st.stop()

GRADES = ["A", "B", "C", "D", "E", "불명"]
GRADE_COLORS = {"A": "#2E86AB", "B": "#7BC67B", "C": "#F4D35E",
                "D": "#F28C28", "E": "#D64045", "불명": "#B0B0B0"}

# 시도 중심 좌표 (지도 버블용). 시도명에 키가 포함되면 매칭
CENTER = {
    "서울": (37.57, 126.98), "부산": (35.18, 129.08), "대구": (35.87, 128.60),
    "인천": (37.46, 126.71), "광주": (35.16, 126.85), "대전": (36.35, 127.38),
    "울산": (35.54, 129.31), "세종": (36.48, 127.29), "경기": (37.44, 127.55),
    "강원": (37.82, 128.16), "충청북": (36.80, 127.70), "충북": (36.80, 127.70),
    "충청남": (36.52, 126.80), "충남": (36.52, 126.80), "전라북": (35.72, 127.15),
    "전북": (35.72, 127.15), "전라남": (34.82, 126.99), "전남": (34.82, 126.99),
    "경상북": (36.43, 128.89), "경북": (36.43, 128.89), "경상남": (35.44, 128.24),
    "경남": (35.44, 128.24), "제주": (33.49, 126.53),
}


def find_center(name):
    for key, (lat, lon) in CENTER.items():
        if key in str(name):
            return lat, lon
    return None, None


df_map[["lat", "lon"]] = df_map["시도명"].apply(lambda n: pd.Series(find_center(n)))
df_map["노후비율"] = (df_map["노후시설물_기록수"] / df_map["전체_기록수"] * 100).round(1)

# ---------------------------------------------------------
# 2. 상단 KPI
# ---------------------------------------------------------
total = int(df_map["전체_기록수"].sum())
old = int(df_map["노후시설물_기록수"].sum())
de = int(df_map["DE_기록수"].sum())

c1, c2, c3, c4 = st.columns(4)
c1.metric("전체 기록수", f"{total:,}")
c2.metric("30년 이상 노후", f"{old:,}")
c3.metric("노후 비율", f"{old / total * 100:.1f}%")
c4.metric("D·E등급", f"{de:,}", f"{de / total * 100:.2f}%", delta_color="off")

tab1, tab2, tab3 = st.tabs(["📍 지역별 현황", "⏳ 노후 시설물", "🛡️ 안전등급"])

# ── 탭 1: 지역별 현황 (지도 + 시도별 막대)
with tab1:
    metrics = {
        "전체 기록수": "전체_기록수",
        "30년 이상 노후 기록수": "노후시설물_기록수",
        "노후 비율(%)": "노후비율",
        "D·E등급 기록수": "DE_기록수",
        "D·E등급 비율(%)": "DE비율",
    }
    label = st.selectbox("지표 선택", list(metrics.keys()))
    col = metrics[label]
    d = df_map.dropna(subset=["lat"])

    left, right = st.columns([1, 1])

    map_args = dict(lat="lat", lon="lon", size=col, color=col, hover_name="시도명",
                    hover_data={"lat": False, "lon": False, col: True},
                    color_continuous_scale="OrRd", size_max=45, zoom=5.6,
                    center={"lat": 36.2, "lon": 127.8}, height=520, title=f"시도별 {label}")
    try:
        fig = px.scatter_map(d, map_style="carto-positron", **map_args)
    except AttributeError:  # plotly 구버전
        fig = px.scatter_mapbox(d, mapbox_style="carto-positron", **map_args)
    left.plotly_chart(fig, use_container_width=True)

    bar = df_map.sort_values(col, ascending=True)
    fig = px.bar(bar, x=col, y="시도명", orientation="h", text=col, color=col,
                 color_continuous_scale="OrRd", height=520, title=f"시도별 {label}")
    right.plotly_chart(fig, use_container_width=True)

# ── 탭 2: 노후 시설물
with tab2:
    left, right = st.columns(2)

    old_sido = df_map.sort_values("노후시설물_기록수", ascending=False)
    fig = px.bar(old_sido, x="시도명", y="노후시설물_기록수", text="노후시설물_기록수",
                 color="노후시설물_기록수", color_continuous_scale="Reds",
                 title="시도별 30년 이상 노후 시설물 기록수")
    left.plotly_chart(fig, use_container_width=True)

    fig = px.bar(df_map.sort_values("노후비율", ascending=False), x="시도명", y="노후비율",
                 text="노후비율", title="시도별 노후 비율(%) = 노후 / 전체")
    right.plotly_chart(fig, use_container_width=True)

    st.subheader("시설물 종류별 노후 현황")
    groups = ["전체"] + sorted(df_kind["시설물구분"].unique())
    pick = st.radio("시설물 구분", groups, horizontal=True)
    k = df_kind if pick == "전체" else df_kind[df_kind["시설물구분"] == pick]

    a, b = st.columns(2)
    fig = px.bar(k.sort_values("노후시설물_기록수"), x="노후시설물_기록수", y="시설물종류",
                 orientation="h", text="노후시설물_기록수", color="시설물구분",
                 title="시설물 종류별 노후 기록수")
    a.plotly_chart(fig, use_container_width=True)

    fig = px.treemap(k, path=["시설물구분", "시설물종류"], values="노후시설물_기록수",
                     title="시설물 구분 > 종류 구성")
    b.plotly_chart(fig, use_container_width=True)

# ── 탭 3: 안전등급
with tab3:
    show_unknown = st.checkbox("'불명' 등급 포함", value=False)
    g = df_grade if show_unknown else df_grade[df_grade["안전등급"] != "불명"]
    order = [x for x in GRADES if x in g["안전등급"].unique()]

    left, right = st.columns(2)

    grade_total = g.groupby("안전등급", as_index=False)["기록수"].sum()
    fig = px.bar(grade_total, x="안전등급", y="기록수", text="기록수", color="안전등급",
                 category_orders={"안전등급": order}, color_discrete_map=GRADE_COLORS,
                 title="안전등급별 기록수 (전국)")
    left.plotly_chart(fig, use_container_width=True)

    region = st.selectbox("지역 선택", sorted(g["시도명"].unique()))
    one = g[g["시도명"] == region]
    fig = px.pie(one, names="안전등급", values="기록수", hole=0.45, color="안전등급",
                 category_orders={"안전등급": order}, color_discrete_map=GRADE_COLORS,
                 title=f"{region} 안전등급 구성")
    right.plotly_chart(fig, use_container_width=True)

    g_ratio = g.copy()
    g_ratio["비율"] = (g_ratio["기록수"] / g_ratio.groupby("시도명")["기록수"].transform("sum") * 100).round(2)
    fig = px.bar(g_ratio, x="시도명", y="비율", color="안전등급",
                 category_orders={"안전등급": order}, color_discrete_map=GRADE_COLORS,
                 title="지역별 안전등급 비율(%)")
    fig.update_yaxes(title="비율(%)", range=[0, 100])
    st.plotly_chart(fig, use_container_width=True)

with st.expander("원본 데이터 보기"):
    st.write("지역별_지도용"); st.dataframe(df_map)
    st.write("등급별_피벗해제"); st.dataframe(df_grade)
    st.write("종류별_노후시설물"); st.dataframe(df_kind)
