import streamlit as st
import re
import json
from datetime import datetime
from openpyxl import load_workbook
import pandas as pd
from io import BytesIO

state = st.session_state

req_header_token_lib = [
    'Content-Type:',
    'X-TIMESTAMP:',
    'X-CLIENT-KEY:',
    'X-SIGNATURE:'
]

req_header_transaction_lib = [
    'Content-Type:', 
    'Authorization:', 
    'X-TIMESTAMP:',
    'X-SIGNATURE:', 
    'X-PARTNER-ID:', 
    'X-EXTERNAL-ID:', 
    'X-IP-ADDRESS:',
    'X-DEVICE-ID:',
    'CHANNEL-ID:', 
    'X-LATITUDE:',
    'X-LONGITUDE:'
]

req_header_notify_lib = [
    'Content-Type:', 
    'X-TIMESTAMP:',
    'X-SIGNATURE:', 
    'X-PARTNER-ID:', 
    'X-EXTERNAL-ID:', 
    'CHANNEL-ID:'
]

req_body_acc_token_lib = [
    '0grant_type:',
    '0additionalInfo:',
    '1clientSecret:'
]

req_body_generate_mpm_lib = [
    '0partnerReferenceNo:',
    '0merchantId:',
    '0terminalId:',
    '0amount:',
    '1value:',
    '1currency:',
    '0additionalInfo:',
    '1productType:',
    '1isWebview:',
    '1billingId:',
    '0validityPeriod:',
    '0callbackUrl:'
]

req_body_notify_mpm_lib = [
    '0originalPartnerReferenceNo:',
    '0originalReferenceNo:',
    '0latestTransactionStatus:',
    '0transactionStatusDesc:',
    '0amount:',
    '1value:',
    '1currency:',
    '0additionalInfo:',
    '1transactionHash:',
    '1transactionDate:',
    '1invoiceNumber:',
    '1transactionId:',
    '1issuerData:',
    '2cPan:',
    '2issInsCode:',
    '2issInsName:',
    '1merchantData:',
    '2merchantId:',
    '2terminalId:',
    '2mpan:'
]

req_body_mpm_status_lib = [
    '0originalPartnerReferenceNo:',
    '0originalExternalId:',
    '0transactionDate:',
    '0serviceCode:',
    '0additionalInfo:',
    '1transactionHash:',
    '1merchantId:'
]

req_body_mpm_refund_lib = [
    '0partnerRefundNo:',
    '0originalPartnerReferenceNo:',
    '0originalReferenceNo:',
    '0originalExternalId:',
    '0merchantId:',
    '0refundAmount:',
    '1value:',
    '1currency:',
    '0reason:'
]

res_acc_token_lib = [
    '0accessToken:',
    '0tokenType:',
    '0expiresIn:',
    '0responseCode:',
    '0responseMessage:'
]

res_mpm_generate_lib = [
    '0responseCode:',
    '0responseMessage:',
    '0partnerReferenceNo:',
    '0qrContent:',
    '0redirectUrl:',
    '0additionalInfo:',
    '1transactionHash:'
]

res_mpm_notify_lib = [
    '0responseCode:',
    '0responseMessage:'
]

res_mpm_status_lib = [
    '0responseCode:',
    '0responseMessage:',
    '0originalPartnerReferenceNo:',
    '0originalReferenceNo:',
    '0latestTransactionStatus:',
    '0transactionStatusDesc:',
    '0transactionDate:',
    '0serviceCode:',
    '0amount:',
    '1value:',
    '1currency:',
    '0additionalInfo:',
    '1transactionHash:',
    '1invoiceNumber:',
    '1transactionId:',
    '1issuerData:',
    '2cPan:',
    '2issInsCode:',
    '2issInsName:',
    '1merchantData:',
    '2merchantId:',
    '2terminalId:',
    '2mpan:'
]

res_mpm_refund_lib = [
    '0responseCode:',
    '0responseMessage:',
    '0originalPartnerReferenceNo:',
    '0originalReferenceNo:',
    '0originalExternalId:',
    '0partnerRefundNo:',
    '0refundNo:',
    '0refundTime:',
    '0refundAmount:',
    '1value:',
    '1currency:'
]

