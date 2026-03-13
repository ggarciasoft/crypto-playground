from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
if str(SRC) not in __import__("sys").path:
    __import__("sys").path.insert(0, str(SRC))

from crypto_playground.db.session import init_db
from crypto_playground.services.allocations import AllocationInput, normalize_allocations
from crypto_playground.services.quotes import build_quote_preview
from crypto_playground.exchanges.binance import BinanceOrderExecutor, BinanceQuoteProvider
from crypto_playground.services.executions import (
    get_last_execution,
    list_executions,
    list_orders_for_execution,
)
from crypto_playground.services.executor import execute_profile
from crypto_playground.services.profiles import (
    delete_profile,
    get_profile_id,
    list_profile_names,
    load_profile_data,
    save_profile_data,
)


st.set_page_config(page_title="Crypto Playground", layout="wide")
init_db()

st.title("Crypto Playground")


def ensure_state(key: str, default):
    if key not in st.session_state:
        st.session_state[key] = default


def load_profile_into_state(name: str) -> bool:
    data = load_profile_data(name)
    if data is None:
        return False
    st.session_state["profile_name"] = data.name
    st.session_state["exchange"] = data.exchange
    st.session_state["base_currency"] = data.base_currency
    st.session_state["enabled"] = data.enabled
    st.session_state["spend_amount"] = data.spend_amount
    st.session_state["spend_currency"] = data.spend_currency
    st.session_state["frequency"] = data.frequency
    st.session_state["time_of_day"] = data.time_of_day
    st.session_state["day_of_week"] = data.day_of_week or ""
    st.session_state["alloc_rows"] = data.allocations or [
        {"symbol": "BTC", "pct": 60.0},
        {"symbol": "ETH", "pct": 40.0},
    ]
    return True


def normalized_allocations(rows: list[dict]) -> list[dict[str, float]]:
    allocs = normalize_allocations(
        [AllocationInput(symbol=r.get("symbol", "").strip(), pct=float(r.get("pct", 0) or 0)) for r in rows]
    )
    return [{"symbol": a.symbol, "pct": a.pct} for a in allocs if a.symbol]


profile_names = list_profile_names()
ensure_state("alloc_rows", [{"symbol": "BTC", "pct": 60.0}, {"symbol": "ETH", "pct": 40.0}])
ensure_state("profile_name", "default")
ensure_state("exchange", "binance")
ensure_state("base_currency", "USDT")
ensure_state("enabled", True)
ensure_state("spend_amount", 100.0)
ensure_state("spend_currency", "USDT")
ensure_state("frequency", "daily")
ensure_state("time_of_day", "09:00")
ensure_state("day_of_week", "")

with st.sidebar:
    st.header("Profiles")
    selected_profile = st.selectbox("Load profile", ["<new>"] + profile_names, index=0)
    if st.button("Load profile"):
        if selected_profile == "<new>":
            st.info("Select a saved profile to load.")
        else:
            if load_profile_into_state(selected_profile):
                st.success(f"Loaded '{selected_profile}'.")
                st.rerun()
            else:
                st.error("Profile not found.")

    st.divider()
    st.header("Profile")
    profile_name = st.text_input("Profile name", key="profile_name")
    exchange = st.selectbox("Exchange", ["binance"], index=0, key="exchange")
    base_currency = st.text_input("Base currency", key="base_currency")
    enabled = st.checkbox("Enabled", key="enabled")

    st.header("Budget")
    spend_amount = st.number_input(
        "Spend amount", min_value=0.0, step=10.0, key="spend_amount"
    )
    spend_currency = st.text_input("Spend currency", key="spend_currency")

    st.header("Schedule")
    frequency = st.selectbox(
        "Frequency", ["daily", "weekly", "monthly"], index=0, key="frequency"
    )
    time_of_day = st.text_input("Time of day (HH:MM)", key="time_of_day")
    day_of_week = st.text_input("Day of week", key="day_of_week")

    if st.button("Save profile"):
        if not profile_name.strip():
            st.error("Profile name is required.")
        else:
            normalized = normalized_allocations(st.session_state.get("alloc_rows", []))
            save_profile_data(
                name=profile_name.strip(),
                exchange=exchange,
                base_currency=base_currency.strip().upper(),
                enabled=enabled,
                spend_amount=float(spend_amount),
                spend_currency=spend_currency.strip().upper(),
                frequency=frequency,
                time_of_day=time_of_day.strip(),
                day_of_week=day_of_week.strip(),
                allocations=normalized,
            )
            st.success("Profile saved.")
            st.rerun()

    if selected_profile != "<new>":
        confirm_delete = st.checkbox("Confirm delete")
        if st.button("Delete profile"):
            if not confirm_delete:
                st.warning("Confirm delete first.")
            elif delete_profile(selected_profile):
                st.success(f"Deleted '{selected_profile}'.")
                st.rerun()
            else:
                st.error("Delete failed.")

