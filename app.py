        setting(new_first=new_first, light=light)
    st.info("전시용 컴퓨터에서는 앱 주소 뒤에 ?view=display&embed=true 를 붙여 여세요.")

with tab_set:
    with st.form("password", clear_on_submit=True):
        old = st.text_input("현재 비밀번호", type="password")
        new = st.text_input("새 비밀번호 (4자 이상)", type="password")
        again = st.text_input("새 비밀번호 확인", type="password")
        if st.form_submit_button("비밀번호 바꾸기"):
            if not check(old):
                st.error("현재 비밀번호가 맞지 않아요.")
            elif len(new) < 4 or new != again:
                st.error("4자 이상으로, 두 칸을 똑같이 입력해 주세요.")
            else:
                salt = os.urandom(16).hex()
                db.table("admin_auth").upsert({"id": 1, "salt": salt, "hash": digest(new, salt)}).execute()
                st.success("비밀번호를 바꿨어요.")
    st.divider()
    st.subheader("사진 데이터 초기화")
    st.caption("시험용 기능입니다. 활성 사진과 휴지통 사진, 연결된 저장 파일을 모두 삭제합니다. 삭제 후에는 복구할 수 없습니다.")
    confirm_clear = st.checkbox("전체 사진을 삭제하는 것에 동의합니다.", key="confirm_clear_all")
    if st.button("전체 비우기", type="secondary", disabled=not confirm_clear):
        all_photos = db.table("photos").select("path, thumb").execute().data
        storage_paths = []
        for photo in all_photos:
            storage_paths.extend([photo["path"], photo["thumb"]])
        try:
            for i in range(0, len(storage_paths), 100):
                bucket.remove(storage_paths[i:i + 100])
            db.table("photos").delete().gt("id", 0).execute()
            st.session_state.pop("zip", None)
            st.success("모든 사진과 저장 파일을 삭제했어요.")
            st.rerun()
        except Exception as e:
            st.error(f"초기화 중 오류가 발생했어요: {e}")

    if st.button("로그아웃"):
        st.session_state.clear(); st.rerun()