expected_mpm = [
    {
        "case" : "18.1",
        "code" : "401xx01",
        "message" : ["invalid", 'token'],
        "type" : "negative"
    },
    {
        "case" : "18.2",
        "code" : "401xx00",
        "message" : ["unauthorized"],
        "type" : "negative"
    },
    {
        "case" : "18.3",
        "code" : "400xx02",
        "message" : ["invalid", "mandatory", "field"],
        "type" : "negative"
    },
    {
        "case" : "18.4",
        "code" : "400xx01",
        "message" : ["invalid", "format", "field"],
        "type" : "negative"
    },
    {
        "case" : "18.5",
        "code" : "409xx00",
        "message" : ["conflict"],
        "type" : "negative"
    },
    {
        "case" : "18.6",
        "code" : "2004700",
        "message" : ["successful"],
        "type" : "positive"
    },
    {
        "case" : "18.7",
        "code" : "4044708",
        "message" : ["invalid", "merchant"],
        "type" : "negative"
    },
    {
        "case" : "18.18",
        "code" : "2005200",
        "message" : ["successful"],
        "type" : "positive"
    },
    {
        "case" : "18.19",
        "code" : "2005200",
        "message" : ["successful"],
        "type" : "positive"
    },
    {
        "case" : "18.22",
        "code" : "2007800",
        "message" : ["successful"],
        "type" : "positive"
    },
    {
        "case" : "18.23",
        "code" : "2027800",
        "message" : ["request", "progress"],
        "type" : "positive"
    },
    {
        "case" : "18.24",
        "code" : "2005300",
        "message" : ["successful"],
        "type" : "positive"
    }
]

def is_valid_timestamp(value: str) -> bool:
    PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[+-]\d{2}:\d{2}$")

    if not isinstance(value, str) or not PATTERN.match(value):
        return 'FORMAT INVALID!'
    try:
        datetime.strptime(value, "%Y-%m-%dT%H:%M:%S%z")
        return value
    except ValueError:
        return 'FORMAT INVALID!'

def is_valid_validityperiod(value: str) -> bool:
    pattern = r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\+07:00$"
    return bool(re.match(pattern, value))

def is_valid_authorize(value: str) -> bool:
    BEARER_PATTERN = re.compile(r"Bearer [A-Za-z0-9\-._~+/]+=*")

    if not isinstance(value, str) or not BEARER_PATTERN.fullmatch(value):
        return 'FORMAT INVALID!'
    else:
        return value

def divider_vertical():
    st.markdown(
        "<div style='border-left: 1px solid #888; height: 135px; margin: auto; width: 1px;'></div>",
        unsafe_allow_html=True,
    )

