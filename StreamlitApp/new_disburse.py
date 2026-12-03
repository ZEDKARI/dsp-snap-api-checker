import streamlit as st
import pandas as pd
import re
from datetime import datetime
from jwt_count import generate_jwt
from openpyxl import load_workbook
from io import BytesIO

state = st.session_state

req_header_lib = [
    'Authorization:', 
    'CHANNEL-ID:', 
    'Content-Type:', 
    'X-EXTERNAL-ID:', 
    'X-PARTNER-ID:', 
    'X-SIGNATURE:', 
    'X-TIMESTAMP:'
]

req_body_acc_token_lib = [
    '0grant_type:', 
    '0additionalInfo:',
    '1clientSecret:'
]

req_body_account_inq_lib = [
    '0partnerReferenceNo:', 
    '0beneficiaryBankCode:', 
    '0beneficiaryAccountNo:', 
    '0additionalInfo:', 
    '1transferService:', 
    '1amount:', 
    '2value:', 
    '2currency:', 
    '1dspsign:'
]

req_body_trf_inter_lib = [
    '0partnerReferenceNo:', 
    '0sourceAccountNo:', 
    '0beneficiaryBankCode:', 
    '0beneficiaryAccountNo:', 
    '0beneficiaryAccountName:', 
    '0transactionDate:', 
    '0amount:', 
    '1value:', 
    '1currency:',
    '0additionalInfo:',
    '1msgId:',
    '1disbDescription:',
    '1disbCategory:',
    '1senderInfo:',
    '2name:',
    '2accountType:',
    '2accountInstId:',
    '2country:',
    '2city:',
    '2identificationType:',
    '2identificationNumber:',
    '1dspsign:'
]

req_body_trf_status_lib = [
    '0originalPartnerReferenceNo:',
    '0serviceCode:',
    '0additionalInfo:',
    '1msgId:',
    '1dspsign:'
]

req_body_balance_inq_lib = [
    '0accountNo:',
    '0additionalInfo:',
    '1dspsign:'
]

res_acc_token_lib = [
    '0accessToken:',
    '0tokenType:',
    '0expiresIn:',
    '0responseCode:',
    '0responseMessage:'
]

res_account_inq_lib = [
    '0responseCode:',
    '0responseMessage:',
    '0beneficiaryAccountName:',
    '0beneficiaryAccountNo:',
    '0referenceNo:',
    '0additionalInfo:',
    '1msgId:',
    '1isoResponseCode:',
    '1isoResponseMessage:'
]

res_trf_inter_lib = [
    '0responseCode:',
    '0responseMessage:',
    '0referenceNo:',
    '0beneficiaryAccountNo:',
    '0additionalInfo:',
    '1isoResponseCode:',
    '1isoResponseMessage:'
]

res_trf_status_lib = [
    '0responseCode:',
    '0responseMessage:',
    '0originalReferenceNo:',
    '0referenceNumber:',
    '0beneficiaryAccountNo:',
    '0serviceCode:',
    '0sourceAccountNo:',
    '0latestTransactionStatus:',
    '0transactionStatusDesc:',
    '0additionalInfo:',
    '1isoResponseCode:',
    '1isoResponseMessage:'
]

res_balance_inq_lib = [
    '0responseCode:',
    '0responseMessage:',
    '0accountInfos:',
    '1balanceType:',
    '1availableBalance:',
    '2value:',
    '2currency:'
]

expected_balance = [
    {
        "case" : "3.1",
        "code" : "401xx01",
        "message" : ["invalid", 'token'],
        "type" : "negative"
    },
    {
        "case" : "3.2",
        "code" : "401xx00",
        "message" : ["unauthorized"],
        "type" : "negative"
    },
    {
        "case" : "3.3",
        "code" : "400xx02",
        "message" : ["invalid", "mandatory", "field"],
        "type" : "negative"
    },
    {
        "case" : "3.4",
        "code" : "400xx01",
        "message" : ["invalid", "format", "field"],
        "type" : "negative"
    },
    {
        "case" : "3.5",
        "code" : "409xx00",
        "message" : ["conflict"],
        "type" : "negative"
    },
    {
        "case" : "3.6",
        "code" : "2001100",
        "message" : ["successful"],
        "type" : "positive"
    }
]

