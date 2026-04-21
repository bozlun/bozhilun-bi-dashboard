import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime

# ----------------------
# 页面配置
# ----------------------
st.set_page_config(
    page_title="企业BI数据分析平台",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ----------------------
# 权限系统（账号密码）
# ----------------------
users = {
    "admin": {"pwd": "123456", "role": "管理员"},
    "caiwu": {"pwd": "123456", "role": "财务"},
    "xiaoshou": {"pwd": "123456", "role": "销售"},
    "cangku": {"pwd": "123456", "role": "仓库"}
}

# ----------------------
# 登录逻辑
# ----------------------
if "login" not in st.session_state:
    st.session_state.login = False
if "role" not in st.session_state:
    st.session_state.role = ""

def login():
    st.title("🔒 企业BI数据分析平台 - 登录")
    username = st.text_input("账号")
    password = st.text_input("密码", type="password")
    if st.button("登录"):
        if username in users and users[username]["pwd"] == password:
            st.session_state.login = True
            st.session_state.role = users[username]["role"]
            st.success("登录成功！")
            st.rerun()
        else:
            st.error("账号或密码错误")

# ----------------------
# 主系统
# ----------------------
def main():
    role = st.session_state.role
    st.sidebar.title(f"👤 当前角色：{role}")

    # ----------------------
    # 根据角色显示菜单
    # ----------------------
    menu = []
    if role == "管理员":
        menu = ["首页看板", "销售数据", "库存管理", "产品生命周期", "应收应付", "资金情况", "数据导出"]
    elif role == "财务":
        menu = ["首页看板", "应收应付", "资金情况", "数据导出"]
    elif role == "销售":
        menu = ["首页看板", "销售数据"]
    elif role == "仓库":
        menu = ["首页看板", "库存管理"]

    choose = st.sidebar.selectbox("菜单", menu)
    st.title(f"📊 {choose}")

    # ----------------------
    # 1. 首页看板
    # ----------------------
    if choose == "首页看板":
        st.subheader("📈 企业核心指标总览")
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("本月销售额", "128.6 万", "+12.3%")
        col2.metric("库存金额", "432.1 万", "-5.2%")
        col3.metric("应收账款", "267.3 万", "逾期 12.5 万")
        col4.metric("可用资金", "185.4 万", "+8.7%")

    # ----------------------
    # 2. 销售数据
    # ----------------------
    elif choose == "销售数据":
        st.subheader("🧾 销售数据分析")
        df = pd.DataFrame({
            "日期": pd.date_range("2025-01-01", periods=30),
            "销售额": [i*1000 for i in range(30)],
            "客户": [f"客户{i%5}" for i in range(30)]
        })
        st.dataframe(df, use_container_width=True)
        fig = px.line(df, x="日期", y="销售额", title="销售额趋势")
        st.plotly_chart(fig)

    # ----------------------
    # 3. 库存管理
    # ----------------------
    elif choose == "库存管理":
        st.subheader("📦 库存分析 & 预警")
        df_kc = pd.DataFrame({
            "产品名": [f"产品{i}" for i in range(20)],
            "库存数": [10, 5, 99, 3, 22, 88, 4, 77, 2, 90]*2,
            "预警线": [10]*20
        })
        st.dataframe(df_kc, use_container_width=True)
        st.warning("⚠️ 库存预警：以下产品低于预警线")
        warning = df_kc[df_kc["库存数"] < df_kc["预警线"]]
        st.dataframe(warning)

    # ----------------------
    # 4. 产品生命周期
    # ----------------------
    elif choose == "产品生命周期":
        st.subheader("🔁 产品全生命周期追踪")
        st.info("研发 → 采购 → 入库 → 销售 → 售后 → 退市")
        lifecycle = ["研发中", "已采购", "已入库", "销售中", "已退市"]
        df_pro = pd.DataFrame({
            "产品": ["A","B","C","D","E"],
            "阶段": lifecycle
        })
        st.dataframe(df_pro)

    # ----------------------
    # 5. 应收应付
    # ----------------------
    elif choose == "应收应付":
        st.subheader("💳 应收 & 应付 & 账龄分析")
        col1, col2 = st.columns(2)
        col1.metric("应收账款", "267.3 万")
        col2.metric("应付账款", "132.5 万")
        df_ying = pd.DataFrame({
            "客户": ["客户1","客户2","客户3"],
            "应收金额": [120000, 85000, 62000],
            "账期": ["正常", "逾期30天", "逾期15天"]
        })
        st.dataframe(df_ying)

    # ----------------------
    # 6. 资金情况
    # ----------------------
    elif choose == "资金情况":
        st.subheader("💰 资金流水 & 现金流")
        st.metric("当前可用资金", "185.4 万")
        st.subheader("月度收支趋势")
        date = pd.date_range("2025-01-01", periods=6, freq='M')
        money = [150, 165, 173, 169, 180, 185]
        fig = px.line(x=date, y=money, labels={"x":"时间","y":"资金(万)"})
        st.plotly_chart(fig)

    # ----------------------
    # 7. 数据导出
    # ----------------------
    elif choose == "数据导出":
        st.subheader("📤 数据导出Excel")
        df = pd.DataFrame({"测试":[1,2,3]})
        st.dataframe(df)
        excel = df.to_excel("数据导出.xlsx", index=False)
        with open("数据导出.xlsx", "rb") as f:
            st.download_button("下载Excel", f, "数据报表.xlsx")

# ----------------------
# 运行
# ----------------------
if not st.session_state.login:
    login()
else:
    main()