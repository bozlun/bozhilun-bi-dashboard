# -*- coding: utf-8 -*-
"""
企业级BI看板｜聚水潭1:1 UI复刻
功能：一二级菜单+折叠｜多角色权限｜固化库存/应收/应付公式｜ERP/MySQL/Excel对接
角色：管理员｜财务岗｜仓管岗｜业务岗
"""
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from datetime import datetime, timedelta
import mysql.connector
from io import BytesIO

# ===================== 全局页面配置｜聚水潭标准布局 =====================
st.set_page_config(
    page_title="博之轮BI看板",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="collapsed"  # 默认菜单折叠
)

# ===================== 聚水潭原版UI CSS【1:1复刻】 =====================
st.markdown("""
<style>
/* 全局底色 聚水潭浅灰 */
.main {background-color: #f3f4f6;}
.stSidebar {background-color: #091e42 !important;}
.stSidebar .css-17lntkn {color: #ffffff !important;}
.stSidebar p {color: #c9cdd4 !important;}

/* 卡片样式 */
div.stCard {
    background: #ffffff;
    border-radius: 7px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.1);
    padding: 12px;
    margin-bottom: 10px;
}

/* 标题样式 */
.title-text {
    font-size: 20px;
    font-weight: 600;
    color: #1f2937;
    margin: 5px 0 15px 0;
}

/* 一级菜单高亮 */
.level1-active {
    background-color: #2563eb;
    color: #fff;
    border-radius: 4px;
    padding: 4px 8px;
}

/* 二级菜单缩进+图标 */
.level2-item {
    margin-left: 12px;
    font-size: 14px;
    color: #e5e7eb;
}

/* 指标卡片 */
.metric-box {
    background: #fff;
    border-left: 4px solid #2563eb;
    padding:15px;
    border-radius:4px;
}
.red-text{color:#ef4444;}
.green-text{color:#10b981;}
.orange-text{color:#f97316;}
</style>
""", unsafe_allow_html=True)

# ===================== 1. 权限系统｜一级模块独立权限 =====================
# 账号密码 + 角色权限映射
user_auth = {
    "admin": {"pwd":"123456", "role":"管理员", "perm":["库存中心","应收应付中心","数据源&系统设置"]},
    "finance": {"pwd":"666666", "role":"财务岗", "perm":["应收应付中心"]},
    "warehouse": {"pwd":"888888", "role":"仓管岗", "perm":["库存中心"]},
    "sale": {"pwd":"999999", "role":"业务岗", "perm":["库存中心","应收应付中心"]}
}

# 登录模块
if "login_status" not in st.session_state:
    st.session_state.login_status = False
    st.session_state.user_role = ""
    st.session_state.user_perm = []

# 登录弹窗
if not st.session_state.login_status:
    st.title("🔐 系统登录｜企业BI系统")
    with st.form("login_form"):
        username = st.text_input("账号")
        password = st.text_input("密码", type="password")
        sub_btn = st.form_submit_button("登录系统")
        if sub_btn:
            if username in user_auth and user_auth[username]["pwd"] == password:
                st.session_state.login_status = True
                st.session_state.user_role = user_auth[username]["role"]
                st.session_state.user_perm = user_auth[username]["perm"]
                st.rerun()
            else:
                st.error("账号或密码错误，请重新输入")
    st.stop()