expected_transfer = [
    {
        "case" : "8.1",
        "code" : "401xx01",
        "message" : ["invalid", 'token'],
        "type" : "negative"
    },
    {
        "case" : "8.2",
        "code" : "401xx00",
        "message" : ["unauthorized"],
        "type" : "negative"
    },
    {
        "case" : "8.3",
        "code" : "400xx02",
        "message" : ["invalid", "mandatory", "field"],
        "type" : "negative"
    },
    {
        "case" : "8.4",
        "code" : "400xx01",
        "message" : ["invalid", "format", "field"],
        "type" : "negative"
    },
    {
        "case" : "8.5",
        "code" : "409xx00",
        "message" : ["conflict"],
        "type" : "negative"
    },
    {
        "case" : "8.7",
        "code" : "2001600",
        "message" : ["successful"],
        "type" : "positive"
    },
    {
        "case" : "8.10",
        "code" : "2001800",
        "message" : ["successful"],
        "type" : "positive"
    },
    {
        "case" : "8.11",
        "code" : "4031814",
        "message" : ["insufficient", "fund"],
        "type" : "negative"
    },
    {
        "case" : "8.12",
        "code" : "4091801",
        "message" : ["duplicate", 'partnerreferenceno'],
        "type" : "negative"
    },
    {
        "case" : "8.13",
        "code" : "2003600",
        "message" : ["successful"],
        "type" : "positive"
    }
]

def divider_vertical():
    st.markdown(
        "<div style='border-left: 1px solid #888; height: 130px; margin: auto; width: 1px;'></div>",
        unsafe_allow_html=True,
    )

def is_valid_timestamp(value: str) -> bool:
    PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[+-]\d{2}:\d{2}$")

    if not isinstance(value, str) or not PATTERN.match(value):
        return 'FORMAT INVALID!'
    try:
        datetime.strptime(value, "%Y-%m-%dT%H:%M:%S%z")
        return value
    except ValueError:
        return 'FORMAT INVALID!'

def is_valid_authorize(value: str) -> bool:
    BEARER_PATTERN = value.startswith("Bearer ")

    if BEARER_PATTERN.fullmatch(value):
        return 'FORMAT INVALID!'
    else:
        return value