def mpm_check_summary(df, case, scripts):
    if f'flag_index_{case["case"]}' not in state:
        state[f'flag_index_{case["case"]}'] = 1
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

        st.radio('Flag', options=['PASS', 'NOT TESTED', 'NOT PASS'], index=state[f'flag_index_{case["case"]}'], key=f'test_flag_{case['case']}')

        if st.session_state[f'test_flag_{case['case']}'] == 'NOT PASS':
            reason_text = st.text_area('Reason', placeholder='Input your reason...', key=f'test_reason_{case['case']}')
            if not reason_text:
                reason_text = ''
            if scripts == 'mpm':
                state.qr_mpm_flag.append({
                    'flag' : 'NOT PASS',
                    'reason' : reason_text
                })
            else:
                state.qr_cpm_flag.append({
                    'flag' : 'NOT PASS',
                    'reason' : reason_text
                })
        elif st.session_state[f'test_flag_{case['case']}'] == 'PASS':
            if scripts == 'mpm':
                state.qr_mpm_flag.append({
                    'flag' : 'PASS',
                    'reason' : ''
                })
            else:
                state.qr_cpm_flag.append({
                    'flag' : 'PASS',
                    'reason' : ''
                })

        else:
            if scripts == 'mpm':
                state.qr_mpm_flag.append({
                    'flag' : 'NOT TESTED',
                    'reason' : ''
                })
            else:
                state.qr_cpm_flag.append({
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
            if endpoint == 'qr-mpm-generate':
                req_body_lib = req_body_generate_mpm_lib
                res_body_lib = res_mpm_generate_lib
                req_header_lib = req_header_transaction_lib
            elif endpoint == 'b2b':
                req_body_lib = req_body_acc_token_lib
                res_body_lib = res_acc_token_lib
                req_header_lib = req_header_token_lib
            elif endpoint == 'notify':
                req_body_lib = req_body_notify_mpm_lib
                res_body_lib = res_mpm_notify_lib
                req_header_lib = req_header_notify_lib
            elif endpoint == 'qr-mpm-status':
                req_body_lib = req_body_mpm_status_lib
                res_body_lib = res_mpm_status_lib
                req_header_lib = req_header_transaction_lib
            elif endpoint == 'qr-mpm-refund':
                req_body_lib = req_body_mpm_refund_lib
                res_body_lib = res_mpm_refund_lib
                req_header_lib = req_header_transaction_lib

        elif df['Service'] == 'QR MPM - Generate QR':
            req_body_lib = req_body_generate_mpm_lib
            res_body_lib = res_mpm_generate_lib
            req_header_lib = req_header_transaction_lib
        elif df['Service'] == 'Payment Notification':
            req_body_lib = req_body_notify_mpm_lib
            res_body_lib = res_mpm_notify_lib
            req_header_lib = req_header_notify_lib
        elif df['Service'] == 'Transaction Status Inquiry':
            req_body_lib = req_body_mpm_status_lib
            res_body_lib = res_mpm_status_lib
            req_header_lib = req_header_transaction_lib
        elif df['Service'] == 'Refund Payment':
            req_body_lib = req_body_mpm_refund_lib
            res_body_lib = res_mpm_refund_lib
            req_header_lib = req_header_transaction_lib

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
                elif header == 'X-TIMESTAMP:':
                    val = is_valid_timestamp(token)
                    if val == 'FORMAT INVALID!':
                        val = token
                        is_true = False
                elif header in ['CHANNEL-ID:', 'X-EXTERNAL-ID:', 'X-SIGNATURE:', 'X-PARTNER-ID:', 'X-DEVICE-ID:']:
                    val = token
                elif header.upper() in ['X-IP-ADDRESS:', 'X-LATITUDE:', 'X-LONGITUDE:']:
                    val = token
                elif header == 'Content-Type:':
                    if token.lower() == 'application/json':
                        val = token
                    else:
                        val = 'INVALID FORMAT!'
                        is_true = False
                else:
                    val = 'Value Not Found!'
                    is_true = False

                if is_true:
                    tb_header.append({
                        'Header' : header + ' (Optional)' if header.upper() in ['X-IP-ADDRESS:', 'X-LATITUDE:', 'X-LONGITUDE:'] else header,
                        'Value' : val,
                        'Check' : '✅'
                    })
                else:
                    tb_header.append({
                        'Header' : header + ' (Optional)' if header.upper() in ['X-IP-ADDRESS:', 'X-LATITUDE:', 'X-LONGITUDE:'] else header,
                        'Value' : val,
                        'Check' : '❌ Invalid Value'
                    })

            else:
                tb_header.append({
                    'Header' : header + ' (Optional)' if header.upper() in ['X-IP-ADDRESS:', 'X-LATITUDE:', 'X-LONGITUDE:'] else header,
                    'Value' : '--',
                    'Check' : '➖ Optional' if header.upper() in ['X-IP-ADDRESS:', 'X-LATITUDE:', 'X-LONGITUDE:'] else '❌ Not Found'
                })

        tb_body_req = []
        is_true = True
        OPTIONAL_BASE = ['merchantId:', 'mpan:', 'isWebview:', 'billingId:',
                 'validityPeriod:', 'callbackUrl:', 'merchantData:']
        for body in req_body_lib:
            indent = int(body[:1])
            body = str(body[1:])
            match = re.search(rf"{body}\s*+([^,\n]+)", req_temp)
            if match:
                token = match.group(1)
                if body in ['additionalInfo:', 'amount:', 'issuerData:', 'refundAmount:', 'merchantData:']:
                    tb_body_req.append({
                        'Body' : (indent*'\t\t\t\t\t\t') + body + ' (Optional)' if body == 'merchantData:' else (indent*'\t\t\t\t\t\t') + body,
                        'Value' : '--',
                        'Check' : '✅'
                    })
                elif body == 'validityPeriod:':
                    if is_valid_validityperiod(token):
                        tb_body_req.append({
                            'Body' : (indent*'\t\t\t\t\t\t') + body + ' (Optional)',
                            'Value' : token,
                            'Check' : '✅'
                        })
                    else:
                        tb_body_req.append({
                            'Body' : (indent*'\t\t\t\t\t\t') + body + ' (Optional)',
                            'Value' : token,
                            'Check' : '❌ Invalid Value!'
                        })
                elif body in ['merchantId:', 'terminalId:', 'mpan:', 'isWebview:', 'billingId:', 'callbackUrl:']:
                    tb_body_req.append({
                        'Body' : (indent*'\t\t\t\t\t\t') + body + ' (Optional)',
                        'Value' : token,
                        'Check' : '✅'
                    })
                else:
                    tb_body_req.append({
                        'Body' : (indent*'\t\t\t\t\t\t') + body,
                        'Value' : token,
                        'Check' : '✅'
                    })
            else:
                is_generate_qr = (
                    df['Service'] == 'QR MPM - Generate QR'
                    or (df['Service'] == 'Any Service' and endpoint == 'qr-mpm-generate')
                )
                # Generate QR: terminalId wajib. Selain itu: terminalId optional
                optional_fields = OPTIONAL_BASE if is_generate_qr else OPTIONAL_BASE + ['terminalId:']
                is_optional = body in optional_fields

                tb_body_req.append({
                    'Body'  : (indent*'\t\t\t\t\t\t') + body + (' (Optional)' if is_optional else ''),
                    'Value' : '--',
                    'Check' : '➖ Optional' if is_optional else '❌ Not Found'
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
                        'Body' : (indent*'\t\t\t\t\t\t') + body + ' (Optional)' if body in ['refundNo:', 'merchantData:', 'merchantId:', 'terminalId:', 'mpan:'] else (indent*'\t\t\t\t\t\t') + body,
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
    else:
        st.error('URL Not Found!')
        st.divider()
def refund_btn():
    if state.is_refund:
        state.is_refund = False
        state.is_refund_btn = 'secondary'
    else:
        state.is_refund = True
        state.is_refund_btn = 'primary'
def api():
    if 'check' not in state:
        state.check = False
    if 'qr_mpm_flag' not in state:
        state.qr_mpm_flag = []
    if 'qr_cpm_flag' not in state:
        state.qr_cpm_flag = []
    if 'is_refund' not in state:
        state.is_refund = False
    if 'is_refund_btn' not in state:
        state.is_refund_btn = 'secondary'
    st.title('QRIS SNAP')
    
    if st.button('← Back', width='stretch'):
        state.page = 'home'
        state.check = False
        state.qr_mpm_flag = []
        state.qr_cpm_flag = []
        st.rerun()
    st.button('REFUND?', width='stretch', on_click=refund_btn, type=state.is_refund_btn)
    excel_file = st.file_uploader("Upload an Excel file", type=["xlsx"])
    if st.button('Check', width='stretch'):
        state.check = True
    if st.button('Export', width='stretch'):
        wb = load_workbook(excel_file)          # buka workbook
        ws = wb["QR MPM"]
        if state.is_refund:
            balance_cell = [['G10', 'H10'], ['G11', 'H11'], ['G12', 'H12'], ['G13', 'H13'], ['G14', 'H14'], ['G15', 'H15'], ['G16', 'H16'], ['G27', 'H27'], ['G28', 'H28'], ['G31', 'H31'], ['G32', 'H32'], ['G33', 'H33']]
        else:
            balance_cell = [['G10', 'H10'], ['G11', 'H11'], ['G12', 'H12'], ['G13', 'H13'], ['G14', 'H14'], ['G15', 'H15'], ['G16', 'H16'], ['G27', 'H27'], ['G28', 'H28'], ['G33', 'H33']]
        for index in range(len(state.qr_mpm_flag)):
            val = state.qr_mpm_flag[index]
            cell = balance_cell[index]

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
        state.qr_mpm_flag = []
        state.qr_cpm_flag = []
        qr_mpm_df = pd.read_excel(excel_file, sheet_name='QR MPM', header=8)

        if state.is_refund:
            qr_mpm_df = pd.concat([
                qr_mpm_df.iloc[0:7],    # baris 1-3
                qr_mpm_df.iloc[17:19],    # baris 5-6
                qr_mpm_df.iloc[21:24],   # baris 9-12
            ]).reset_index(drop=True)
        else:
            qr_mpm_df = pd.concat([
                qr_mpm_df.iloc[0:7],    # baris 1-3
                qr_mpm_df.iloc[17:19],    # baris 5-6
                qr_mpm_df.iloc[23:24],   # baris 9-12
            ]).reset_index(drop=True)

        mpm_tab, tba_tab = st.tabs(['QR MPM', 'TBA'])

        with mpm_tab:
            st.header('QR MPM')
            if state.is_refund:
                expected_mpm_lib = expected_mpm
            else:
                expected_mpm_lib = expected_mpm[:-3] + expected_mpm[-1:]

            for index, row in qr_mpm_df.iterrows():
                mpm_check_summary(row, expected_mpm_lib[index], 'mpm')
                st.divider()

        with tba_tab:
            st.header('TBA')
