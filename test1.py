# -*- coding: utf-8 -*-
import streamlit as st
from itertools import combinations
from functools import lru_cache
from collections import Counter

# 🚨 強制隱藏側邊欄，讓畫面 100% 滿版
st.set_page_config(
    page_title="murfeeli優惠計算器",
    page_icon="🛍️",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# -----------------------------
# 🎨 注入法式奶油色系 CSS 外觀
# -----------------------------
st.markdown("""
<style>
    /* 全局背景與主體字體 */
    .stApp {
        background-color: #FDFBF7 !important;
        color: #4A3E3D !important;
    }

    /* 標題與副標題色調 */
    h1 {
        color: #8C7662 !important;
        font-weight: 700 !important;
    }
    h2, h3, h4, h5, h6 {
        color: #A08875 !important;
    }

    /* 頂部 Tabs 標籤頁樣式 */
    button[data-baseweb="tab"] {
        color: #A08875 !important;
        font-weight: 600 !important;
    }
    button[data-baseweb="tab"][aria-selected="true"] {
        color: #6E5A4B !important;
        border-bottom-color: #C6B49F !important;
    }

    /* 數值輸入框樣式 */
    .stNumberInput input {
        background-color: #FFFDF9 !important;
        color: #4A3E3D !important;
        border-color: #E6DDD3 !important;
    }

    /* 按鈕樣式 (快速清空) */
    div.stButton > button {
        background-color: #F4EFE6 !important;
        color: #7A6555 !important;
        border: 1px solid #DCD1C4 !important;
        border-radius: 20px !important;
    }
    div.stButton > button:hover {
        background-color: #E6DDD3 !important;
        color: #5A4A3D !important;
        border-color: #C6B49F !important;
    }

    /* 區塊容器 (Border Container) 奶油化 */
    div[data-testid="stMetric"] {
        background-color: #F7F2E8 !important;
        padding: 15px !important;
        border-radius: 12px !important;
        border: 1px solid #E6DDD3 !important;
    }

    /* 提示框 (Alerts) 柔和化 */
    .stAlert {
        background-color: #F5EFE4 !important;
        color: #6E5A4B !important;
        border-left-color: #C6B49F !important;
    }

    /* 明細小字卡 */
    div[data-testid="stVerticalBlockBorderWrapper"] {
        background-color: #FFFDF9 !important;
        border: 1px solid #EAE3D5 !important;
        border-radius: 12px !important;
    }
</style>
""", unsafe_allow_html=True)

# -----------------------------
# 商品資料庫
# -----------------------------
PRICES = {
    "潔顏露": 480, "前導水": 580, "富勒烯": 1080, "滲透精華": 1080,
    "保濕修復霜": 1080, "體香噴霧": 680, "隔離": 780,
    "法棍包": 2680, "小方包": 2680, "巧克包": 2180, "馬鞍包": 2280, "泡芙包(小)": 1290,
    "泡芙包(小藍)": 1390, "泡芙包(大)": 1490, "泡芙包(大藍)": 1590,
    "泡芙肩背包": 1880, "束口後背包": 1880, "經典後背包": 1280,
    "中夾": 1780, "短夾": 1680, "零錢夾": 1580, "長夾": 2280, "掀蓋零錢夾": 1880
}

COSMETIC_ITEMS = ["潔顏露", "前導水", "富勒烯", "滲透精華", "保濕修復霜", "體香噴霧", "隔離"]
# 保養品 + 中夾/短夾/零錢夾 參與任3件9折
DISCOUNT_ELIGIBLE_BASE = COSMETIC_ITEMS + ["中夾", "短夾", "零錢夾"]
BAG_ITEMS = [p for p in PRICES if p not in COSMETIC_ITEMS]
# 全品項皆可參與「全品項任2件95折」
ALL_ITEMS = list(PRICES.keys())

BIG_SETS = {
    ("隔離", "潔顏露", "前導水", "富勒烯", "保濕修復霜"): 3560,
    ("隔離", "潔顏露", "前導水", "富勒烯"): 2599,
    ("潔顏露", "前導水", "滲透精華", "保濕修復霜"): 2880,
}

COMBOS = {
    ("潔顏露", "潔顏露"): (960, 880),
    ("潔顏露", "潔顏露", "潔顏露", "潔顏露"): (1920, 1680),
    ("前導水", "前導水"): (1160, 1080),
    ("前導水", "前導水", "前導水", "前導水"): (2320, 2080),
    ("隔離", "隔離", "隔離", "隔離"): (3120, 2780),
    ("富勒烯", "富勒烯"): (2160, 1880),
    ("富勒烯", "前導水"): (1660, 1480),
    ("富勒烯", "潔顏露"): (1560, 1380),
    ("前導水", "潔顏露"): (1060, 1000),
    ("富勒烯", "保濕修復霜"): (2160, 1980),
    ("前導水", "保濕修復霜"): (1660, 1480),
}

COMBOS_SORTED = sorted(COMBOS.items(), key=lambda x: (x[1][0] - x[1][1]) / x[1][0], reverse=True)

# 跨品項組合優惠：(A池, B池, 折扣倍率或固定組合價)
# 包含既有特定組合，以及包包 + 保養品跨品項組合（95折）
CROSS_COMBO_RULES = [
    (["小方包"], ["短夾", "零錢夾"], 0.9),
    (["長夾", "掀蓋零錢夾", "中夾", "短夾", "零錢夾"], ["法棍包"], 0.95),
    (["束口後背包"], ["潔顏露"], 0.9),
    (["經典後背包"], ["潔顏露"], 1680),
    (["中夾", "短夾", "零錢夾"], ["潔顏露", "體香噴霧", "隔離"], 0.9),
    (["長夾", "掀蓋零錢夾"], ["潔顏露", "體香噴霧", "隔離"], 0.95),
    (["泡芙包(小)", "泡芙包(小藍)", "泡芙包(大)", "泡芙包(大藍)"], ["潔顏露"], 0.9),
    (["中夾", "短夾", "零錢夾"], ["巧克包", "泡芙包(小)", "泡芙包(小藍)", "泡芙包(大)", "泡芙包(大藍)"], 0.95),
    (BAG_ITEMS, COSMETIC_ITEMS, 0.95),
]

# -----------------------------
# 核心計算邏輯
# -----------------------------
def calc_original(cart):
    return sum(PRICES[p] * qty for p, qty in cart.items())

def to_cart_tuple(cart):
    return tuple(f"{k}:{v}" for k, v in sorted(cart.items()) if v > 0)

def calc_bundle_price(item_a, item_b, rate_or_fixed):
    if rate_or_fixed > 1:
        return int(rate_or_fixed), f"組合價${int(rate_or_fixed)}"
    return int(round((PRICES[item_a] + PRICES[item_b]) * rate_or_fixed)), f"{int(rate_or_fixed * 100)}折"

def has_bag_and_cosmetic(cart):
    has_bag = any(cart.get(p, 0) > 0 for p in BAG_ITEMS)
    has_cosmetic = any(cart.get(p, 0) > 0 for p in COSMETIC_ITEMS)
    return has_bag and has_cosmetic

@lru_cache(maxsize=None)
def apply_combos(cart_tuple, has_both_bag_and_cosmetic=None):
    cart = {}
    for item in cart_tuple:
        k, v = item.split(":")
        qty = int(v)
        if qty > 0:
            cart[k] = qty

    # 整筆門檻：必須同時包含包包與保養品（以最外層原始購物車判定）
    if has_both_bag_and_cosmetic is None:
        has_both_bag_and_cosmetic = has_bag_and_cosmetic(cart)

    best_price = sum(PRICES[p] * q for p, q in cart.items())
    best_plan = [(f"{p} × {q} (原價)", PRICES[p] * q) for p, q in cart.items() if q > 0] if best_price > 0 else []

    # 1. 大套組優惠
    for s, price in BIG_SETS.items():
        set_counts = Counter(s)
        if all(cart.get(k, 0) >= v for k, v in set_counts.items()):
            temp = cart.copy()
            for i in s:
                temp[i] -= 1
            new_price, plan = apply_combos(to_cart_tuple(temp), has_both_bag_and_cosmetic)
            total = price + new_price
            if total < best_price:
                best_price = total
                best_plan = [(f"{'+'.join(s)} 大套組", price)] + plan

    # 2. 固定組合優惠
    for c, (_, disc) in COMBOS_SORTED:
        combo_counts = Counter(c)
        if all(cart.get(k, 0) >= v for k, v in combo_counts.items()):
            temp = cart.copy()
            for i in c:
                temp[i] -= 1
            new_price, plan = apply_combos(to_cart_tuple(temp), has_both_bag_and_cosmetic)
            total = disc + new_price
            if total < best_price:
                best_price = total
                best_plan = [(f"{'+'.join(c)} 組合", disc)] + plan

    # 3. 任三件 9 折（保養品 + 中夾/短夾/零錢夾，以及搭配法棍包或泡芙肩背包）
    base_eligible = [p for p in DISCOUNT_ELIGIBLE_BASE for _ in range(cart.get(p, 0))]
    baguette = base_eligible + (["法棍包"] * cart.get("法棍包", 0))
    puff = base_eligible + (["泡芙肩背包"] * cart.get("泡芙肩背包", 0))

    for items in [base_eligible, baguette, puff]:
        if len(items) >= 3:
            for group in set(combinations(items, 3)):
                if "法棍包" in group and "泡芙肩背包" in group:
                    continue
                temp = cart.copy()
                valid = True
                for g in group:
                    if temp.get(g, 0) <= 0:
                        valid = False
                        break
                    temp[g] -= 1
                if not valid:
                    continue

                price = int(round(sum(PRICES[g] for g in group) * 0.9))
                new_price, plan = apply_combos(to_cart_tuple(temp), has_both_bag_and_cosmetic)
                total = price + new_price
                if total < best_price:
                    best_price = total
                    best_plan = [(f"{'+'.join(group)} 任三件9折", price)] + plan

    # 4. 全品項任兩件 95 折（統一全品項皆可任 2 件 95 折）
    all_eligible = [p for p in ALL_ITEMS for _ in range(cart.get(p, 0))]
    if len(all_eligible) >= 2:
        for group in set(combinations(all_eligible, 2)):
            temp = cart.copy()
            temp[group[0]] -= 1
            temp[group[1]] -= 1

            price = int(round(sum(PRICES[g] for g in group) * 0.95))
            new_price, plan = apply_combos(to_cart_tuple(temp), has_both_bag_and_cosmetic)
            total = price + new_price
            if total < best_price:
                best_price = total
                best_plan = [(f"{group[0]}+{group[1]} 全品項任2件95折", price)] + plan

    # 5. 跨品項組合優惠（若整筆同時有包包與保養品，剩餘單品不限品項可享 95 折）
    for pool_a, pool_b, rate in CROSS_COMBO_RULES:
        must_eligible = [item for item in pool_a for _ in range(cart.get(item, 0))]
        optional_eligible = [item for item in pool_b for _ in range(cart.get(item, 0))]

        if must_eligible and optional_eligible:
            processed_pairs = set()
            for g1 in must_eligible:
                for g2 in optional_eligible:
                    if g1 == g2 and must_eligible.count(g1) <= 1:
                        continue
                    pair = tuple(sorted([g1, g2]))
                    if pair in processed_pairs:
                        continue
                    processed_pairs.add(pair)

                    temp = cart.copy()
                    temp[g1] -= 1
                    temp[g2] -= 1

                    price, label_desc = calc_bundle_price(g1, g2, rate)
                    new_price, plan = apply_combos(to_cart_tuple(temp), has_both_bag_and_cosmetic)
                    total = price + new_price
                    if total < best_price:
                        best_price = total
                        best_plan = [(f"{g1}+{g2} {label_desc}", price)] + plan

                    # 整筆同時有包包與保養品時：剩餘單品（不限品項）可享單件 95 折
                    if has_both_bag_and_cosmetic:
                        for addon_p, addon_q in list(temp.items()):
                            if addon_q > 0:
                                temp_addon = temp.copy()
                                temp_addon[addon_p] -= 1
                                addon_disc_price = int(round(PRICES[addon_p] * 0.95))
                                sub_price, sub_plan = apply_combos(to_cart_tuple(temp_addon), has_both_bag_and_cosmetic)
                                addon_total = price + addon_disc_price + sub_price
                                if addon_total < best_price:
                                    best_price = addon_total
                                    best_plan = [
                                        (f"{g1}+{g2} {label_desc}", price),
                                        (f"{addon_p} 跨品項加購單品95折", addon_disc_price)
                                    ] + sub_plan

    return best_price, best_plan

# -----------------------------
# UI 介面展示
# -----------------------------
def main():
    st.markdown("<h1 style='text-align: center; color: #8C7662;'>🛍️ murfeeli組合優惠計算器</h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; color: #A08875;'>全品項任2件95折・包包＋保養品跨品項加購單品95折即時精算</p>", unsafe_allow_html=True)
    st.write("")

    for p in PRICES:
        st.session_state.setdefault(f"qty_{p}", 0)

    # 主畫面頂部控制區
    col_space, col_btn = st.columns([5, 1])
    with col_btn:
        if st.button("🔄 快速清空購物車", use_container_width=True):
            for p in PRICES:
                st.session_state[f"qty_{p}"] = 0
            st.rerun() if hasattr(st, "rerun") else st.experimental_rerun()

    tab_cosmetic, tab_bag, tab_checkout = st.tabs(["🧴 保養品", "👜 包款 / 皮夾", "🛒 結帳購物車"])

    with tab_cosmetic:
        st.subheader("選擇保養品數量")
        cols = st.columns(3)
        for idx, p in enumerate(COSMETIC_ITEMS):
            with cols[idx % 3]:
                with st.container(border=True):
                    st.markdown(f"**{p}**")
                    st.markdown(f"<span style='color: #8C7662;'>單價: NT${PRICES[p]:,}</span>", unsafe_allow_html=True)
                    st.number_input("數量", min_value=0, step=1, key=f"qty_{p}", label_visibility="collapsed")

    with tab_bag:
        st.subheader("選擇包款或皮夾數量")
        cols = st.columns(3)
        for idx, p in enumerate(BAG_ITEMS):
            with cols[idx % 3]:
                with st.container(border=True):
                    st.markdown(f"**{p}**")
                    st.markdown(f"<span style='color: #8C7662;'>單價: NT${PRICES[p]:,}</span>", unsafe_allow_html=True)
                    st.number_input("數量", min_value=0, step=1, key=f"qty_{p}", label_visibility="collapsed")

    with tab_checkout:
        cart = {p: st.session_state[f"qty_{p}"] for p in PRICES if st.session_state[f"qty_{p}"] > 0}
        total_items = sum(cart.values())

        st.subheader(f"購物清單確認（共 {total_items} 件）")

        if not cart:
            st.warning("🛒 目前購物車空空如也，請先至前面分頁挑選商品。")
        else:
            for item, qty in cart.items():
                st.markdown(f"🤎 **{item}** × {qty} 件 — `NT${PRICES[item]*qty:,}`")

            st.markdown("---")

            original = calc_original(cart)
            best, plan = apply_combos(to_cart_tuple(cart))

            res_col1, res_col2, res_col3 = st.columns(3)
            with res_col1:
                st.metric(label="商品原價合計", value=f"NT$ {original:,}")
            with res_col2:
                st.metric(label="✨ 最優折扣價", value=f"NT$ {best:,}")
            with res_col3:
                st.metric(label="💰 現省金額", value=f"NT$ {original - best:,}", delta=f"已省 ${original - best:,}")

            st.write("")

            with st.container(border=True):
                st.markdown("### 🎯 最佳優惠搭配組合方案")
                display_plan = [f"✅ {name} → `NT${price:,}`" for name, price in plan if price > 0]
                if display_plan:
                    for item in display_plan:
                        st.markdown(item)
                else:
                    st.markdown("• 本單查無適用組合。")

if __name__ == "__main__":
    main()