def disburse_check_summary(df, case, partner_id, partner_key, scripts):
    header_false = []
    body_false = []

    if case['type'] == 'positive':
        info_color = 'green'
    elif case['type'] == 'negative':
        info_color = 'red'

    st.toggle(':yellow[Show Req and Res]', key=f'req_res_log_{case['case']}')
    with st.container(horizontal=True):
        st.table(
            {
                ":material/lists: Test Case": f":gray-badge[**{case['case']}**]",
                ":material/api: Endpoint": f":blue-badge[{df['Service']}]",
                ":material/bug_report: Scenario": f":yellow-badge[{df['Scenario']}]",
                ":material/fact_check: Expected Result": f":{info_color}-badge[{df['Expected Result']}]",
            },
            border="horizontal",
            width="content",
        )
        divider_vertical()
        if st.session_state[f'req_res_log_{case["case"]}']:
            req_val = st.text_area('Request', value=df['Request'])
            divider_vertical()
            res_val = st.text_area('Response', value=df['Response'])
            divider_vertical()
        else:
            req_val = df['Request']
            res_val = df['Response']

        st.radio('Flag', options=['PASS', 'NOT TESTED', 'NOT PASS'], index=1, key=f'test_flag_{case['case']}')

        if st.session_state[f'test_flag_{case['case']}'] == 'NOT PASS':
            reason_text = st.text_area('Reason', placeholder='Input your reason...', key=f'test_reason_{case['case']}')
            if not reason_text:
                reason_text = ''
            if scripts == 'balance':
                state.balance_flag.append({
                    'flag' : 'NOT PASS',
                    'reason' : reason_text
                })
            else:
                state.transfer_flag.append({
                    'flag' : 'NOT PASS',
                    'reason' : reason_text
                })
        elif st.session_state[f'test_flag_{case['case']}'] == 'PASS':
            if scripts == 'balance':
                state.balance_flag.append({
                    'flag' : 'PASS',
                    'reason' : ''
                })
            else:
                state.transfer_flag.append({
                    'flag' : 'PASS',
                    'reason' : ''
                })

        else:
            if scripts == 'balance':
                state.balance_flag.append({
                    'flag' : 'NOT TESTED',
                    'reason' : ''
                })
            else:
                state.transfer_flag.append({
                    'flag' : 'NOT TESTED',
                    'reason' : ''
                })

    st.space('small')
    req_temp = req_val
    req_temp = req_temp.replace('"','')
    req_temp = req_temp.replace('{','')
    req_temp = req_temp.replace('}','')
    req_temp = req_temp.replace('[','')
    req_temp = req_temp.replace(']','')
    req_temp = req_temp.replace('\\','')
    url = re.search(r"https?://\S+", req_temp)
    if url:
        st.write(f':green-background[:green[URL Endpoint : {url.group(0)}]]')
        url = url.group(0)
        endpoint = url.split("/")[-1]
        if df['Service'] == 'Any Service':
            if endpoint == 'balance-inquiry':
                req_body_lib = req_body_balance_inq_lib
                res_body_lib = res_balance_inq_lib
            elif endpoint == 'b2b':
                req_body_lib = req_body_acc_token_lib
                res_body_lib = res_acc_token_lib
            elif endpoint == 'account-inquiry-external':
                req_body_lib = req_body_account_inq_lib
                res_body_lib = res_account_inq_lib
            elif endpoint == 'transfer-interbank':
                req_body_lib = req_body_trf_inter_lib
                res_body_lib = res_trf_inter_lib
            elif endpoint == 'status':
                req_body_lib = req_body_trf_status_lib
                res_body_lib = res_trf_status_lib
            # elif endpoint == 'notify':
            #     req_body_lib = req_body_
            #     res_body_lib = res_trf_status_lib

        elif df['Service'] == 'Balance Inquiry':
            req_body_lib = req_body_balance_inq_lib
            res_body_lib = res_balance_inq_lib
        elif df['Service'] == 'Eksternal Account Inquiry':
            req_body_lib = req_body_account_inq_lib
            res_body_lib = res_account_inq_lib
        elif df['Service'] == 'Interbank Trigger Transfer':
            req_body_lib = req_body_trf_inter_lib
            res_body_lib = res_trf_inter_lib
        elif df['Service'] == 'Transaction Status Inquiry':
            req_body_lib = req_body_trf_status_lib
            res_body_lib = res_trf_status_lib

        tb_header = []
        is_true = True
        for header in req_header_lib:
            is_true = True
            match = re.search(rf"{header}\s*+([^,\n]+)", req_temp, re.IGNORECASE)

            if match:
                token = match.group(1)
                if header == 'Authorization:':
                    val = token
                    if not token.startswith("Bearer "):
                        is_true = False
                elif header == 'X-SIGNATURE:':
                    val = token
                    if not token.endswith("=="):
                        is_true = False
                elif header == 'X-TIMESTAMP:':
                    val = is_valid_timestamp(token)
                    if val == 'FORMAT INVALID!':
                        val = token
                        is_true = False
                elif header == 'X-PARTNER-ID:':
                    if token != partner_id:
                        val = f'INVALID PARTNER ({token})'
                        is_true = False
                    else:
                        val = token
                elif header in ['CHANNEL-ID:', 'X-EXTERNAL-ID:']:
                    val = token
                elif header == 'Content-Type:':
                    if token.lower() == 'application/json':
                        val = token
                    else:
                        val = 'INVALID FORMAT!'
                        is_true = False
                else:
                    val = 'Value Not Found!'

                if is_true:
                # st.code(f'✅ {header} {val}')
                    tb_header.append({
                        'Header' : header,
                        'Value' : val,
                        'Check' : '✅'
                    })
                else:
                    tb_header.append({
                        'Header' : header,
                        'Value' : val,
                        'Check' : '❌ Invalid Value'
                    })

            else:
                # st.code(f"❌ {header} Not Found!")
                tb_header.append({
                    'Header' : header,
                    'Value' : '--',
                    'Check' : '❌ Not Found'
                })
                header_false.append([header])

        tb_body_req = []
        is_true = True
        for body in req_body_lib:
            indent = int(body[:1])
            body = str(body[1:])
            match = re.search(rf"{body}\s*+([^,\n]+)", req_temp)
            if match:
                token = match.group(1)
                if body in ['additionalInfo:', 'amount:', 'senderInfo:']:
                    tb_body_req.append({
                        'Body' : (indent*'\t\t\t\t\t\t') + body,
                        'Value' : '--',
                        'Check' : '✅'
                    })
                elif body == 'dspsign:':
                    if token == 'Bearer ' + generate_jwt({"clientId": partner_id}, partner_key):
                        tb_body_req.append({
                            'Body' : (indent*'\t\t\t\t\t\t') + body,
                            'Value' : token,
                            'Check' : '✅'
                        })
                    else:
                        tb_body_req.append({
                            'Body' : (indent*'\t\t\t\t\t\t') + body,
                            'Value' : token,
                            'Check' : '❌ Invalid Value'
                        })
                elif body == 'transferService:':
                    if st.session_state.is_bifast:
                        if token == 'BI FAST':
                            tb_body_req.append({
                                'Body' : (indent*'\t\t\t\t\t\t') + body,
                                'Value' : token,
                                'Check' : '✅'
                            })
                        else:
                            tb_body_req.append({
                                'Body' : (indent*'\t\t\t\t\t\t') + body,
                                'Value' : token,
                                'Check' : '❌ Invalid Value'
                            })
                    else:
                        if token == 'REALTIME ONLINE':
                            tb_body_req.append({
                                'Body' : (indent*'\t\t\t\t\t\t') + body,
                                'Value' : token,
                                'Check' : '✅'
                            })
                        else:
                            tb_body_req.append({
                                'Body' : (indent*'\t\t\t\t\t\t') + body,
                                'Value' : token,
                                'Check' : '❌ Invalid Value'
                            })
                else:
                    tb_body_req.append({
                        'Body' : (indent*'\t\t\t\t\t\t') + body,
                        'Value' : token,
                        'Check' : '✅'
                    })
            else:
                tb_body_req.append({
                    'Body' : (indent*'\t\t\t\t\t\t') + body,
                    'Value' : '--',
                    'Check' : '❌ Not Found'
                })
        
        res_temp = res_val
        res_temp = res_temp.replace('"','')
        res_temp = res_temp.replace('{','')
        res_temp = res_temp.replace('}','')
        res_temp = res_temp.replace('[','')
        res_temp = res_temp.replace(']','')
        res_temp = res_temp.replace('\\','')

        tb_body_res = []
        is_true = True
        if 'xx' not in case['code']:
            rc = rf"\b{case['code']}\b"
        else:
            rc = rf"\b{case['code'][:3]}\d{{2}}{case['code'][5:]}\b"
        for body in res_body_lib:
            indent = int(body[:1])
            body = str(body[1:])
            is_true = True
            match = re.search(rf"{body}\s*+([^,\n]+)", res_temp)

            if match:
                token = match.group(1)
                if body == 'responseCode:':
                    if re.search(rc, token):
                        val = token
                    else:
                        val = token
                        is_true = False
                elif body == 'responseMessage:':
                    if all(k.lower() in token.lower() for k in case['message']):
                        val = token
                    else:
                        val = token
                        is_true = False
                elif body in ['additionalInfo:', 'accountInfos:', 'availableBalance:']:
                    val = '--'
                else:
                    val = token

                if is_true:
                    tb_body_res.append({
                        'Body' : (indent*'\t\t\t\t\t\t') + body,
                        'Value' : val,
                        'Check' : '✅'
                    })
                else:
                    tb_body_res.append({
                        'Body' : (indent*'\t\t\t\t\t\t') + body,
                        'Value' : val,
                        'Check' : '❌ Invalid Value'
                    })
            else:
                tb_body_res.append({
                    'Body' : (indent*'\t\t\t\t\t\t') + body,
                    'Value' : '--',
                    'Check' : '❌ Not Found'
                })


        with st.container(horizontal=True):
            with st.container():
                st.dataframe(tb_header)
                st.dataframe(tb_body_req)
            with st.container():
                st.dataframe(tb_body_res)
        st.divider()
    else:
        st.error('URL Not Found!')
        st.divider()
    