st.subheader("Allocations")

rows = st.data_editor(
    st.session_state["alloc_rows"],
    num_rows="dynamic",
    use_container_width=True,
)
st.session_state["alloc_rows"] = rows

allocs = normalize_allocations(
    [AllocationInput(symbol=r.get("symbol", "").strip(), pct=float(r.get("pct", 0) or 0)) for r in rows]
)
alloc_map = {a.symbol: a.pct for a in allocs if a.symbol}

st.write("Auto-normalized allocations (%):", alloc_map)

if st.button("Quote preview"):
    provider = BinanceQuoteProvider()
    preview = build_quote_preview(
        provider,
        list(alloc_map.keys()),
        total_spend=spend_amount,
        allocations=alloc_map,
        base_currency=base_currency,
    )
    st.subheader("Quote preview")
    st.dataframe(
        [
            {
                "symbol": p.symbol,
                "price": p.price,
                "notional": round(p.notional, 2),
                "qty": round(p.qty, 8),
            }
            for p in preview
        ],
        use_container_width=True,
    )

st.subheader("Execution")
if st.button("Run now"):
    profile_id = get_profile_id(profile_name.strip())
    if profile_id is None:
        st.error("Save the profile before running.")
    else:
        summary = execute_profile(profile_id, BinanceQuoteProvider(), BinanceOrderExecutor())
        st.success(f"Run status: {summary.status}")

profile_id = get_profile_id(profile_name.strip())
if profile_id is not None:
    last_exec = get_last_execution(profile_id)
    if last_exec:
        st.write(
            {
                "execution_id": last_exec.id,
                "run_at": str(last_exec.run_at),
                "total_spend": last_exec.total_spend,
                "status": last_exec.status,
                "error": last_exec.error,
            }
        )
        orders = list_orders_for_execution(last_exec.id)
        if orders:
            st.dataframe(
                [
                    {
                        "symbol": o.symbol,
                        "qty": o.qty,
                        "notional": o.notional,
                        "price_snapshot": o.price_snapshot,
                        "status": o.status,
                        "exchange_order_id": o.exchange_order_id,
                    }
                    for o in orders
                ],
                use_container_width=True,
            )
    else:
        st.info("No executions yet for this profile.")

    st.subheader("Execution history")
    history_limit = st.slider("Rows", min_value=5, max_value=100, value=20)
    status_filter = st.selectbox("Status filter", ["all", "completed", "failed", "running", "skipped"])
    status_value = None if status_filter == "all" else status_filter
    history = list_executions(profile_id, limit=history_limit, status=status_value)
    if history:
        st.dataframe(
            [
                {
                    "execution_id": e.id,
                    "run_at": str(e.run_at),
                    "total_spend": e.total_spend,
                    "status": e.status,
                    "error": e.error,
                }
                for e in history
            ],
            use_container_width=True,
        )
    else:
        st.info("No executions found for this filter.")