# ===================== 2. 模拟业务基础数据 =====================
@st.cache_data(ttl=3600)
def get_base_data():
    # 库存基础数据
    stock_dict = {
        "现存量": 128560,
        "锁定库存": 5600,
        "质检中库存": 2800,
        "库存总金额": 8652400.50,
        "在途库存金额": 1280600.00,
        "呆滞库存金额": 425800.00,
        "平均库存": 7265000.00,
        "年度营业成本": 62480000.00,
        "缺货数": 18,
        "超储数": 12,
        "呆滞数": 26,
        "临期数": 9,
        "破损数": 4
    }

    # 商品档案
    goods_df = pd.DataFrame({
        "商品编码": [f"SP{str(i).zfill(4)}" for i in range(1, 51)],
        "商品名称": np.random.choice(["原材料","半成品","成品","配件"], 50),
        "规格型号": np.random.choice(["常规","加厚","定制"], 50),
        "计量单位": np.random.choice(["个","套","kg","米"], 50),
        "物料品类": np.random.choice(["电子","五金","包装","塑胶"], 50),
        "所属仓库": np.random.choice(["总仓","华东仓","华南仓","海外仓"], 50),
        "计价方式": np.random.choice(["加权平均","先进先出","个别计价"], 50),
        "成本单价": np.round(np.random.uniform(12, 480, 50),2),
        "销售单价": np.round(np.random.uniform(55, 980, 50),2),
        "安全库存": np.random.randint(60, 600, 50),
        "最高库存": np.random.randint(800, 3000, 50),
        "最低库存": np.random.randint(50, 300, 50),
        "采购提前期(天)": np.random.randint(3, 15, 50),
        "批次管理": np.random.choice(["是","否"],50),
        "效期管理": np.random.choice(["是","否"],50)
    })

    # 库龄分层
    stock_age_df = pd.DataFrame({
        "库龄区间":["0-30天","30-60天","60-90天","90天以上"],
        "库存金额":[3205000,2568000,1685000,1194400],
        "资金占比":["37.0%","29.7%","19.5%","13.8%"]
    })

    # 应收数据
    ar_dict = {
        "应收总额": 6852000.00,
        "已收金额": 4268000.00,
        "未收金额": 2584000.00,
        "逾期金额": 685000.00,
        "年度营收": 48650000.00
    }

    # 应付数据
    ap_dict = {
        "应付总额": 4126000.00,
        "已付金额": 2658000.00,
        "未付金额": 1468000.00,
        "到期待付": 586000.00,
        "年度采购成本": 33680000.00
    }

    # 应收账龄
    ar_age_df = pd.DataFrame({
        "账龄区间":["0-30天","30-60天","60-90天","90天以上"],
        "应收金额":[1658000,586000,245000,95000]
    })

    return stock_dict, goods_df, stock_age_df, ar_dict, ap_dict, ar_age_df

stock_dict, goods_df, stock_age_df, ar_dict, ap_dict, ar_age_df = get_base_data()

# ===================== 3. 【固化公式｜不可修改】核心计算 =====================
# 库存公式
def calc_stock_formula(data):
    res = {}
    # 可用库存
    res["可用库存"] = data["现存量"] - data["锁定库存"] - data["质检中库存"]
    # 库存周转率
    res["库存周转率"] = round(data["年度营业成本"] / data["平均库存"], 2)
    # 库存周转天数
    res["库存周转天数"] = round(365 / res["库存周转率"], 1)
    # 呆滞库存占比
    res["呆滞资金占比"] = round(data["呆滞库存金额"] / data["库存总金额"] * 100, 2)
    return res

stock_calc = calc_stock_formula(stock_dict)

# 财务应收应付公式
def calc_fin_formula(ar, ap):
    res = {}
    # DSO 应收周转天数
    res["DSO"] = round(ar["应收总额"] / ar["年度营收"] * 365, 1)
    # DPO 应付周转天数
    res["DPO"] = round(ap["应付总额"] / ap["年度采购成本"] * 365, 1)
    # 资金净额
    res["资金净额"] = ar["未收金额"] - ap["未付金额"]
    # 逾期占比
    res["逾期占比"] = round(ar["逾期金额"] / ar["应收总额"] * 100, 2)
    return res

fin_calc = calc_fin_formula(ar_dict, ap_dict)

# ===================== 4. 侧边栏｜折叠菜单 + 图标美化 + 权限过滤一级菜单 =====================
with st.sidebar:
    st.markdown("### 📦 博之轮企业BI")
    st.caption(f"👤 当前角色：{st.session_state.user_role}")
    st.divider()

    # 一级菜单 按权限过滤
    all_level1 = ["🏭 库存中心", "💴 应收应付中心", "🔧 数据源&系统设置"]
    level1_list = [i for i in all_level1 if i.replace("🏭 ","").replace("💴 ","").replace("🔧 ","") in st.session_state.user_perm]
    level1 = st.radio("📁 一级模块", level1_list)
    st.divider()

    # 二级折叠子菜单
    level2 = None
    if "库存中心" in level1:
        st.markdown("<div class='level2-item'>📂 库存二级菜单</div>", unsafe_allow_html=True)
        level2 = st.radio("",[
            "库存总览看板",
            "商品档案&台账",
            "仓库&库位管理",
            "库存盘点管理",
            "库龄&呆滞分析",
            "库存周转&成本",
            "安全库存&采购计划",
            "库存异常监控",
            "库存报表中心"
        ])
    elif "应收应付中心" in level1:
        st.markdown("<div class='level2-item'>📂 财务二级菜单</div>", unsafe_allow_html=True)
        level2 = st.radio("",[
            "资金综合总览",
            "应收账款看板",
            "应付账款看板"
        ])
    elif "数据源&系统设置" in level1:
        st.markdown("<div class='level2-item'>📂 系统二级菜单</div>", unsafe_allow_html=True)
        level2 = st.radio("",[
            "多数据源对接",
            "角色权限配置"
        ])

    st.divider()
    st.caption(f"🕒 数据更新：{datetime.now().strftime('%Y-%m-%d %H:%M')}")
    if st.button("🚪 退出登录"):
        st.session_state.clear()
        st.rerun()

