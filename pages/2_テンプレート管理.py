import streamlit as st
from datetime import datetime
from database import init_db, SessionLocal, Template

init_db()

st.set_page_config(page_title="テンプレート管理", page_icon="📝", layout="wide")
st.title("📝 テンプレート管理")

DEFAULT_HTML = """\
<html>
<body style="font-family: sans-serif; line-height: 1.8;">
<p>{{name}} 様</p>

<p>いつもお世話になっております。</p>

<p>本文をここに入力してください。</p>

<br>
<p>—<br>
送信者名<br>
連絡先メールアドレス
</p>
</body>
</html>"""

tab_list, tab_edit = st.tabs(["テンプレート一覧", "新規作成 / 編集"])

# ---- 一覧タブ ----
with tab_list:
    db = SessionLocal()
    try:
        templates = db.query(Template).order_by(Template.created_at.desc()).all()
    finally:
        db.close()

    if not templates:
        st.info("テンプレートがありません。「新規作成 / 編集」タブから作成してください。")
    else:
        for t in templates:
            with st.expander(f"📄 {t.name}　—　件名: {t.subject}"):
                st.markdown(f"**作成日:** {t.created_at.strftime('%Y-%m-%d %H:%M')}")
                st.markdown("**本文（HTML）:**")
                st.code(t.html_body, language="html")

                if st.button("🗑️ 削除", key=f"del_{t.id}"):
                    db = SessionLocal()
                    try:
                        obj = db.query(Template).get(t.id)
                        if obj:
                            db.delete(obj)
                            db.commit()
                        st.success("削除しました")
                        st.rerun()
                    finally:
                        db.close()

# ---- 編集タブ ----
with tab_edit:
    db = SessionLocal()
    try:
        all_templates = db.query(Template).order_by(Template.name).all()
        options = ["＋ 新規作成"] + [t.name for t in all_templates]
    finally:
        db.close()

    selected = st.selectbox("編集するテンプレートを選択", options)

    if selected == "＋ 新規作成":
        init_name, init_subject, init_body, edit_id = "", "", DEFAULT_HTML, None
    else:
        db = SessionLocal()
        try:
            t = db.query(Template).filter(Template.name == selected).first()
            init_name = t.name if t else ""
            init_subject = t.subject if t else ""
            init_body = t.html_body if t else DEFAULT_HTML
            edit_id = t.id if t else None
        finally:
            db.close()

    st.caption("💡 `{{name}}` と書くと、送信時に受信者の名前に自動で置き換わります")

    with st.form("template_form"):
        name = st.text_input("テンプレート名 *", value=init_name, placeholder="例: 月次ニュースレター")
        subject = st.text_input("メール件名 *", value=init_subject, placeholder="例: 【ニュースレター】2025年1月号")
        html_body = st.text_area("本文（HTML）*", value=init_body, height=400)
        submitted = st.form_submit_button("💾 保存", type="primary")

    if submitted:
        if not name or not subject or not html_body:
            st.error("すべての項目を入力してください")
        else:
            db = SessionLocal()
            try:
                if edit_id:
                    obj = db.query(Template).get(edit_id)
                    if obj:
                        obj.name = name
                        obj.subject = subject
                        obj.html_body = html_body
                        obj.updated_at = datetime.utcnow()
                else:
                    obj = Template(name=name, subject=subject, html_body=html_body)
                    db.add(obj)
                db.commit()
                st.success("✅ テンプレートを保存しました")
                st.rerun()
            except Exception as e:
                st.error(f"保存に失敗しました: {e}")
            finally:
                db.close()
