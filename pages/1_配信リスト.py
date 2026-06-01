import streamlit as st
from services.sheets_service import get_subscribers

st.set_page_config(page_title="配信リスト", page_icon="👥", layout="wide")
st.title("👥 配信リスト")

st.info(
    "配信先の追加・削除はGoogleスプレッドシートで行ってください。"
    "このページは確認専用です。"
)

if st.button("🔄 スプレッドシートと同期して表示", type="primary"):
    with st.spinner("スプレッドシートを読み込み中..."):
        try:
            df = get_subscribers()
            st.success(f"✅ {len(df)} 件の配信先を読み込みました")
            st.dataframe(df, use_container_width=True, hide_index=True)
        except FileNotFoundError:
            st.error(
                "credentials.json が見つかりません。\n\n"
                "セットアップガイドの「Google Sheets APIの設定」を確認してください。"
            )
        except Exception as e:
            st.error(f"エラーが発生しました:\n\n{e}")