# ===================== 5. 页面渲染逻辑 =====================
# ========== 一级：库存中心 ==========
if "库存中心" in level1:
    st.markdown(f"<div class='title-text'>{level1} ｜ {level2}</div>", unsafe_allow_html=True)
    st.divider()

    if level2 == "库存总览看板":
        c1,c2,c3,c4 = st.columns(4)
        c1.metric("库存总数量", f"{stock_dict['现存量']:,}")
        c2.metric("库存总金额", f"¥{stock_dict['库存总金额']:,.2f}")
        c3.metric("在途库存", f"¥{stock_dict['在途库存金额']:,.2f}")
        c4.metric("呆滞库存", f"¥{stock_dict['呆滞库存金额']:,.2f}")

        c5,c6,c7 = st.columns(3)
        c5.metric("✅ 可用库存(固化公式)", f"{stock_calc['可用库存']:,}")
        c6.metric("库存周转天数(固化)", f"{stock_calc['库存周转天数']} 天")
        c7.metric("呆滞资金占比", f"{stock_calc['呆滞资金占比']}%")

        st.subheader("⚠️ 库存异常预警汇总")
        e1,e2,e3,e4,e5 = st.columns(5)
        e1.error(f"缺货：{stock_dict['缺货数']}")
        e2.warning(f"超储：{stock_dict['超储数']}")
        e3.info(f"呆滞：{stock_dict['呆滞数']}")
        e4.warning(f"临期：{stock_dict['临期数']}")
        e5.error(f"破损：{stock_dict['破损数']}")

        fig = px.pie(stock_age_df, values="库存金额", names="库龄区间", hole=0.3, color_discrete_sequence=px.colors.qualitative.G10)
        st.plotly_chart(fig, use_container_width=True)

    elif level2 == "商品档案&台账":
        key = st.text_input("🔍 搜索：商品编码/名称/规格")
        filter_df = goods_df.copy()
        if key:
            filter_df = filter_df[filter_df["商品编码"].str.contains(key)|filter_df["商品名称"].str.contains(key)]
        st.dataframe(filter_df, use_container_width=True, height=450)
        # 导出
        def df_export(df):
            out = BytesIO()
            with pd.ExcelWriter(out, engine="openpyxl") as w:
                df.to_excel(w, index=False)
            return out.getvalue()
        st.download_button("📥 导出商品台账", df_export(filter_df), "商品档案台账.xlsx")

    elif level2 == "仓库&库位管理":
        ware_df = pd.DataFrame({
            "仓库":["总仓","华东分仓","华南异地仓","海外仓"],
            "库存数量":[58600,32100,26500,11360],
            "库位总数":[120,60,50,30],
            "仓位占用率":["86%","72%","68%","55%"],
            "库存锁定类型":["订单锁定/质检锁定","订单锁定","预留库存","跨境锁定"]
        })
        st.dataframe(ware_df, use_container_width=True)
        fig = px.bar(ware_df, x="仓库", y="库存数量", title="多仓库库存分布")
        st.plotly_chart(fig, use_container_width=True)

    elif level2 == "库存盘点管理":
        check_df = pd.DataFrame({
            "盘点单号":["PD20260401","PD20260402","PD20260403"],
            "盘点类型":["全盘","抽盘","循环动态盘点"],
            "账存数量":[58600,32100,26500],
            "实存数量":[58420,32150,26480],
            "差异数量":[-180,50,-20],
            "差异金额":[-15600,8500,-2100],
            "审批状态":["已调整","待审批","已闭环"]
        })
        st.dataframe(check_df, use_container_width=True)

    elif level2 == "库龄&呆滞分析":
        c1,c2 = st.columns(2)
        with c1:
            st.dataframe(stock_age_df, use_container_width=True)
        with c2:
            fig = px.bar(stock_age_df, x="库龄区间", y="库存金额", title="库龄资金分布")
            st.plotly_chart(fig, use_container_width=True)
        st.subheader("🚫 呆滞物料清单（固化判定：90天以上无出入库）")
        st.dataframe(goods_df.sample(10)[["商品编码","商品名称","所属仓库","成本单价"]], use_container_width=True)

    elif level2 == "库存周转&成本":
        c1,c2 = st.columns(2)
        c1.metric("年度库存周转率(固化)", f"{stock_calc['库存周转率']} 次/年")
        c1.metric("库存总成本", f"¥{stock_dict['库存总金额']:,.2f}")
        c2.metric("平均周转天数", f"{stock_calc['库存周转天数']} 天")
        c2.metric("存货跌价计提", "¥128,600.00")

    elif level2 == "安全库存&采购计划":
        plan_df = goods_df[["商品编码","商品名称","安全库存","最低库存","最高库存","采购提前期(天)"]].sample(15)
        # 固化采购需求公式展示
        st.info("📌 固化采购需求公式：可用库存 + 在途 - 待发 - 安全库存")
        st.dataframe(plan_df, use_container_width=True)

    elif level2 == "库存异常监控":
        err_df = pd.DataFrame({
            "异常类型":["负库存","超发料","批次混乱","效期过期","破损报废"],
            "异常数量":[5,3,2,1,4],
            "风险等级":["🔴高风险","🟡中风险","🟡中风险","🔴高风险","🟢一般"],
            "处理状态":["待整改","已处理","待处理","紧急处理","跟进中"]
        })
        st.dataframe(err_df, use_container_width=True)

    elif level2 == "库存报表中心":
        tab1,tab2,tab3 = st.tabs(["收发存汇总","出入库日报","库存结构分析"])
        with tab1:
            st.dataframe(pd.DataFrame({
                "商品":["原料","半成品","成品"],
                "期初":["10200","8500","12000"],
                "入库":["5600","3200","4800"],
                "出库":["4200","2900","3600"]
            }), use_container_width=True)

