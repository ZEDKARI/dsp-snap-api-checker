import streamlit as st
# from disbursement import disbursement
from jwt_count import jwt_token
from new_disburse import new_disburse
from new_api import new_api
from test import test

state = st.session_state

if 'page' not in state:
    state.page = 'home'

st.set_page_config(
    layout='wide',
    page_title="API Checker",
    page_icon="🔥",  # emoji
)

if state.page == 'home':
    st.title('HOME')    

    if st.button('API', width='stretch'):
        state.page = 'api'
        st.rerun()
    
    if st.button('Disbursement', width='stretch'):
        state.page = 'disbursement'
        st.rerun()

    if st.button('JWT Count', width='stretch'):
        state.page = 'jwt_count'
        st.rerun()

    if st.button('Experimental', width='stretch'):
        state.page = 'experimental'
        st.rerun()
    
    if st.button('Test', width='stretch'):
        state.page = 'test'
        st.rerun()


if state.page == 'api':
    new_api()
    
elif state.page == 'disbursement':
    new_disburse()

elif state.page == 'jwt_count':
    jwt_token()
    
elif state.page == 'experimental':
    new_api()

elif state.page == 'test':
    test()
    