def disburse_check_detailed(df, case):
    if case['type'] == 'positive':
        info_color = 'green'
        info_message = 'Response'
    else:
        info_color = 'red'
        info_message = 'Error'
    st.table(
        {
            ":material/lists: Test Case": f":gray-badge[**{case['case']}**]",
            ":material/api: Endpoint": f":blue-badge[{df['Service']}]",
            ":material/bug_report: Scenario": f":yellow-badge[{df['Scenario']}]",
            ":material/fact_check: Expected Result": f":{info_color}-badge[{info_message} Code: {case['code']} \\\n{info_message} Message:]",
        },
        border="horizontal",
        width="content",
    )

def bifast_btn():
    if state.is_bifast:
        state.is_bifast = False
        state.is_bifast_btn = 'secondary'
    else:
        state.is_bifast = True
        state.is_bifast_btn = 'primary'

def new_disburse():
    if 'check' not in state:
        state.check = False
    if 'balance_flag' not in state:
        state.balance_flag = []
    if 'transfer_flag' not in state:
        state.transfer_flag = []
    if 'is_bifast' not in state:
        state.is_bifast = False
    if 'is_bifast_btn' not in state:
        state.is_bifast_btn = 'secondary'

    st.title('NEW DISBURSE')

    if st.button('← Back', width='stretch'):
        state.page = 'home'
        state.is_bifast_btn = 'secondary'
        state.check = False
        state.balance_flag = []
        state.transfer_flag = []
        st.rerun()

    st.button('BI FAST?', width='stretch', on_click=bifast_btn, type=state.is_bifast_btn)
    with st.container(horizontal=True):
        partner_id = st.text_input('Partner ID')
        partner_key = st.text_input('Partner Key')
    excel_file = st.file_uploader("Upload an Excel file", type=["xlsx"])
    if st.button('Check', width='stretch'):
        state.check = True

    if st.button('Export', width='stretch'):
        wb = load_workbook(excel_file)          # buka workbook
        ws = wb["Balance Services"]
        balance_cell = [['G10', 'H10'], ['G11', 'H11'], ['G12', 'H12'], ['G13', 'H13'], ['G14', 'H14'], ['G15', 'H15']]
        for index in range(len(state.balance_flag)):
            val = state.balance_flag[index]
            cell = balance_cell[index]

            ws[cell[0]] = val['flag']
            ws[cell[1]] = val['reason']

        ws = wb["Interbank Transfer"]
        transfer_cell = [['G10', 'H10'], ['G11', 'H11'], ['G12', 'H12'], ['G13', 'H13'], ['G14', 'H14'], ['G16', 'H16'], ['G19', 'H19'], ['G20', 'H20'], ['G21', 'H21'], ['G22', 'H22']]
        for index in range(len(state.transfer_flag)):
            val = state.transfer_flag[index]
            cell = transfer_cell[index]

            ws[cell[0]] = val['flag']
            ws[cell[1]] = val['reason']

        output = BytesIO()
        wb.save(output)
        output.seek(0)

        st.download_button(
            "Download hasil",
            data=output,
            file_name="hasil.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            width='stretch',
            type='primary'
        )

    if st.button('Refresh', width='stretch'):
        st.rerun()
    
    if state.check and excel_file:
        if partner_id != '' and partner_key != '':
            state.balance_flag = []
            state.transfer_flag = []
            
            balance_df = pd.read_excel(excel_file, sheet_name='Balance Services', header=8)  # reads the first sheet
            transfer_df = pd.read_excel(excel_file, sheet_name='Interbank Transfer', header=8)  # reads the first sheet

            balance_df = balance_df[:6]
            transfer_df = pd.concat([
                transfer_df.iloc[0:5],    # baris 1-3
                transfer_df.iloc[6:7],    # baris 5-6
                transfer_df.iloc[9:13],   # baris 9-12
            ]).reset_index(drop=True)

            
            balance_tab, transfer_tab = st.tabs(['Balance Services', 'Interbank Transfer'])

            with balance_tab:
                st.header('Balance Services')
                for index, row in balance_df.iterrows():
                    disburse_check_summary(row, expected_balance[index], partner_id, partner_key, 'balance')

            with transfer_tab:
                st.header('Interbank Transfer')
                for index, row in transfer_df.iterrows():
                    disburse_check_summary(row, expected_transfer[index], partner_id, partner_key, 'transfer')
        else:
            st.warning('Partner Key or Partner ID is not set')