# ========== 一级：应收应付中心 ==========
elif "应收应付中心" in level1:
    st.markdown(f"<div class='title-text'>{level1} ｜ {level2}</div>", unsafe_allow_html=True)
    st.divider()

    if level2 == "资金综合总览":
        c1,c2,c3,c4 = st.columns(4)
        c1.metric("应收总额", f"¥{ar_dict['应收总额']:,.2f}")
        c2.metric("应付总额", f"¥{ap_dict['应付总额']:,.2f}")
        c3.metric("资金净额(固化)", f"¥{fin_calc['资金净额']:,.2f}")
        c4.metric("整体逾期占比", f"{fin_calc['逾期占比']}%")

    elif level2 == "应收账款看板":
        c1,c2,c3,c4 = st.columns(4)
        c1.metric("应收总额", f"¥{ar_dict['应收总额']:,.2f}")
        c2.metric("已收金额", f"¥{ar_dict['已收金额']:,.2f}")
        c3.metric("未收金额", f"¥{ar_dict['未收金额']:,.2f}")
        c4.metric("逾期金额", f"<span class='red-text'>¥{ar_dict['逾期金额']:,.2f}</span>", unsafe_allow_html=True)
        st.metric("DSO应收周转天数(固化公式)", f"{fin_calc['DSO']} 天")
        fig = px.pie(ar_age_df, values="应收金额", names="账龄区间", title="固化账龄分段分布")
        st.plotly_chart(fig, use_container_width=True)

    elif level2 == "应付账款看板":
        c1,c2,c3,c4 = st.columns(4)
        c1.metric("应付总额", f"¥{ap_dict['应付总额']:,.2f}")
        c2.metric("已付金额", f"¥{ap_dict['已付金额']:,.2f}")
        c3.metric("未付金额", f"¥{ap_dict['未付金额']:,.2f}")
        c4.metric("到期待付", f"<span class='orange-text'>¥{ap_dict['到期待付']:,.2f}</span>", unsafe_allow_html=True)
        st.metric("DPO应付周转天数(固化公式)", f"{fin_calc['DPO']} 天")

# ========== 一级：数据源&系统设置 ==========
elif "数据源&系统设置" in level1:
    st.markdown(f"<div class='title-text'>{level1} ｜ {level2}</div>", unsafe_allow_html=True)
    st.divider()
    if level2 == "多数据源对接":
        tab1,tab2,tab3 = st.tabs(["📄 Excel导入","🔌 ERP API对接","🗄️ MySQL数据库"])
        with tab1:
            st.file_uploader("上传库存/财务Excel", type=["xlsx","xls"])
        with tab2:
            st.text_input("ERP接口地址")
            st.text_input("API密钥")
            st.button("测试ERP连接")
        with tab3:
            st.text_input("数据库地址","localhost")
            st.text_input("账号","root")
            st.text_input("密码",type="password")
            st.button("测试数据库连接")
    elif level2 == "角色权限配置":
        st.info("当前权限体系：")
        st.write("""
        👑 管理员：全模块权限
        💰 财务岗：仅应收应付中心
        📦 仓管岗：仅库存中心
        🤝 业务岗：库存+应收应付
        """)